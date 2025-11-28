#!/usr/bin/env python3
"""
Fyers Historical Data Downloader - Incremental Mode

Downloads only missing historical data from Fyers API v3.
Checks existing data in database and only fetches gaps.

Usage:
    python download_fyers_data_incremental.py --symbol NSE:NIFTY50-INDEX --from 2024-01-01 --to 2025-11-11 --resolution 5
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
from src.database.models import HistoricalData


def parse_date(date_string: str) -> datetime:
    """Parse date string to datetime"""
    try:
        return datetime.strptime(date_string, '%Y-%m-%d')
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid date format: {date_string}. Use YYYY-MM-DD")


def get_existing_data_ranges(session, symbol: str, interval: str, start_date: datetime, end_date: datetime):
    """
    Query database to find existing data ranges

    Returns:
        list of tuples: [(start, end), ...] representing existing data ranges
    """
    # Clean symbol for database query (remove exchange prefix)
    db_symbol = symbol.split(':')[-1] if ':' in symbol else symbol

    # Query existing data
    existing_data = session.query(HistoricalData.timestamp).filter(
        HistoricalData.tradingsymbol == db_symbol,
        HistoricalData.interval == interval,
        HistoricalData.timestamp >= start_date,
        HistoricalData.timestamp <= end_date
    ).order_by(HistoricalData.timestamp).all()

    if not existing_data:
        return []

    # Convert to list of dates
    existing_dates = [d[0].date() for d in existing_data]

    # Find continuous ranges
    ranges = []
    range_start = existing_dates[0]
    range_end = existing_dates[0]

    for i in range(1, len(existing_dates)):
        current_date = existing_dates[i]
        prev_date = existing_dates[i-1]

        # Check if dates are consecutive (accounting for weekends)
        days_diff = (current_date - prev_date).days

        if days_diff <= 3:  # Allow weekend gaps
            range_end = current_date
        else:
            ranges.append((range_start, range_end))
            range_start = current_date
            range_end = current_date

    # Add the last range
    ranges.append((range_start, range_end))

    return ranges


def find_missing_ranges(start_date: datetime, end_date: datetime, existing_ranges):
    """
    Find date ranges that are missing from existing data

    Returns:
        list of tuples: [(start, end), ...] representing missing ranges
    """
    if not existing_ranges:
        return [(start_date.date(), end_date.date())]

    missing = []
    current = start_date.date()
    end = end_date.date()

    for exist_start, exist_end in existing_ranges:
        # If there's a gap before this existing range
        if current < exist_start:
            missing.append((current, exist_start - timedelta(days=1)))

        # Move current pointer past this existing range
        current = exist_end + timedelta(days=1)

    # If there's a gap after all existing ranges
    if current <= end:
        missing.append((current, end))

    return missing


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="Download missing historical data from Fyers API v3",
        formatter_class=argparse.RawDescriptionHelpFormatter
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
    parser.add_argument('--force', action='store_true',
                       help='Force download all data (ignore existing)')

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
        name="fyers_downloader_incremental",
        log_file=config.get('logging', {}).get('file_path', 'logs/trading.log'),
        level=config.get('logging', {}).get('level', 'INFO'),
        console_output=True
    )

    logger.info("="*70)
    logger.info("Fyers Historical Data Downloader - Incremental Mode")
    logger.info("="*70)

    # Initialize managers
    try:
        fyers_dm = FyersDataManager(config, logger)
        db_manager = DatabaseManager(config)
        db_manager.create_tables()
        logger.info("Database initialized")

    except Exception as e:
        logger.error(f"Error initializing: {e}", exc_info=True)
        sys.exit(1)

    # Clean symbol for database
    db_symbol = args.symbol.split(':')[-1] if ':' in args.symbol else args.symbol

    logger.info(f"Symbol: {args.symbol} (DB: {db_symbol})")
    logger.info(f"Date range: {args.from_date.date()} to {args.to_date.date()}")
    logger.info(f"Resolution: {args.resolution}")

    # Check existing data unless force mode
    session = db_manager.get_session()

    if not args.force:
        logger.info("")
        logger.info("Checking for existing data...")

        existing_ranges = get_existing_data_ranges(
            session, args.symbol, args.resolution,
            args.from_date, args.to_date
        )

        if existing_ranges:
            logger.info(f"Found {len(existing_ranges)} existing data range(s):")
            for start, end in existing_ranges:
                days = (end - start).days + 1
                logger.info(f"  • {start} to {end} ({days} days)")
        else:
            logger.info("  No existing data found")

        # Find missing ranges
        missing_ranges = find_missing_ranges(args.from_date, args.to_date, existing_ranges)

        if not missing_ranges:
            logger.info("")
            logger.info("✓ All data already exists in database!")
            logger.info("  Use --force flag to re-download")
            session.close()
            return

        logger.info("")
        logger.info(f"Found {len(missing_ranges)} missing range(s):")
        total_missing_days = 0
        for start, end in missing_ranges:
            days = (end - start).days + 1
            total_missing_days += days
            logger.info(f"  • {start} to {end} ({days} days)")

        logger.info(f"Total missing: {total_missing_days} days")

        download_ranges = missing_ranges
    else:
        logger.info("Force mode: Downloading all data")
        download_ranges = [(args.from_date.date(), args.to_date.date())]

    # Download missing data
    logger.info("")
    logger.info("="*70)
    logger.info("Downloading missing data...")
    logger.info("="*70)

    intraday_resolutions = ['1', '2', '3', '5', '10', '15', '20', '30', '45', '60', '120', '180', '240']
    is_intraday = args.resolution in intraday_resolutions

    all_downloaded_data = []
    total_candles = 0

    for range_start, range_end in download_ranges:
        logger.info(f"")
        logger.info(f"Downloading range: {range_start} to {range_end}")

        range_start_dt = datetime.combine(range_start, datetime.min.time())
        range_end_dt = datetime.combine(range_end, datetime.max.time())

        days_diff = (range_end - range_start).days

        # Check if we need chunking
        needs_chunking = is_intraday and days_diff > 100

        try:
            if needs_chunking:
                logger.info(f"  Range ({days_diff} days) exceeds 100-day limit")
                logger.info(f"  Downloading in chunks...")

                chunk_size = 90
                all_chunks = []
                current_date = range_start_dt

                while current_date.date() < range_end:
                    chunk_end = min(
                        current_date + timedelta(days=chunk_size),
                        range_end_dt
                    )

                    logger.info(f"    Chunk: {current_date.date()} to {chunk_end.date()}")

                    chunk_df = fyers_dm.get_historical_data(
                        symbol=args.symbol,
                        resolution=args.resolution,
                        from_date=current_date,
                        to_date=chunk_end
                    )

                    if not chunk_df.empty:
                        all_chunks.append(chunk_df)
                        logger.info(f"    Retrieved {len(chunk_df)} candles")

                    current_date = chunk_end + timedelta(days=1)

                # Combine chunks
                if all_chunks:
                    range_df = pd.concat(all_chunks)
                    range_df = range_df[~range_df.index.duplicated(keep='first')]
                    range_df.sort_index(inplace=True)
                else:
                    range_df = pd.DataFrame()

            else:
                # Fetch in one call
                range_df = fyers_dm.get_historical_data(
                    symbol=args.symbol,
                    resolution=args.resolution,
                    from_date=range_start_dt,
                    to_date=range_end_dt
                )

            if not range_df.empty:
                all_downloaded_data.append(range_df)
                total_candles += len(range_df)
                logger.info(f"  ✓ Retrieved {len(range_df)} candles")
            else:
                logger.warning(f"  ⚠ No data received")

        except Exception as e:
            logger.error(f"  ✗ Error downloading range: {e}")
            continue

    if not all_downloaded_data:
        logger.warning("No new data downloaded")
        session.close()
        return

    # Combine all downloaded data
    df = pd.concat(all_downloaded_data)
    df = df[~df.index.duplicated(keep='first')]
    df.sort_index(inplace=True)

    logger.info("")
    logger.info("="*70)
    logger.info(f"Total new candles downloaded: {len(df)}")
    logger.info("="*70)

    # Save to database
    logger.info("")
    logger.info("Saving to database...")

    try:
        records_added = 0
        records_updated = 0

        for index, row in df.iterrows():
            # Check if record exists
            existing = session.query(HistoricalData).filter(
                HistoricalData.tradingsymbol == db_symbol,
                HistoricalData.timestamp == index,
                HistoricalData.interval == args.resolution
            ).first()

            if existing:
                # Update existing record
                existing.open = row['open']
                existing.high = row['high']
                existing.low = row['low']
                existing.close = row['close']
                existing.volume = row['volume']
                records_updated += 1
            else:
                # Create new record
                record = HistoricalData(
                    tradingsymbol=db_symbol,
                    interval=args.resolution,
                    timestamp=index,
                    open=row['open'],
                    high=row['high'],
                    low=row['low'],
                    close=row['close'],
                    volume=row['volume']
                )
                session.add(record)
                records_added += 1

        session.commit()

        logger.info(f"✓ Added: {records_added} records")
        logger.info(f"✓ Updated: {records_updated} records")
        logger.info("")
        logger.info("="*70)
        logger.info("✅ SUCCESS! Data download completed")
        logger.info("="*70)

    except Exception as e:
        session.rollback()
        logger.error(f"Error saving to database: {e}", exc_info=True)
        sys.exit(1)
    finally:
        session.close()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
