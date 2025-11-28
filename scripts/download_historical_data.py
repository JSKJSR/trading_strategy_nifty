#!/usr/bin/env python3
"""
Historical Data Downloader Script

Downloads historical data from Zerodha Kite Connect API and saves to local database.

Usage:
    # Download data for a single symbol
    python download_historical_data.py --symbol NIFTY --from 2023-01-01 --to 2023-12-31

    # Download data for multiple symbols
    python download_historical_data.py --symbols NIFTY,BANKNIFTY --from 2023-01-01 --to 2023-12-31

    # Download data for all NIFTY options
    python download_historical_data.py --search "NIFTY24DEC" --from 2024-11-01 --to 2024-12-31

    # Update instruments list
    python download_historical_data.py --update-instruments

    # Download with specific interval
    python download_historical_data.py --symbol NIFTY --from 2024-11-01 --to 2024-11-11 --interval day
"""

import argparse
from datetime import datetime, timedelta
import sys
import os

# Add project root directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils import ConfigLoader, setup_logger
from src.data_manager import DataManager, HistoricalDataDownloader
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
        description="Download historical data from Zerodha Kite Connect",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download NIFTY data for 2023
  python download_historical_data.py --symbol NIFTY --from 2023-01-01 --to 2023-12-31

  # Download multiple symbols
  python download_historical_data.py --symbols NIFTY,BANKNIFTY --from 2023-01-01 --to 2023-12-31

  # Search and download (e.g., all NIFTY Dec 2024 options)
  python download_historical_data.py --search "NIFTY24DEC" --from 2024-11-01 --to 2024-12-31

  # Update instruments list first
  python download_historical_data.py --update-instruments --exchange NFO

  # Download with minute interval (uses chunking automatically)
  python download_historical_data.py --symbol NIFTY --from 2024-11-01 --to 2024-11-11 --interval minute
        """
    )

    parser.add_argument('--symbol', help='Single trading symbol to download')
    parser.add_argument('--symbols', help='Comma-separated list of symbols')
    parser.add_argument('--search', help='Search term to find instruments')
    parser.add_argument('--from', dest='from_date', type=parse_date, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--to', dest='to_date', type=parse_date, help='End date (YYYY-MM-DD)')
    parser.add_argument('--interval', default='day',
                       choices=['minute', '3minute', '5minute', '10minute', '15minute', '30minute', '60minute', 'day'],
                       help='Candle interval (default: day)')
    parser.add_argument('--exchange', default='NFO', help='Exchange (default: NFO)')
    parser.add_argument('--update-instruments', action='store_true',
                       help='Update instruments list in database')
    parser.add_argument('--include-oi', action='store_true',
                       help='Include Open Interest data (for F&O)')
    parser.add_argument('--config', default='config/config.yaml',
                       help='Path to config file (default: config/config.yaml)')
    parser.add_argument('--force', action='store_true',
                       help='Force download even if data exists')

    args = parser.parse_args()

    # Load configuration
    try:
        config = ConfigLoader.load_config(args.config)
    except Exception as e:
        print(f"Error loading config: {e}")
        sys.exit(1)

    # Setup logger
    logger = setup_logger(
        name="historical_downloader",
        log_file=config.get('logging', {}).get('file_path', 'logs/trading.log'),
        level=config.get('logging', {}).get('level', 'INFO'),
        console_output=True
    )

    logger.info("="*70)
    logger.info("Historical Data Downloader")
    logger.info("="*70)

    # Initialize managers
    try:
        data_manager = DataManager(config, logger)
        db_manager = DatabaseManager(config)
        downloader = HistoricalDataDownloader(data_manager, db_manager, logger)

        # Create tables if they don't exist
        db_manager.create_tables()
        logger.info("Database initialized")

    except Exception as e:
        logger.error(f"Error initializing: {e}", exc_info=True)
        sys.exit(1)

    # Update instruments if requested
    if args.update_instruments:
        logger.info(f"Updating instruments from {args.exchange}")
        count = downloader.update_instruments_in_db(args.exchange)
        logger.info(f"Updated {count} instruments")

        if not any([args.symbol, args.symbols, args.search]):
            logger.info("Done")
            return

    # Validate date arguments for download
    if args.symbol or args.symbols or args.search:
        if not args.from_date or not args.to_date:
            logger.error("--from and --to dates are required for downloading data")
            sys.exit(1)

        if args.from_date > args.to_date:
            logger.error("--from date must be before --to date")
            sys.exit(1)

    # Download data
    instruments_to_download = []

    # Single symbol
    if args.symbol:
        session = db_manager.get_session()
        try:
            instrument = db_manager.get_instrument_by_symbol(session, args.symbol)
            if not instrument:
                logger.warning(f"Instrument {args.symbol} not found in database. Run with --update-instruments first.")
                # Try to search from API
                df = data_manager.search_instruments(args.symbol, args.exchange)
                if not df.empty:
                    instrument_data = df.iloc[0]
                    instruments_to_download.append({
                        'instrument_token': instrument_data['instrument_token'],
                        'tradingsymbol': instrument_data['tradingsymbol']
                    })
                else:
                    logger.error(f"Could not find {args.symbol}")
                    sys.exit(1)
            else:
                instruments_to_download.append({
                    'instrument_token': instrument.instrument_token,
                    'tradingsymbol': instrument.tradingsymbol
                })
        finally:
            session.close()

    # Multiple symbols
    elif args.symbols:
        symbols = [s.strip() for s in args.symbols.split(',')]
        session = db_manager.get_session()
        try:
            for symbol in symbols:
                instrument = db_manager.get_instrument_by_symbol(session, symbol)
                if instrument:
                    instruments_to_download.append({
                        'instrument_token': instrument.instrument_token,
                        'tradingsymbol': instrument.tradingsymbol
                    })
                else:
                    logger.warning(f"Instrument {symbol} not found, skipping")
        finally:
            session.close()

    # Search
    elif args.search:
        session = db_manager.get_session()
        try:
            results = db_manager.search_instruments_db(session, args.search, args.exchange)
            if not results:
                logger.warning(f"No instruments found matching '{args.search}'. Trying API search...")
                df = data_manager.search_instruments(args.search, args.exchange)
                if not df.empty:
                    for _, row in df.iterrows():
                        instruments_to_download.append({
                            'instrument_token': row['instrument_token'],
                            'tradingsymbol': row['tradingsymbol']
                        })
                else:
                    logger.error(f"No instruments found matching '{args.search}'")
                    sys.exit(1)
            else:
                for inst in results:
                    instruments_to_download.append({
                        'instrument_token': inst.instrument_token,
                        'tradingsymbol': inst.tradingsymbol
                    })
                logger.info(f"Found {len(instruments_to_download)} instruments matching '{args.search}'")
        finally:
            session.close()

    # Download data
    if instruments_to_download:
        logger.info(f"Downloading data for {len(instruments_to_download)} instrument(s)")
        logger.info(f"Date range: {args.from_date.date()} to {args.to_date.date()}")
        logger.info(f"Interval: {args.interval}")

        # Check if we need chunking (for minute-level data)
        days_diff = (args.to_date - args.from_date).days

        if 'minute' in args.interval and days_diff > 60:
            logger.info("Large date range detected, will download in chunks")

            for inst in instruments_to_download:
                count = downloader.download_date_range_in_chunks(
                    instrument_token=inst['instrument_token'],
                    tradingsymbol=inst['tradingsymbol'],
                    from_date=args.from_date,
                    to_date=args.to_date,
                    interval=args.interval,
                    chunk_days=60
                )
                logger.info(f"{inst['tradingsymbol']}: Downloaded {count} candles")
        else:
            # Download normally
            results = downloader.download_multiple_instruments(
                instruments=instruments_to_download,
                from_date=args.from_date,
                to_date=args.to_date,
                interval=args.interval,
                include_oi=args.include_oi
            )

            # Print summary
            total = sum(results.values())
            logger.info(f"\n{'='*70}")
            logger.info("Download Summary")
            logger.info(f"{'='*70}")
            for symbol, count in results.items():
                logger.info(f"{symbol}: {count} candles")
            logger.info(f"{'='*70}")
            logger.info(f"Total: {total} candles downloaded")
            logger.info(f"{'='*70}\n")

    logger.info("Done")


if __name__ == "__main__":
    main()
