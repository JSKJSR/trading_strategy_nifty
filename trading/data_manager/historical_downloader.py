"""
Historical Data Downloader - Downloads historical data from Zerodha and saves to database
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import pandas as pd
import time


class HistoricalDataDownloader:
    """
    Downloads and manages historical data from Zerodha API

    Handles rate limiting, data validation, and database storage
    """

    def __init__(
        self,
        data_manager: Any,
        db_manager: Any,
        logger=None
    ):
        """
        Initialize downloader

        Args:
            data_manager: DataManager instance for API calls
            db_manager: DatabaseManager instance for storage
            logger: Logger instance (optional)
        """
        self.data_manager = data_manager
        self.db_manager = db_manager
        self.logger = logger

        # Rate limiting (3 requests per second max for Zerodha)
        self.rate_limit_delay = 0.34  # ~3 requests/second

    def download_and_save(
        self,
        instrument_token: int,
        tradingsymbol: str,
        from_date: datetime,
        to_date: datetime,
        interval: str = "day",
        include_oi: bool = False,
        continuous: bool = False,
        skip_if_exists: bool = True
    ) -> int:
        """
        Download historical data and save to database

        Args:
            instrument_token: Instrument token
            tradingsymbol: Trading symbol
            from_date: Start date
            to_date: End date
            interval: Candle interval (minute, day, etc.)
            include_oi: Include Open Interest data (for F&O)
            continuous: Get continuous data for futures/options
            skip_if_exists: Skip download if data already exists

        Returns:
            Number of candles saved
        """
        session = self.db_manager.get_session()

        try:
            # Check if data already exists
            if skip_if_exists:
                exists = self.db_manager.check_historical_data_exists(
                    session,
                    instrument_token,
                    interval,
                    from_date,
                    to_date
                )

                if exists:
                    if self.logger:
                        self.logger.info(
                            f"Data already exists for {tradingsymbol} "
                            f"({from_date.date()} to {to_date.date()}), skipping"
                        )
                    return 0

            # Download data from Zerodha
            if self.logger:
                self.logger.info(
                    f"Downloading {interval} data for {tradingsymbol} "
                    f"from {from_date.date()} to {to_date.date()}"
                )

            # Call Zerodha API
            df = self.data_manager.get_historical_data(
                instrument_token=instrument_token,
                from_date=from_date,
                to_date=to_date,
                interval=interval
            )

            if df.empty:
                if self.logger:
                    self.logger.warning(f"No data received for {tradingsymbol}")
                return 0

            # Convert DataFrame to list of dictionaries for database
            historical_data = []

            for idx, row in df.iterrows():
                candle = {
                    'instrument_token': instrument_token,
                    'tradingsymbol': tradingsymbol,
                    'timestamp': idx,  # Index is the timestamp
                    'interval': interval,
                    'open': float(row['open']),
                    'high': float(row['high']),
                    'low': float(row['low']),
                    'close': float(row['close']),
                    'volume': int(row['volume']),
                    'oi': int(row.get('oi', 0)) if include_oi else None
                }
                historical_data.append(candle)

            # Save to database
            count = self.db_manager.save_historical_data_bulk(session, historical_data)

            if self.logger:
                self.logger.info(f"Saved {count} candles for {tradingsymbol}")

            # Rate limiting
            time.sleep(self.rate_limit_delay)

            return count

        except Exception as e:
            if self.logger:
                self.logger.error(
                    f"Error downloading data for {tradingsymbol}: {e}",
                    exc_info=True
                )
            session.rollback()
            return 0

        finally:
            session.close()

    def download_multiple_instruments(
        self,
        instruments: List[Dict[str, Any]],
        from_date: datetime,
        to_date: datetime,
        interval: str = "day",
        include_oi: bool = False
    ) -> Dict[str, int]:
        """
        Download data for multiple instruments

        Args:
            instruments: List of instrument dicts with 'instrument_token' and 'tradingsymbol'
            from_date: Start date
            to_date: End date
            interval: Candle interval
            include_oi: Include OI data

        Returns:
            Dictionary mapping symbol to number of candles saved
        """
        results = {}

        total = len(instruments)
        if self.logger:
            self.logger.info(f"Downloading data for {total} instruments")

        for idx, instrument in enumerate(instruments, 1):
            symbol = instrument['tradingsymbol']
            token = instrument['instrument_token']

            if self.logger:
                self.logger.info(f"Progress: {idx}/{total} - {symbol}")

            count = self.download_and_save(
                instrument_token=token,
                tradingsymbol=symbol,
                from_date=from_date,
                to_date=to_date,
                interval=interval,
                include_oi=include_oi
            )

            results[symbol] = count

        return results

    def download_date_range_in_chunks(
        self,
        instrument_token: int,
        tradingsymbol: str,
        from_date: datetime,
        to_date: datetime,
        interval: str = "day",
        chunk_days: int = 60
    ) -> int:
        """
        Download data in chunks to avoid API limits

        For minute-level data, Zerodha limits to 60 days per request.
        This method chunks the date range accordingly.

        Args:
            instrument_token: Instrument token
            tradingsymbol: Trading symbol
            from_date: Start date
            to_date: End date
            interval: Candle interval
            chunk_days: Days per chunk

        Returns:
            Total number of candles saved
        """
        total_candles = 0
        current_date = from_date

        while current_date < to_date:
            chunk_end = min(current_date + timedelta(days=chunk_days), to_date)

            if self.logger:
                self.logger.info(
                    f"Downloading chunk: {current_date.date()} to {chunk_end.date()}"
                )

            count = self.download_and_save(
                instrument_token=instrument_token,
                tradingsymbol=tradingsymbol,
                from_date=current_date,
                to_date=chunk_end,
                interval=interval,
                skip_if_exists=False  # Don't skip for chunks
            )

            total_candles += count
            current_date = chunk_end + timedelta(days=1)

        if self.logger:
            self.logger.info(
                f"Downloaded {total_candles} total candles for {tradingsymbol}"
            )

        return total_candles

    def get_from_database(
        self,
        instrument_token: int,
        interval: str,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Retrieve historical data from database as DataFrame

        Args:
            instrument_token: Instrument token
            interval: Candle interval
            from_date: Start date (optional)
            to_date: End date (optional)

        Returns:
            DataFrame with OHLCV data
        """
        session = self.db_manager.get_session()

        try:
            data = self.db_manager.get_historical_data(
                session,
                instrument_token,
                interval,
                from_date,
                to_date
            )

            if not data:
                return pd.DataFrame()

            # Convert to DataFrame
            df = pd.DataFrame([
                {
                    'timestamp': d.timestamp,
                    'open': d.open,
                    'high': d.high,
                    'low': d.low,
                    'close': d.close,
                    'volume': d.volume,
                    'oi': d.oi
                }
                for d in data
            ])

            # Set timestamp as index
            df.set_index('timestamp', inplace=True)

            return df

        finally:
            session.close()

    def update_instruments_in_db(self, exchange: str = "NFO") -> int:
        """
        Download and save instrument list to database

        Args:
            exchange: Exchange name (NFO, NSE, etc.)

        Returns:
            Number of instruments saved
        """
        session = self.db_manager.get_session()

        try:
            if self.logger:
                self.logger.info(f"Downloading instruments from {exchange}")

            # Get instruments from API
            instruments_df = self.data_manager.get_instruments(exchange)

            # Convert to list of dicts
            instruments = []
            for _, row in instruments_df.iterrows():
                inst = {
                    'instrument_token': row['instrument_token'],
                    'exchange_token': row.get('exchange_token'),
                    'tradingsymbol': row['tradingsymbol'],
                    'name': row.get('name', ''),
                    'expiry': pd.to_datetime(row['expiry']) if pd.notna(row.get('expiry')) else None,
                    'strike': float(row['strike']) if pd.notna(row.get('strike')) else None,
                    'tick_size': float(row.get('tick_size', 0)),
                    'lot_size': int(row.get('lot_size', 1)),
                    'instrument_type': row.get('instrument_type', ''),
                    'segment': row.get('segment', ''),
                    'exchange': row['exchange']
                }
                instruments.append(inst)

            # Save to database
            count = self.db_manager.save_instruments(session, instruments)

            if self.logger:
                self.logger.info(f"Saved {count} instruments from {exchange}")

            return count

        except Exception as e:
            if self.logger:
                self.logger.error(f"Error updating instruments: {e}", exc_info=True)
            session.rollback()
            return 0

        finally:
            session.close()
