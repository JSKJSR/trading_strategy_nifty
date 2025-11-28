# Trading Project - Directory Structure

## Overview
This document describes the organized structure of the trading project.

## Directory Layout

```
trading_project/
├── README.md                    # Main project documentation
├── requirements.txt             # Python dependencies
├── .gitignore                   # Git ignore rules
│
├── scripts/                     # Executable scripts
│   ├── login.py                # Zerodha authentication
│   ├── login_fyers.py          # Fyers authentication
│   ├── download_historical_data.py   # Zerodha data downloader
│   └── download_fyers_data.py  # Fyers data downloader
│
├── docs/                        # Documentation
│   ├── QUICKSTART.md           # Quick start guide
│   ├── AUTHENTICATION.md        # Authentication guide
│   ├── HISTORICAL_DATA_GUIDE.md # Data download guide
│   └── FYERS_INTEGRATION_GUIDE.md # Fyers integration guide
│
├── config/                      # Configuration files
│   └── config.yaml             # Main configuration
│
├── data/                        # Data storage
│   ├── trading.db              # SQLite database
│   └── instruments.csv         # Instruments cache
│
├── logs/                        # Log files
│   ├── trading.log            # Main application logs
│   ├── fyersApi.log           # Fyers API logs
│   └── fyersRequests.log      # Fyers request logs
│
├── src/                         # Source code
│   ├── __init__.py
│   ├── backtester/             # Backtesting engine
│   │   ├── __init__.py
│   │   └── backtester.py
│   ├── data_manager/           # Data management
│   │   ├── __init__.py
│   │   ├── data_manager.py    # Zerodha data manager
│   │   ├── fyers_data_manager.py  # Fyers data manager
│   │   └── historical_downloader.py
│   ├── database/               # Database models
│   │   ├── __init__.py
│   │   ├── db_manager.py
│   │   └── models.py
│   ├── live_trader/            # Live trading
│   │   ├── __init__.py
│   │   └── live_trader.py
│   ├── risk_manager/           # Risk management
│   │   ├── __init__.py
│   │   └── risk_manager.py
│   ├── strategies/             # Trading strategies
│   │   ├── __init__.py
│   │   ├── base_strategy.py
│   │   └── sample_strategy.py
│   └── utils/                  # Utility functions
│       ├── __init__.py
│       ├── auth_helper.py     # Zerodha auth
│       ├── fyers_auth_helper.py  # Fyers auth
│       ├── config_loader.py
│       └── logger.py
│
├── tests/                       # Test files
│   └── __init__.py
│
└── examples/                    # Example scripts
    ├── __init__.py
    └── download_and_backtest.py
```

## Usage After Reorganization

### Running Scripts

All scripts are now in the `scripts/` directory. Run them from the project root:

```bash
# Zerodha authentication
python scripts/login.py

# Fyers authentication
python scripts/login_fyers.py

# Download Zerodha historical data
python scripts/download_historical_data.py --symbol "NIFTY 50" --exchange NSE --from 2024-01-01 --to 2024-11-11

# Download Fyers historical data
python scripts/download_fyers_data.py --symbol NSE:NIFTY50-INDEX --from 2024-01-01 --to 2024-11-11 --resolution D
```

### Accessing Documentation

All documentation is now in the `docs/` directory:

- `docs/QUICKSTART.md` - Get started quickly
- `docs/AUTHENTICATION.md` - Authentication setup
- `docs/HISTORICAL_DATA_GUIDE.md` - Zerodha data download guide
- `docs/FYERS_INTEGRATION_GUIDE.md` - Fyers integration guide

### Logs

All log files are stored in the `logs/` directory:
- Application logs: `logs/trading.log`
- Fyers API logs: `logs/fyersApi.log`
- Fyers requests: `logs/fyersRequests.log`

## Benefits of New Structure

1. **Clean Root Directory** - Only essential files at the top level
2. **Organized Scripts** - All executable scripts in one place
3. **Centralized Documentation** - Easy to find guides and references
4. **Proper Log Management** - All logs contained in logs/ folder
5. **Clear Separation of Concerns** - Each directory has a specific purpose
6. **Easier Navigation** - Intuitive folder structure
7. **Better for Version Control** - Cleaner git status
8. **Professional Layout** - Follows Python project best practices

## Import Structure

The project uses absolute imports from the project root. All scripts add the project root to the Python path:

```python
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
```

This allows clean imports like:
```python
from src.utils import ConfigLoader, setup_logger
from src.data_manager import FyersDataManager
from src.database import DatabaseManager
```

## Migration Notes

- All scripts have been updated with corrected import paths
- Scripts are fully tested and working with the new structure
- No changes to the core `src/` code structure
- All functionality remains the same, only organization improved
