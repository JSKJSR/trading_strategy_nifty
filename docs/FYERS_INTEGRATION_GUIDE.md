
# Fyers API v3 Integration Guide

Complete guide for using Fyers API v3 to download NIFTY 50 and other market data.

## Overview

This integration provides:
- **Fyers API v3 authentication** with access token management
- **Historical data download** for NIFTY 50, Bank Nifty, and other instruments
- **Database storage** compatible with existing trading system
- **Real-time data access** (quotes, market depth)
- **Order placement** capabilities

## Prerequisites

1. **Fyers Trading Account**
2. **Fyers API Dashboard Access**: https://myapi.fyers.in/dashboard/
3. **Create an APP** on the dashboard to get:
   - Client ID (APP_ID)
   - Secret Key
   - Set redirect URI (e.g., `http://localhost:8080`)

## Quick Start

### Step 1: Install Dependencies

```bash
pip install fyers-apiv3
```

Or install all requirements:
```bash
pip install -r requirements.txt
```

### Step 2: Configure Fyers Credentials

Edit `config/config.yaml`:

```yaml
fyers:
  client_id: "YOUR_APP_ID"  # From Fyers API Dashboard
  secret_key: "YOUR_SECRET_KEY"
  redirect_uri: "http://localhost:8080"  # Must match dashboard
  access_token: null  # Will be auto-filled after login
```

### Step 3: Login to Fyers

```bash
python login_fyers.py
```

Follow the prompts:
1. Browser will open with Fyers login page
2. Login with your credentials
3. Authorize the app
4. Copy the `auth_code` from redirect URL
5. Paste it when prompted

The access token will be saved automatically.

### Step 4: Download NIFTY 50 Data

```bash
python download_fyers_data.py \
  --symbol NSE:NIFTY50-INDEX \
  --from 2024-01-01 \
  --to 2024-11-11 \
  --resolution D
```

## Symbol Formats

Fyers uses specific symbol formats:

### Indices
```
NSE:NIFTY50-INDEX      # NIFTY 50
NSE:NIFTYBANK-INDEX    # Bank Nifty
NSE:NIFTYIT-INDEX      # Nifty IT
NSE:FINNIFTY-INDEX     # Fin Nifty
```

### Equities
```
NSE:SBIN-EQ            # State Bank of India
NSE:RELIANCE-EQ        # Reliance Industries
NSE:TCS-EQ             # TCS
```

### Futures
```
NSE:NIFTY24DECFUT      # Nifty Dec 2024 Future
NSE:BANKNIFTY24DECFUT  # Bank Nifty Dec 2024 Future
```

### Options
```
NSE:NIFTY2411620000CE  # Nifty 20000 CE expiring Nov 2024
NSE:NIFTY2411620000PE  # Nifty 20000 PE expiring Nov 2024
```

## Resolution Types

Fyers supports various data resolutions:

| Resolution | Description |
|------------|-------------|
| `1` | 1 minute |
| `2` | 2 minutes |
| `3` | 3 minutes |
| `5` | 5 minutes |
| `10` | 10 minutes |
| `15` | 15 minutes |
| `20` | 20 minutes |
| `30` | 30 minutes |
| `60` | 1 hour (60 minutes) |
| `120` | 2 hours |
| `240` | 4 hours |
| `D` | Daily |
| `1W` | Weekly |
| `1M` | Monthly |

## Usage Examples

### Download NIFTY 50 Daily Data

```bash
python download_fyers_data.py \
  --symbol NSE:NIFTY50-INDEX \
  --from 2024-01-01 \
  --to 2024-11-11 \
  --resolution D
```

### Download Bank Nifty

```bash
python download_fyers_data.py \
  --symbol NSE:NIFTYBANK-INDEX \
  --from 2024-01-01 \
  --to 2024-11-11 \
  --resolution D
```

### Download Intraday Data (15-minute)

```bash
python download_fyers_data.py \
  --symbol NSE:NIFTY50-INDEX \
  --from 2024-11-01 \
  --to 2024-11-11 \
  --resolution 15
```

### Download Equity Data

```bash
python download_fyers_data.py \
  --symbol NSE:SBIN-EQ \
  --from 2024-01-01 \
  --to 2024-11-11 \
  --resolution D
```

## Programmatic Usage

### Basic Data Fetching

```python
from src.utils import ConfigLoader
from src.data_manager import FyersDataManager
from datetime import datetime

# Initialize
config = ConfigLoader.load_config('config/config.yaml')
fyers = FyersDataManager(config)

# Download NIFTY 50 data
df = fyers.get_historical_data(
    symbol='NSE:NIFTY50-INDEX',
    resolution='D',
    from_date=datetime(2024, 1, 1),
    to_date=datetime(2024, 11, 11)
)

print(df.head())
print(f"Retrieved {len(df)} candles")
```

### Get Real-time Quotes

```python
# Get quotes for multiple symbols
quotes = fyers.get_quotes([
    'NSE:NIFTY50-INDEX',
    'NSE:NIFTYBANK-INDEX'
])

print(quotes)
```

### Get Market Depth

```python
depth = fyers.get_market_depth('NSE:SBIN-EQ')
print(depth)
```

### Get User Profile

```python
profile = fyers.get_profile()
print(f"Name: {profile['name']}")
print(f"Email: {profile['email']}")
```

### Get Funds

```python
funds = fyers.get_funds()
print(funds)
```

### Get Holdings

```python
holdings = fyers.get_holdings()
print(holdings)
```

## Authentication Details

### How It Works

1. **Generate Auth URL**
   ```python
   from src.utils import FyersAuthHelper

   auth_helper = FyersAuthHelper(
       client_id="YOUR_APP_ID",
       secret_key="YOUR_SECRET_KEY",
       redirect_uri="http://localhost:8080"
   )

   url = auth_helper.generate_auth_url()
   # Open this URL in browser
   ```

2. **User Logs In**
   - User opens URL
   - Logs in with Fyers credentials
   - Authorizes the app
   - Gets redirected: `http://localhost:8080?auth_code=XXXXX`

3. **Exchange for Access Token**
   ```python
   auth_code = "paste_auth_code_here"
   session_data = auth_helper.get_access_token(auth_code)
   access_token = session_data['access_token']
   ```

4. **Save Token**
   ```python
   auth_helper.save_access_token(access_token)
   ```

### Token Validity

- **Fyers access tokens are valid for the entire day**
- No need to re-authenticate multiple times per day
- Token expires at market close
- Next day, run login script again

## Database Integration

Downloaded data is stored in the same SQLite database (`data/trading.db`):

```python
from src.database import DatabaseManager

# Initialize database
config = ConfigLoader.load_config('config/config.yaml')
db_manager = DatabaseManager(config)

# Data is automatically saved to historical_data table
# You can query it later for backtesting
```

## Complete Workflow

### Daily Routine

```bash
# 1. Login (once per day)
python login_fyers.py

# 2. Download NIFTY 50 data
python download_fyers_data.py \
  --symbol NSE:NIFTY50-INDEX \
  --from 2024-01-01 \
  --to 2024-11-11

# 3. Use data for backtesting or analysis
python examples/download_and_backtest.py
```

### Initial Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Create APP on Fyers Dashboard
# Visit: https://myapi.fyers.in/dashboard/

# 3. Update config/config.yaml with credentials

# 4. Login
python login_fyers.py

# 5. Download historical data
python download_fyers_data.py --symbol NSE:NIFTY50-INDEX --from 2024-01-01 --to 2024-11-11
```

## Common Issues & Solutions

### Issue: "Fyers not initialized"

**Solution**: Run login script first:
```bash
python login_fyers.py
```

### Issue: "Invalid redirect_uri"

**Solution**: Make sure the `redirect_uri` in config.yaml matches exactly what you set in the Fyers API Dashboard.

### Issue: "Auth code expired"

**Solution**: Auth codes are valid for only a few minutes. If expired, start the login process again.

### Issue: "No data received"

**Possible causes**:
1. Market was closed on those dates
2. Symbol format is incorrect
3. Date range too far back

**Solution**: Check symbol format and ensure market was open.

### Issue: "Human or not checkbox"

**Note**: As of November 2024, Fyers has a "human or not" checkbox that prevents fully automated login. You'll need to manually complete the login in the browser.

## API Limits

Fyers API v3 rate limits:
- Depends on your subscription plan
- Check your dashboard for specific limits
- Historical data: Usually generous limits

## Best Practices

1. **Login Once Per Day**: Access tokens are valid all day
2. **Use Appropriate Resolution**: Daily for backtesting, minute for intraday
3. **Batch Downloads**: Download multiple symbols in sequence
4. **Error Handling**: Always handle API errors gracefully
5. **Database**: Use the database for fast local access

## Comparison: Fyers vs Zerodha

| Feature | Fyers | Zerodha |
|---------|-------|---------|
| Access Token Validity | Full day | Until 6 AM next day |
| Auth Process | Auth code → Token | Request token → Token |
| Symbol Format | `NSE:SYMBOL-TYPE` | `SYMBOL` |
| Historical Data | `history()` | `historical_data()` |
| Rate Limits | Plan-based | 3 req/sec |

## Advanced Features

### Order Placement

```python
from src.data_manager import FyersDataManager

fyers = FyersDataManager(config)

# Place market order
order_data = {
    "symbol": "NSE:SBIN-EQ",
    "qty": 1,
    "type": 2,  # Market order
    "side": 1,  # Buy
    "productType": "INTRADAY",
    "limitPrice": 0,
    "validity": "DAY"
}

response = fyers.place_order(order_data)
print(response)
```

### Get Positions

```python
positions = fyers.get_positions()
print(positions)
```

## File Structure

```
trading_project/
├── login_fyers.py                 # Fyers login script
├── download_fyers_data.py         # Download historical data
├── config/
│   └── config.yaml               # Fyers configuration
└── src/
    ├── data_manager/
    │   └── fyers_data_manager.py # Fyers API wrapper
    └── utils/
        └── fyers_auth_helper.py  # Authentication helper
```

## Support Resources

- **Fyers API Dashboard**: https://myapi.fyers.in/dashboard/
- **Fyers API Docs**: https://myapi.fyers.in/docsv3
- **PyPI Package**: https://pypi.org/project/fyers-apiv3/
- **Support**: Check Fyers community forums

## Next Steps

1. **Login**: `python login_fyers.py`
2. **Download NIFTY 50**: `python download_fyers_data.py --symbol NSE:NIFTY50-INDEX --from 2024-01-01 --to 2024-11-11`
3. **Analyze Data**: Use the downloaded data for backtesting
4. **Build Strategies**: Create strategies using Fyers data
5. **Paper Trade**: Test strategies in paper mode

## Example: Complete NIFTY 50 Analysis

```python
from src.utils import ConfigLoader, setup_logger
from src.data_manager import FyersDataManager
from datetime import datetime
import pandas as pd

# Setup
config = ConfigLoader.load_config('config/config.yaml')
logger = setup_logger('nifty_analysis')
fyers = FyersDataManager(config, logger)

# Download NIFTY 50 data
df = fyers.get_historical_data(
    symbol='NSE:NIFTY50-INDEX',
    resolution='D',
    from_date=datetime(2024, 1, 1),
    to_date=datetime(2024, 11, 11)
)

# Analysis
print(f"Total trading days: {len(df)}")
print(f"Highest: {df['high'].max():.2f}")
print(f"Lowest: {df['low'].min():.2f}")
print(f"Average close: {df['close'].mean():.2f}")

# Calculate returns
df['returns'] = df['close'].pct_change()
print(f"\nAverage daily return: {df['returns'].mean()*100:.2f}%")
print(f"Volatility (std dev): {df['returns'].std()*100:.2f}%")

# Plot (if matplotlib available)
try:
    import matplotlib.pyplot as plt
    df['close'].plot(title='NIFTY 50 - 2024', figsize=(12, 6))
    plt.ylabel('Price')
    plt.show()
except ImportError:
    print("\nInstall matplotlib to plot: pip install matplotlib")
```

Happy Trading with Fyers! 📈
