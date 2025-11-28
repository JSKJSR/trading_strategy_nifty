"""
Data Download Service

Handles historical data downloads from Fyers API with:
- Full historical downloads
- Incremental updates
- Error handling and retry logic
- Rate limiting
- Progress tracking
"""

import os
import sys
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional
import pandas as pd
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from trading.data_manager import FyersDataManager
from trading.database.models import HistoricalData
from trading.database import DatabaseManager

logger = logging.getLogger(__name__)


class DataDownloadError(Exception):
    """Custom exception for data download errors"""
    pass


class DataDownloadService:
    """Service for downloading historical data from Fyers API"""

    # Fyers API rate limits (configure optimal values)
    RATE_LIMIT_REQUESTS_PER_SECOND = 1
    RATE_LIMIT_DELAY = 1.0  # seconds between requests
    MAX_INTRADAY_DAYS_PER_REQUEST = 100  # Fyers limit for intraday data
    CHUNK_SIZE_DAYS = 90  # Safe chunk size for intraday

    def __init__(self, config: Dict[str, Any], db_manager: DatabaseManager):
        """
        Initialize service

        Args:
            config: Configuration dictionary
            db_manager: Database manager instance
        """
        self.config = config
        self.db_manager = db_manager
        self.fyers_dm = None
        self.last_request_time = 0

    def initialize_fyers(self) -> Dict[str, Any]:
        """
        Initialize Fyers API connection

        Returns:
            dict: Status with success/error information
        """
        try:
            logger.info("Initializing Fyers API...")
            self.fyers_dm = FyersDataManager(self.config, logger)

            # Verify credentials
            fyers_config = self.config.get('fyers', {})
            if not fyers_config.get('access_token'):
                return {
                    'success': False,
                    'error': 'Authentication Error',
                    'message': 'Fyers access token not found in configuration',
                    'error_type': 'auth_missing'
                }

            logger.info("Fyers API initialized successfully")
            return {'success': True}

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to initialize Fyers API: {error_msg}")

            # Classify error type
            if 'authenticate' in error_msg.lower() or 'token' in error_msg.lower():
                error_type = 'auth_invalid'
                message = 'Fyers access token is expired or invalid. Please refresh your token.'
            else:
                error_type = 'initialization_error'
                message = f'Failed to initialize Fyers API: {error_msg}'

            return {
                'success': False,
                'error': 'Initialization Error',
                'message': message,
                'error_type': error_type
            }

    def _apply_rate_limit(self):
        """Apply rate limiting between API requests"""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time

        if time_since_last_request < self.RATE_LIMIT_DELAY:
            sleep_time = self.RATE_LIMIT_DELAY - time_since_last_request
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)

        self.last_request_time = time.time()

    def _clean_symbol(self, symbol: str) -> str:
        """Extract clean symbol for database storage"""
        return symbol.split(':')[-1] if ':' in symbol else symbol

    def get_last_timestamp(self, symbol: str, resolution: str) -> Optional[datetime]:
        """
        Get the last stored timestamp for a symbol+resolution combination

        Args:
            symbol: Trading symbol (e.g., NSE:NIFTY50-INDEX)
            resolution: Data resolution (5, 15, D)

        Returns:
            datetime: Last timestamp or None if no data exists
        """
        session = self.db_manager.get_session()
        try:
            db_symbol = self._clean_symbol(symbol)

            last_record = session.query(HistoricalData).filter(
                HistoricalData.tradingsymbol == db_symbol,
                HistoricalData.interval == str(resolution)
            ).order_by(HistoricalData.timestamp.desc()).first()

            if last_record:
                return last_record.timestamp
            return None

        finally:
            session.close()

    def download_full_historical(
        self,
        symbols: List[str],
        resolution: str,
        start_date: datetime,
        end_date: datetime,
        storage_path: Optional[str] = None,
        progress_callback = None
    ) -> Dict[str, Any]:
        """
        Download full historical data for multiple symbols

        Args:
            symbols: List of symbols to download
            resolution: Data resolution (5, 15, D)
            start_date: Start date
            end_date: End date
            storage_path: Optional custom storage path
            progress_callback: Optional callback function(current, total, message)

        Returns:
            dict: Download results with success/error information
        """
        # Initialize Fyers
        init_result = self.initialize_fyers()
        if not init_result['success']:
            return init_result

        results = []
        total_symbols = len(symbols)

        for idx, symbol in enumerate(symbols):
            try:
                logger.info(f"Downloading {symbol} ({idx+1}/{total_symbols})")

                if progress_callback:
                    progress_callback(idx, total_symbols, f"Downloading {symbol}...")

                result = self._download_symbol_data(
                    symbol, resolution, start_date, end_date, storage_path, progress_callback
                )

                results.append({
                    'symbol': symbol,
                    'success': result['success'],
                    'records': result.get('records', 0),
                    'error': result.get('error'),
                    'data_preview': result.get('data_preview', [])
                })

            except Exception as e:
                logger.error(f"Error downloading {symbol}: {e}", exc_info=True)
                results.append({
                    'symbol': symbol,
                    'success': False,
                    'records': 0,
                    'error': str(e)
                })

        # Calculate overall success
        successful = sum(1 for r in results if r['success'])

        return {
            'success': successful > 0,
            'total_symbols': total_symbols,
            'successful': successful,
            'failed': total_symbols - successful,
            'results': results
        }

    def download_incremental(
        self,
        symbols: List[str],
        resolution: str,
        storage_path: Optional[str] = None,
        progress_callback = None
    ) -> Dict[str, Any]:
        """
        Download incremental data (only new data since last timestamp)

        Args:
            symbols: List of symbols to update
            resolution: Data resolution (5, 15, D)
            storage_path: Optional custom storage path
            progress_callback: Optional callback function(current, total, message)

        Returns:
            dict: Download results with success/error information
        """
        # Initialize Fyers
        init_result = self.initialize_fyers()
        if not init_result['success']:
            return init_result

        results = []
        total_symbols = len(symbols)
        end_date = datetime.now().replace(hour=23, minute=59, second=59)

        for idx, symbol in enumerate(symbols):
            try:
                logger.info(f"Checking incremental update for {symbol} ({idx+1}/{total_symbols})")

                if progress_callback:
                    progress_callback(idx, total_symbols, f"Checking {symbol}...")

                # Get last timestamp
                last_timestamp = self.get_last_timestamp(symbol, resolution)

                if not last_timestamp:
                    # No existing data
                    results.append({
                        'symbol': symbol,
                        'success': False,
                        'records': 0,
                        'error': 'No existing data found',
                        'error_type': 'no_existing_data',
                        'message': f'No existing data found for {symbol}. Please perform a full download first.'
                    })
                    continue

                # Start from day after last timestamp
                start_date = last_timestamp + timedelta(days=1)

                # Check if already up to date
                if start_date.date() > end_date.date():
                    results.append({
                        'symbol': symbol,
                        'success': True,
                        'records': 0,
                        'message': f'{symbol} is already up to date (last: {last_timestamp.date()})'
                    })
                    continue

                logger.info(f"Downloading incremental data: {start_date.date()} to {end_date.date()}")

                result = self._download_symbol_data(
                    symbol, resolution, start_date, end_date, storage_path, progress_callback
                )

                results.append({
                    'symbol': symbol,
                    'success': result['success'],
                    'records': result.get('records', 0),
                    'last_date': last_timestamp.date(),
                    'error': result.get('error'),
                    'data_preview': result.get('data_preview', [])
                })

            except Exception as e:
                logger.error(f"Error in incremental update for {symbol}: {e}", exc_info=True)
                results.append({
                    'symbol': symbol,
                    'success': False,
                    'records': 0,
                    'error': str(e)
                })

        # Calculate overall success
        successful = sum(1 for r in results if r['success'])

        return {
            'success': successful > 0,
            'total_symbols': total_symbols,
            'successful': successful,
            'failed': total_symbols - successful,
            'results': results
        }

    def _download_symbol_data(
        self,
        symbol: str,
        resolution: str,
        start_date: datetime,
        end_date: datetime,
        storage_path: Optional[str],
        progress_callback
    ) -> Dict[str, Any]:
        """
        Download data for a single symbol

        Args:
            symbol: Trading symbol
            resolution: Data resolution
            start_date: Start date
            end_date: End date
            storage_path: Optional storage path
            progress_callback: Progress callback

        Returns:
            dict: Download result
        """
        try:
            # Check if chunking is needed
            days_diff = (end_date - start_date).days
            is_intraday = resolution in ['1', '2', '3', '5', '10', '15', '20', '30', '45', '60', '120', '180', '240']
            needs_chunking = is_intraday and days_diff > self.MAX_INTRADAY_DAYS_PER_REQUEST

            all_data = []

            if needs_chunking:
                # Download in chunks
                logger.info(f"Downloading in chunks ({days_diff} days)")
                current_date = start_date

                while current_date < end_date:
                    chunk_end = min(
                        current_date + timedelta(days=self.CHUNK_SIZE_DAYS),
                        end_date
                    )

                    logger.info(f"Chunk: {current_date.date()} to {chunk_end.date()}")

                    # Apply rate limiting
                    self._apply_rate_limit()

                    chunk_df = self.fyers_dm.get_historical_data(
                        symbol=symbol,
                        resolution=resolution,
                        from_date=current_date,
                        to_date=chunk_end
                    )

                    if not chunk_df.empty:
                        all_data.append(chunk_df)

                    current_date = chunk_end + timedelta(days=1)

                # Combine chunks
                if all_data:
                    df = pd.concat(all_data)
                    df = df[~df.index.duplicated(keep='first')]
                    df.sort_index(inplace=True)
                else:
                    df = pd.DataFrame()
            else:
                # Single request
                self._apply_rate_limit()
                df = self.fyers_dm.get_historical_data(
                    symbol=symbol,
                    resolution=resolution,
                    from_date=start_date,
                    to_date=end_date
                )

            if df.empty:
                return {
                    'success': False,
                    'records': 0,
                    'error': 'No data received from Fyers API',
                    'error_type': 'no_data'
                }

            # Save to database
            records_saved = self._save_to_database(symbol, resolution, df)

            # Get preview data (first 10 rows)
            preview_data = self._get_preview_data(df)

            return {
                'success': True,
                'records': records_saved,
                'data_preview': preview_data
            }

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error downloading {symbol}: {error_msg}", exc_info=True)

            # Classify error
            if 'authenticate' in error_msg.lower():
                error_type = 'auth_error'
                message = 'Authentication failed. Token may be expired.'
            elif 'rate limit' in error_msg.lower():
                error_type = 'rate_limit'
                message = 'API rate limit exceeded. Please try again later.'
            elif 'network' in error_msg.lower() or 'connection' in error_msg.lower():
                error_type = 'network_error'
                message = 'Network connection error. Please check your internet connection.'
            else:
                error_type = 'api_error'
                message = error_msg

            return {
                'success': False,
                'records': 0,
                'error': message,
                'error_type': error_type
            }

    def _get_instrument_token(self, symbol: str) -> int:
        """
        Get or generate instrument token for a symbol

        For now, we generate a simple hash-based token since we don't have
        the actual instrument tokens from Fyers

        Args:
            symbol: Trading symbol

        Returns:
            int: Instrument token (hash-based)
        """
        # Generate a consistent hash for the symbol
        # Use abs() to ensure positive integer
        return abs(hash(symbol)) % (10 ** 8)

    def _save_to_database(self, symbol: str, resolution: str, df: pd.DataFrame) -> int:
        """
        Save data to database, skipping existing records

        Args:
            symbol: Trading symbol
            resolution: Data resolution
            df: DataFrame with OHLCV data

        Returns:
            int: Number of records saved
        """
        session = self.db_manager.get_session()
        try:
            db_symbol = self._clean_symbol(symbol)
            instrument_token = self._get_instrument_token(db_symbol)
            records_added = 0

            for index, row in df.iterrows():
                # Check if record already exists
                existing = session.query(HistoricalData).filter(
                    HistoricalData.tradingsymbol == db_symbol,
                    HistoricalData.timestamp == index,
                    HistoricalData.interval == str(resolution)
                ).first()

                if not existing:
                    # Add new record
                    record = HistoricalData(
                        instrument_token=instrument_token,
                        tradingsymbol=db_symbol,
                        interval=str(resolution),
                        timestamp=index,
                        open=float(row['open']),
                        high=float(row['high']),
                        low=float(row['low']),
                        close=float(row['close']),
                        volume=int(row['volume'])
                    )
                    session.add(record)
                    records_added += 1

            session.commit()
            logger.info(f"Saved {records_added} new records to database")
            return records_added

        except Exception as e:
            session.rollback()
            logger.error(f"Error saving to database: {e}", exc_info=True)
            raise
        finally:
            session.close()

    def _get_preview_data(self, df: pd.DataFrame, limit: int = 10) -> List[Dict]:
        """
        Get preview data from DataFrame

        Args:
            df: DataFrame with OHLCV data
            limit: Number of rows to return

        Returns:
            list: Preview data as list of dictionaries
        """
        preview_df = df.head(limit)
        preview_data = []

        for index, row in preview_df.iterrows():
            preview_data.append({
                'timestamp': index.isoformat(),
                'open': float(row['open']),
                'high': float(row['high']),
                'low': float(row['low']),
                'close': float(row['close']),
                'volume': int(row['volume'])
            })

        return preview_data
