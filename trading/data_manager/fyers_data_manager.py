"""
Fyers Data Manager - Handles Fyers API v3 integration and data fetching
"""

from fyers_apiv3 import fyersModel
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import time


class FyersDataManager:
    """
    Manages data fetching from Fyers API v3

    Uses dependency injection - doesn't directly depend on other modules
    """

    def __init__(self, config: Dict[str, Any], logger=None):
        """
        Initialize Fyers Data Manager

        Args:
            config: Configuration dictionary
            logger: Logger instance (injected)
        """
        self.config = config
        self.logger = logger
        self.fyers = None
        self.client_id = None
        self.access_token = None

        self._initialize_fyers()

    def _initialize_fyers(self) -> None:
        """Initialize Fyers API instance"""
        fyers_config = self.config.get('fyers', {})
        self.client_id = fyers_config.get('client_id')
        self.access_token = fyers_config.get('access_token')

        if not self.client_id:
            raise ValueError("Fyers client_id is required")

        if not self.access_token:
            if self.logger:
                self.logger.warning(
                    "Fyers access token not found. Please run login script first."
                )
            return

        # Initialize Fyers Model
        self.fyers = fyersModel.FyersModel(
            token=self.access_token,
            is_async=False,
            client_id=self.client_id,
            log_path=""  # Disable SDK logging
        )

        if self.logger:
            self.logger.info("Fyers API initialized successfully")

    def get_profile(self) -> Dict[str, Any]:
        """
        Get user profile information

        Returns:
            Dictionary with user profile data
        """
        if not self.fyers:
            raise ValueError("Fyers not initialized. Please login first.")

        response = self.fyers.get_profile()

        if self.logger:
            self.logger.info("Retrieved user profile")

        return response

    def get_historical_data(
        self,
        symbol: str,
        resolution: str,
        from_date: datetime,
        to_date: datetime,
        date_format: int = 0
    ) -> pd.DataFrame:
        """
        Get historical data for a symbol

        Args:
            symbol: Trading symbol (e.g., "NSE:NIFTY50-INDEX")
            resolution: Data resolution - D (day), 1 (1min), 5, 15, 30, 60, etc.
            from_date: Start date
            to_date: End date
            date_format: 0 for timestamp, 1 for datetime string

        Returns:
            DataFrame with OHLCV data
        """
        if not self.fyers:
            raise ValueError("Fyers not initialized. Please login first.")

        # Ensure dates have time component
        # Set from_date to start of day (00:00:00)
        from_dt = from_date.replace(hour=0, minute=0, second=0, microsecond=0)
        # Set to_date to end of day (23:59:59)
        to_dt = to_date.replace(hour=23, minute=59, second=59, microsecond=0)

        # Convert dates to Unix timestamps
        range_from = int(from_dt.timestamp())
        range_to = int(to_dt.timestamp())

        # Prepare request data
        data = {
            "symbol": symbol,
            "resolution": resolution,
            "date_format": date_format,
            "range_from": range_from,
            "range_to": range_to,
            "cont_flag": "1"  # Continuous data for futures
        }

        if self.logger:
            self.logger.info(
                f"Fetching historical data for {symbol} "
                f"from {from_date.date()} to {to_date.date()}"
            )
            self.logger.debug(f"Request data: {data}")

        # Get historical data
        response = self.fyers.history(data)

        # Check if request was successful
        if response.get('s') != 'ok':
            error_msg = response.get('message', 'Unknown error')
            if self.logger:
                self.logger.error(f"Error fetching data: {error_msg}")
                self.logger.error(f"Response: {response}")
            raise Exception(f"Fyers API error: {error_msg}")

        # Extract candles
        candles = response.get('candles', [])

        if not candles:
            if self.logger:
                self.logger.warning(f"No data received for {symbol}")
            return pd.DataFrame()

        # Convert to DataFrame
        df = pd.DataFrame(
            candles,
            columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
        )

        # Convert timestamp to datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
        df.set_index('timestamp', inplace=True)

        if self.logger:
            self.logger.info(f"Retrieved {len(df)} candles for {symbol}")

        return df

    def get_quotes(self, symbols: List[str]) -> Dict[str, Any]:
        """
        Get real-time quotes for symbols

        Args:
            symbols: List of trading symbols

        Returns:
            Dictionary of quotes
        """
        if not self.fyers:
            raise ValueError("Fyers not initialized. Please login first.")

        data = {"symbols": ",".join(symbols)}
        response = self.fyers.quotes(data)

        return response

    def get_market_depth(self, symbol: str) -> Dict[str, Any]:
        """
        Get market depth for a symbol

        Args:
            symbol: Trading symbol

        Returns:
            Dictionary with market depth data
        """
        if not self.fyers:
            raise ValueError("Fyers not initialized. Please login first.")

        data = {"symbol": symbol, "ohlcv_flag": "1"}
        response = self.fyers.depth(data)

        return response

    def search_symbols(self, query: str) -> List[Dict[str, Any]]:
        """
        Search for symbols (Note: Fyers API may not have direct search)

        Args:
            query: Search query

        Returns:
            List of matching symbols
        """
        # Fyers doesn't have a direct search API
        # You would typically download the master symbols file
        # and search locally

        if self.logger:
            self.logger.warning(
                "Symbol search not directly available in Fyers API. "
                "Download master symbols file for offline search."
            )

        return []

    @staticmethod
    def get_symbol_format(
        exchange: str,
        symbol: str,
        segment: str = "INDEX"
    ) -> str:
        """
        Get properly formatted Fyers symbol

        Args:
            exchange: Exchange (NSE, BSE, MCX, etc.)
            symbol: Symbol name (NIFTY50, SBIN, etc.)
            segment: Segment (INDEX, EQ, FUT, etc.)

        Returns:
            Formatted symbol string

        Examples:
            NSE:NIFTY50-INDEX
            NSE:SBIN-EQ
            NSE:NIFTY24DECFUT
        """
        if segment:
            return f"{exchange}:{symbol}-{segment}"
        else:
            return f"{exchange}:{symbol}"

    @staticmethod
    def parse_resolution(interval: str) -> str:
        """
        Convert standard interval to Fyers resolution format

        Args:
            interval: Standard interval (1min, 5min, 15min, 30min, 1h, 1d)

        Returns:
            Fyers resolution format

        Fyers resolution formats:
            1, 2, 3, 5, 10, 15, 20, 30 - minutes
            60, 120, 240 - hours (in minutes)
            1D - day
            1W - week
            1M - month
        """
        interval_map = {
            'minute': '1',
            '1min': '1',
            '2min': '2',
            '3min': '3',
            '5min': '5',
            '10min': '10',
            '15min': '15',
            '20min': '20',
            '30min': '30',
            '60min': '60',
            '1h': '60',
            '2h': '120',
            '4h': '240',
            'day': 'D',
            '1d': 'D',
            'week': '1W',
            '1w': '1W',
            'month': '1M',
            '1M': '1M'
        }

        return interval_map.get(interval.lower(), 'D')

    def get_funds(self) -> Dict[str, Any]:
        """
        Get available funds information

        Returns:
            Dictionary with funds data
        """
        if not self.fyers:
            raise ValueError("Fyers not initialized. Please login first.")

        response = self.fyers.funds()

        if self.logger:
            self.logger.info("Retrieved funds information")

        return response

    def get_holdings(self) -> Dict[str, Any]:
        """
        Get portfolio holdings

        Returns:
            Dictionary with holdings data
        """
        if not self.fyers:
            raise ValueError("Fyers not initialized. Please login first.")

        response = self.fyers.holdings()

        if self.logger:
            self.logger.info("Retrieved holdings")

        return response

    def get_positions(self) -> Dict[str, Any]:
        """
        Get current positions

        Returns:
            Dictionary with positions data
        """
        if not self.fyers:
            raise ValueError("Fyers not initialized. Please login first.")

        response = self.fyers.positions()

        if self.logger:
            self.logger.info("Retrieved positions")

        return response

    def place_order(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Place an order

        Args:
            order_data: Order details
                - symbol: Trading symbol
                - qty: Quantity
                - type: Order type (1=Limit, 2=Market, 3=Stop, 4=Stoplimit)
                - side: Side (1=Buy, -1=Sell)
                - productType: Product type (INTRADAY, CNC, MARGIN, CO, BO)
                - limitPrice: Limit price (for limit orders)
                - stopPrice: Stop price (for stop orders)
                - validity: Validity (DAY, IOC)

        Returns:
            Order response
        """
        if not self.fyers:
            raise ValueError("Fyers not initialized. Please login first.")

        response = self.fyers.place_order(order_data)

        if self.logger:
            self.logger.info(f"Order placed: {order_data.get('symbol')}")

        return response
