#!/usr/bin/env python3
"""
Fyers Historical Data Downloader

Downloads historical data from Fyers API v3 and saves to local database.

Usage:
    # Download NIFTY 50 data
    python download_fyers_data.py --symbol NSE:NIFTY50-INDEX --from 2024-01-01 --to 2024-11-11

    # Download with specific resolution
    python download_fyers_data.py --symbol NSE:NIFTY50-INDEX --from 2024-01-01 --to 2024-11-11 --resolution D

    # Download Bank Nifty
    python download_fyers_data.py --symbol NSE:NIFTYBANK-INDEX --from 2024-01-01 --to 2024-11-11

    # Download equity symbol
    python download_fyers_data.py --symbol NSE:SBIN-EQ --from 2024-01-01 --to 2024-11-11
"""

import argparse
from datetime import datetime, timedelta
import sys
import os
import pandas as pd

# Add project root directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils import ConfigLoader, setup_logger
from src.data_manager import FyersDataManager
from src.database import DatabaseManager


def parse_date(date_string: str) -> datetime:
    """Parse date string to datetime"""
    try:
        return datetime.strptime(date_string, '%Y-%m-%d')
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid date format: {date_string}. Use YYYY-MM-DD")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="Download historical data from Fyers API v3",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download NIFTY 50 daily data
  python download_fyers_data.py --symbol NSE:NIFTY50-INDEX --from 2024-01-01 --to 2024-11-11

  # Download Bank Nifty
  python download_fyers_data.py --symbol NSE:NIFTYBANK-INDEX --from 2024-01-01 --to 2024-11-11

  # Download with 15-minute resolution
  python download_fyers_data.py --symbol NSE:NIFTY50-INDEX --from 2024-11-01 --to 2024-11-11 --resolution 15

  # Download equity
  python download_fyers_data.py --symbol NSE:SBIN-EQ --from 2024-01-01 --to 2024-11-11

Fyers Symbol Formats:
  - Indices: NSE:NIFTY50-INDEX, NSE:NIFTYBANK-INDEX
  - Equities: NSE:SBIN-EQ, NSE:RELIANCE-EQ
  - Futures: NSE:NIFTY24DECFUT
  - Options: NSE:NIFTY2411620000CE

Resolutions:
  - Minutes: 1, 2, 3, 5, 10, 15, 20, 30
  - Hours: 60, 120, 240 (in minutes)
  - Day: D
  - Week: 1W
  - Month: 1M
        """
    )

    parser.add_argument('--symbol', required=True,
                       help='Fyers symbol (e.g., NSE:NIFTY50-INDEX)')
    parser.add_argument('--from', dest='from_date', type=parse_date, required=True,
                       help='Start date (YYYY-MM-DD)')
    parser.add_argument('--to', dest='to_date', type=parse_date, required=True,
                       help='End date (YYYY-MM-DD)')
    parser.add_argument('--resolution', default='D',
                       help='Data resolution (default: D for daily)')
    parser.add_argument('--config', default='config/config.yaml',
                       help='Path to config file')

    args = parser.parse_args()

    # Validate dates
    if args.from_date > args.to_date:
        print("Error: Start date must be before end date")
        sys.exit(1)

    # Load configuration
    try:
        config = ConfigLoader.load_config(args.config)
    except Exception as e:
        print(f"Error loading config: {e}")
        sys.exit(1)

    # Setup logger
    logger = setup_logger(
        name="fyers_downloader",
        log_file=config.get('logging', {}).get('file_path', 'logs/trading.log'),
        level=config.get('logging', {}).get('level', 'INFO'),
        console_output=True
    )

    logger.info("="*70)
    logger.info("Fyers Historical Data Downloader")
    logger.info("="*70)

    # Initialize managers
    try:
        fyers_dm = FyersDataManager(config, logger)
        db_manager = DatabaseManager(config)

        # Create tables if they don't exist
        db_manager.create_tables()
        logger.info("Database initialized")

    except Exception as e:
        logger.error(f"Error initializing: {e}", exc_info=True)
        sys.exit(1)

    # Download historical data
    logger.info(f"Downloading data for {args.symbol}")
    logger.info(f"Date range: {args.from_date.date()} to {args.to_date.date()}")
    logger.info(f"Resolution: {args.resolution}")

    # Check if we need chunking for intraday data
    days_diff = (args.to_date - args.from_date).days
    intraday_resolutions = ['1', '2', '3', '5', '10', '15', '20', '30', '45', '60', '120', '180', '240']
    needs_chunking = args.resolution in intraday_resolutions and days_diff > 100

    try:
        if needs_chunking:
            logger.info(f"Date range ({days_diff} days) exceeds 100-day limit for intraday data")
            logger.info("Downloading data in chunks...")

            # Download in 90-day chunks (leaving buffer)
            chunk_size = 90
            all_data = []
            current_date = args.from_date

            while current_date < args.to_date:
                chunk_end = min(current_date + timedelta(days=chunk_size), args.to_date)

                logger.info(f"Downloading chunk: {current_date.date()} to {chunk_end.date()}")

                chunk_df = fyers_dm.get_historical_data(
                    symbol=args.symbol,
                    resolution=args.resolution,
                    from_date=current_date,
                    to_date=chunk_end
                )

                if not chunk_df.empty:
                    all_data.append(chunk_df)

                current_date = chunk_end + timedelta(days=1)

            # Combine all chunks
            if all_data:
                df = pd.concat(all_data)
                df = df[~df.index.duplicated(keep='first')]  # Remove duplicates
                df.sort_index(inplace=True)
            else:
                df = pd.DataFrame()
        else:
            # Fetch data from Fyers in one call
            df = fyers_dm.get_historical_data(
                symbol=args.symbol,
                resolution=args.resolution,
                from_date=args.from_date,
                to_date=args.to_date
            )

        if df.empty:
            logger.warning("No data received")
            return

        logger.info(f"Retrieved {len(df)} candles")

        # Display data preview
        print("\n" + "="*70)
        print("Data Preview")
        print("="*70)
        print(df.head(10))
        print(f"\nTotal candles: {len(df)}")
        print(f"Date range: {df.index[0]} to {df.index[-1]}")
        print(f"Columns: {list(df.columns)}")

        # Save to database
        session = db_manager.get_session()

        try:
            # Extract instrument token from symbol
            # For Fyers, we'll use a hash of the symbol as token
            import hashlib
            instrument_token = int(hashlib.md5(args.symbol.encode()).hexdigest()[:8], 16)

            # Get tradingsymbol (part after colon)
            tradingsymbol = args.symbol.split(':')[-1] if ':' in args.symbol else args.symbol

            # Prepare data for database
            historical_data = []
            for idx, row in df.iterrows():
                candle = {
                    'instrument_token': instrument_token,
                    'tradingsymbol': tradingsymbol,
                    'timestamp': idx,
                    'interval': args.resolution,
                    'open': float(row['open']),
                    'high': float(row['high']),
                    'low': float(row['low']),
                    'close': float(row['close']),
                    'volume': int(row['volume']),
                    'oi': None
                }
                historical_data.append(candle)

            # Save to database
            count = db_manager.save_historical_data_bulk(session, historical_data)

            logger.info(f"Saved {count} candles to database")

            print("\n" + "="*70)
            print(f"SUCCESS: Saved {count} candles to database")
            print("="*70)

            # Display statistics
            print("\nData Statistics:")
            print(f"  High: {df['high'].max():.2f}")
            print(f"  Low: {df['low'].min():.2f}")
            print(f"  Average Close: {df['close'].mean():.2f}")
            print(f"  Total Volume: {df['volume'].sum():,.0f}")

            if len(df) > 1:
                returns = df['close'].pct_change().dropna()
                print(f"  Average Daily Return: {returns.mean()*100:.2f}%")
                print(f"  Volatility (Std Dev): {returns.std()*100:.2f}%")

            print("\n" + "="*70 + "\n")

        except Exception as e:
            logger.error(f"Error saving to database: {e}", exc_info=True)
            session.rollback()
            raise

        finally:
            session.close()

    except Exception as e:
        logger.error(f"Error downloading data: {e}", exc_info=True)
        sys.exit(1)

    logger.info("Done")


if __name__ == "__main__":
    main()
