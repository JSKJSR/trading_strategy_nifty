"""
Data Manager - Handles Zerodha API integration and data fetching
"""

from kiteconnect import KiteConnect
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import os
import pickle


class DataManager:
    """
    Manages data fetching from Zerodha API and local caching

    Uses dependency injection - doesn't directly depend on other modules
    """

    def __init__(self, config: Dict[str, Any], logger=None):
        """
        Initialize Data Manager

        Args:
            config: Configuration dictionary
            logger: Logger instance (injected)
        """
        self.config = config
        self.logger = logger
        self.kite = None
        self.instruments = None
        self.cache = {}
        self.cache_duration = config.get('data', {}).get('cache_duration', 300)  # 5 min default

        self._initialize_kite()

    def _initialize_kite(self) -> None:
        """Initialize KiteConnect instance"""
        zerodha_config = self.config.get('zerodha', {})
        api_key = zerodha_config.get('api_key')
        access_token = zerodha_config.get('access_token')

        if not api_key:
            raise ValueError("Zerodha API key is required")

        self.kite = KiteConnect(api_key=api_key)

        if access_token:
            self.kite.set_access_token(access_token)

        if self.logger:
            self.logger.info("KiteConnect initialized successfully")

    def login(self, request_token: str) -> Dict[str, Any]:
        """
        Complete login process and get access token

        This exchanges the request_token (obtained after user login) for an access_token.

        Authentication Flow:
        1. User visits: https://kite.zerodha.com/connect/login?v=3&api_key=xxx
        2. After login, Zerodha redirects with request_token
        3. This method exchanges request_token for access_token
        4. Access token is valid until 6:00 AM IST next day

        For easier login, use the login.py script:
            python login.py

        Args:
            request_token: Request token from Zerodha redirect URL

        Returns:
            Dictionary containing access_token, user_id, user_name, email, etc.

        Raises:
            ValueError: If API secret is not configured
            Exception: If token exchange fails
        """
        zerodha_config = self.config.get('zerodha', {})
        api_secret = zerodha_config.get('api_secret')

        if not api_secret:
            raise ValueError("Zerodha API secret is required for login")

        # Generate session using KiteConnect (handles checksum internally)
        session_data = self.kite.generate_session(request_token, api_secret=api_secret)
        access_token = session_data['access_token']

        # Set access token for future API calls
        self.kite.set_access_token(access_token)

        if self.logger:
            self.logger.info(f"Login successful for user: {session_data.get('user_id')}")
            self.logger.info(f"Access token generated (valid until 6:00 AM IST)")

        return session_data

    def get_instruments(self, exchange: str = "NFO") -> pd.DataFrame:
        """
        Get list of instruments from exchange

        Args:
            exchange: Exchange name (NSE, NFO, BSE, etc.)

        Returns:
            DataFrame of instruments
        """
        cache_key = f"instruments_{exchange}"

        # Check cache
        if cache_key in self.cache:
            cached_data, timestamp = self.cache[cache_key]
            if (datetime.now() - timestamp).seconds < self.cache_duration:
                return cached_data

        # Fetch from API
        instruments = self.kite.instruments(exchange)
        df = pd.DataFrame(instruments)

        # Cache data
        self.cache[cache_key] = (df, datetime.now())

        if self.logger:
            self.logger.info(f"Fetched {len(df)} instruments from {exchange}")

        return df

    def get_historical_data(
        self,
        instrument_token: int,
        from_date: datetime,
        to_date: datetime,
        interval: str = "day"
    ) -> pd.DataFrame:
        """
        Get historical data for instrument

        Args:
            instrument_token: Instrument token
            from_date: Start date
            to_date: End date
            interval: Data interval (minute, day, etc.)

        Returns:
            DataFrame with OHLCV data
        """
        data = self.kite.historical_data(
            instrument_token=instrument_token,
            from_date=from_date,
            to_date=to_date,
            interval=interval
        )

        df = pd.DataFrame(data)

        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)

        if self.logger:
            self.logger.debug(f"Fetched {len(df)} candles for token {instrument_token}")

        return df

    def get_quote(self, symbols: List[str]) -> Dict[str, Any]:
        """
        Get real-time quotes for symbols

        Args:
            symbols: List of trading symbols

        Returns:
            Dictionary of quotes
        """
        cache_key = f"quote_{'_'.join(symbols)}"

        # Check cache
        if cache_key in self.cache:
            cached_data, timestamp = self.cache[cache_key]
            if (datetime.now() - timestamp).seconds < 5:  # 5 second cache for quotes
                return cached_data

        # Fetch from API
        quotes = self.kite.quote(symbols)

        # Cache data
        self.cache[cache_key] = (quotes, datetime.now())

        return quotes

    def get_ltp(self, symbols: List[str]) -> Dict[str, float]:
        """
        Get Last Traded Price for symbols

        Args:
            symbols: List of trading symbols

        Returns:
            Dictionary of symbol -> LTP
        """
        return self.kite.ltp(symbols)

    def search_instruments(
        self,
        query: str,
        exchange: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Search instruments by name

        Args:
            query: Search query
            exchange: Optional exchange filter

        Returns:
            DataFrame of matching instruments
        """
        if self.instruments is None:
            if exchange:
                self.instruments = self.get_instruments(exchange)
            else:
                # Get from all exchanges
                self.instruments = pd.concat([
                    self.get_instruments("NSE"),
                    self.get_instruments("NFO"),
                ])

        # Search in tradingsymbol and name columns
        mask = (
            self.instruments['tradingsymbol'].str.contains(query, case=False, na=False) |
            self.instruments['name'].str.contains(query, case=False, na=False)
        )

        results = self.instruments[mask]

        if self.logger:
            self.logger.debug(f"Found {len(results)} instruments matching '{query}'")

        return results

    def save_historical_data(
        self,
        df: pd.DataFrame,
        symbol: str,
        path: Optional[str] = None
    ) -> None:
        """
        Save historical data to disk

        Args:
            df: DataFrame to save
            symbol: Symbol name
            path: Optional custom path
        """
        if path is None:
            path = self.config.get('data', {}).get('historical_data_path', 'data/historical')

        if not os.path.exists(path):
            os.makedirs(path)

        filepath = os.path.join(path, f"{symbol}.csv")
        df.to_csv(filepath)

        if self.logger:
            self.logger.info(f"Saved historical data for {symbol} to {filepath}")

    def load_historical_data(
        self,
        symbol: str,
        path: Optional[str] = None
    ) -> Optional[pd.DataFrame]:
        """
        Load historical data from disk

        Args:
            symbol: Symbol name
            path: Optional custom path

        Returns:
            DataFrame or None if not found
        """
        if path is None:
            path = self.config.get('data', {}).get('historical_data_path', 'data/historical')

        filepath = os.path.join(path, f"{symbol}.csv")

        if not os.path.exists(filepath):
            return None

        df = pd.read_csv(filepath, index_col=0, parse_dates=True)

        if self.logger:
            self.logger.info(f"Loaded historical data for {symbol} from {filepath}")

        return df

    def clear_cache(self) -> None:
        """Clear all cached data"""
        self.cache.clear()
        if self.logger:
            self.logger.info("Cache cleared")
