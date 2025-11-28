# Historical Data Download Guide

Complete guide to downloading and managing historical data from Zerodha Kite Connect.

## Overview

The system provides a comprehensive historical data downloader that:
- Downloads OHLCV candle data from Zerodha API
- Stores data in local SQLite database
- Handles rate limiting automatically
- Supports multiple timeframes (minute to day)
- Can download data for single or multiple instruments
- Chunks large date ranges automatically

## Quick Start

### Step 1: Login to Zerodha

Before downloading data, authenticate with Zerodha:

```bash
python login.py
```

### Step 2: Update Instruments List

Download the latest instruments from the exchange:

```bash
python download_historical_data.py --update-instruments --exchange NFO
```

This creates/updates the instruments table with all available instruments.

### Step 3: Download Historical Data

Download data for specific instruments:

```bash
# Download NIFTY data for 2023
python download_historical_data.py --symbol NIFTY --from 2023-01-01 --to 2023-12-31
```

## Usage Examples

### Single Symbol Download

```bash
# Download daily data for NIFTY
python download_historical_data.py \
  --symbol NIFTY \
  --from 2023-01-01 \
  --to 2023-12-31 \
  --interval day
```

### Multiple Symbols

```bash
# Download data for multiple symbols
python download_historical_data.py \
  --symbols NIFTY,BANKNIFTY,NIFTYIT \
  --from 2024-01-01 \
  --to 2024-11-11 \
  --interval day
```

### Search and Download

Search for instruments matching a pattern and download their data:

```bash
# Download all NIFTY December 2024 options
python download_historical_data.py \
  --search "NIFTY24DEC" \
  --from 2024-11-01 \
  --to 2024-12-31 \
  --interval day \
  --include-oi
```

### Minute-Level Data

For intraday data:

```bash
# Download 5-minute data (automatically chunks if needed)
python download_historical_data.py \
  --symbol NIFTY \
  --from 2024-11-01 \
  --to 2024-11-11 \
  --interval 5minute
```

### With Open Interest

For F&O instruments, include Open Interest:

```bash
python download_historical_data.py \
  --symbol NIFTY24DECFUT \
  --from 2024-11-01 \
  --to 2024-11-30 \
  --interval day \
  --include-oi
```

## Command-Line Options

```
--symbol SYMBOL          Single trading symbol to download
--symbols SYMBOLS        Comma-separated list of symbols
--search TERM           Search term to find instruments
--from DATE             Start date (YYYY-MM-DD)
--to DATE               End date (YYYY-MM-DD)
--interval INTERVAL     Candle interval (default: day)
                        Options: minute, 3minute, 5minute, 10minute,
                                15minute, 30minute, 60minute, day
--exchange EXCHANGE     Exchange (default: NFO)
--update-instruments    Update instruments list in database
--include-oi           Include Open Interest data
--force                Force download even if data exists
--config PATH          Path to config file
```

## Available Intervals

- `minute` - 1-minute candles
- `3minute` - 3-minute candles
- `5minute` - 5-minute candles
- `10minute` - 10-minute candles
- `15minute` - 15-minute candles
- `30minute` - 30-minute candles
- `60minute` - 60-minute candles
- `day` - Daily candles

## Database Schema

### Instruments Table

Stores instrument master data:

```sql
CREATE TABLE instruments (
    id INTEGER PRIMARY KEY,
    instrument_token INTEGER UNIQUE NOT NULL,
    tradingsymbol VARCHAR(100) NOT NULL,
    name VARCHAR(200),
    expiry DATETIME,
    strike FLOAT,
    lot_size INTEGER,
    instrument_type VARCHAR(20),
    exchange VARCHAR(20) NOT NULL,
    ...
);
```

### Historical Data Table

Stores OHLCV candle data:

```sql
CREATE TABLE historical_data (
    id INTEGER PRIMARY KEY,
    instrument_token INTEGER NOT NULL,
    tradingsymbol VARCHAR(100) NOT NULL,
    timestamp DATETIME NOT NULL,
    interval VARCHAR(20) NOT NULL,
    open FLOAT NOT NULL,
    high FLOAT NOT NULL,
    low FLOAT NOT NULL,
    close FLOAT NOT NULL,
    volume INTEGER NOT NULL,
    oi INTEGER,
    created_at DATETIME
);
```

## Programmatic Usage

You can also use the downloader in your Python code:

```python
from src.utils import ConfigLoader, setup_logger
from src.data_manager import DataManager, HistoricalDataDownloader
from src.database import DatabaseManager
from datetime import datetime

# Initialize
config = ConfigLoader.load_config('config/config.yaml')
logger = setup_logger('my_app')

data_manager = DataManager(config, logger)
db_manager = DatabaseManager(config)
downloader = HistoricalDataDownloader(data_manager, db_manager, logger)

# Create tables
db_manager.create_tables()

# Update instruments
count = downloader.update_instruments_in_db('NFO')
print(f"Updated {count} instruments")

# Download data for a symbol
candles = downloader.download_and_save(
    instrument_token=256265,  # NIFTY token
    tradingsymbol='NIFTY',
    from_date=datetime(2024, 1, 1),
    to_date=datetime(2024, 11, 11),
    interval='day'
)
print(f"Downloaded {candles} candles")

# Retrieve data from database as DataFrame
df = downloader.get_from_database(
    instrument_token=256265,
    interval='day',
    from_date=datetime(2024, 1, 1),
    to_date=datetime(2024, 11, 11)
)

print(df.head())
```

## Rate Limiting

The downloader automatically handles Zerodha's rate limits:
- Maximum 3 requests per second
- Built-in delay of 0.34 seconds between requests
- Safe for bulk downloads

## Data Chunking

For minute-level data over long periods:
- Zerodha limits to 60 days per request
- The downloader automatically chunks large date ranges
- Transparent to the user

Example:
```bash
# This will automatically chunk into 60-day segments
python download_historical_data.py \
  --symbol NIFTY \
  --from 2023-01-01 \
  --to 2024-11-11 \
  --interval minute
```

## Best Practices

### 1. Update Instruments Regularly

Run this weekly to get the latest instruments:
```bash
python download_historical_data.py --update-instruments --exchange NFO
```

### 2. Download Data Incrementally

Instead of re-downloading all data, download only new data:

```bash
# Download last 30 days
python download_historical_data.py \
  --symbol NIFTY \
  --from 2024-10-12 \
  --to 2024-11-11 \
  --interval day
```

The system automatically skips existing data.

### 3. Use Appropriate Intervals

- For backtesting strategies: Use `day` interval
- For intraday strategies: Use `5minute` or `15minute`
- For high-frequency: Use `minute` (but beware of data size)

### 4. Database Maintenance

Check database size:
```bash
ls -lh data/trading.db
```

For large databases, consider:
- Archiving old data
- Deleting unused instruments
- Migrating to PostgreSQL

## Common Workflows

### Workflow 1: Initial Setup

```bash
# 1. Login
python login.py

# 2. Update instruments
python download_historical_data.py --update-instruments --exchange NFO

# 3. Download historical data for your instruments
python download_historical_data.py \
  --symbols NIFTY,BANKNIFTY \
  --from 2023-01-01 \
  --to 2024-11-11 \
  --interval day
```

### Workflow 2: Daily Update

```bash
# 1. Login (run daily before 9:15 AM)
python login.py

# 2. Download yesterday's data
python download_historical_data.py \
  --symbols NIFTY,BANKNIFTY \
  --from 2024-11-10 \
  --to 2024-11-11 \
  --interval day
```

### Workflow 3: Options Data

```bash
# 1. Search for options
python download_historical_data.py \
  --search "NIFTY24DEC20000" \
  --from 2024-11-01 \
  --to 2024-11-11 \
  --interval day \
  --include-oi
```

## Troubleshooting

### Error: "Instrument not found"

**Solution**: Update instruments first:
```bash
python download_historical_data.py --update-instruments --exchange NFO
```

### Error: "Access token invalid"

**Solution**: Re-login:
```bash
python login.py
```

### Error: "Rate limit exceeded"

**Solution**: The downloader handles this automatically. If you see this error, wait a minute and try again.

### No Data Returned

**Possible causes**:
1. Market was closed on those dates
2. Instrument didn't exist during that period
3. Wrong exchange selected

**Solution**: Check the dates and ensure the market was open.

### Database Locked Error

**Solution**: Close any other processes accessing the database and try again.

## Performance Tips

### 1. Bulk Downloads

Download multiple instruments at once:
```bash
python download_historical_data.py \
  --symbols NIFTY,BANKNIFTY,NIFTYIT,CNXMIDCAP,CNXSMALLCAP \
  --from 2024-01-01 \
  --to 2024-11-11 \
  --interval day
```

### 2. Use Search for Options

Instead of listing all options, use search:
```bash
python download_historical_data.py \
  --search "NIFTY24DEC" \
  --from 2024-11-01 \
  --to 2024-11-30 \
  --interval day
```

### 3. Database Optimization

For very large databases, add indexes:
```python
from src.database import DatabaseManager
from src.utils import ConfigLoader

config = ConfigLoader.load_config('config/config.yaml')
db = DatabaseManager(config)

session = db.get_session()
session.execute("CREATE INDEX IF NOT EXISTS idx_hist_token_time ON historical_data(instrument_token, timestamp)")
session.commit()
```

## API Reference

### HistoricalDataDownloader Class

```python
from src.data_manager import HistoricalDataDownloader

downloader = HistoricalDataDownloader(data_manager, db_manager, logger)

# Download and save
candles = downloader.download_and_save(
    instrument_token: int,
    tradingsymbol: str,
    from_date: datetime,
    to_date: datetime,
    interval: str = "day",
    include_oi: bool = False,
    skip_if_exists: bool = True
)

# Download multiple instruments
results = downloader.download_multiple_instruments(
    instruments: List[Dict],
    from_date: datetime,
    to_date: datetime,
    interval: str = "day",
    include_oi: bool = False
)

# Get from database
df = downloader.get_from_database(
    instrument_token: int,
    interval: str,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None
)

# Update instruments
count = downloader.update_instruments_in_db(exchange: str = "NFO")
```

## Support

For issues or questions:
1. Check this guide
2. Check logs in `logs/trading.log`
3. Review Zerodha API docs: https://kite.trade/docs/connect/v3/historical/
4. Enable DEBUG logging in `config/config.yaml`

## Files Structure

```
trading_project/
├── download_historical_data.py    # Main download script
├── data/
│   └── trading.db                 # SQLite database with historical data
├── logs/
│   └── trading.log               # Download logs
└── src/
    ├── data_manager/
    │   ├── data_manager.py       # Zerodha API wrapper
    │   └── historical_downloader.py  # Download logic
    └── database/
        ├── models.py             # Database models
        └── db_manager.py         # Database operations
```

## Next Steps

After downloading historical data:
1. Use it for backtesting strategies
2. Analyze market patterns
3. Train machine learning models
4. Build custom indicators

See the main README.md for more information on using the data with trading strategies.
