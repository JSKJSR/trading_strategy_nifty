# Fyers Token Refresh & Incremental Data Download Guide

## Overview

This guide explains how to:
1. Refresh your Fyers access token when it expires
2. Download only missing historical data (incremental mode)

---

## Step 1: Refresh Fyers Access Token

When you see authentication errors, your Fyers token has expired. Follow these steps:

### Run the Token Refresh Script

```bash
cd /Users/shobha/Documents/Python_Learn/trading_project
python scripts/refresh_fyers_token.py
```

### What Happens:

1. **Browser Opens**: The script automatically opens your browser to Fyers login page
2. **You Login**: Login with your Fyers credentials
3. **Authorize**: Click "Allow" to authorize the application
4. **Get Code**: You'll be redirected to a URL like:
   ```
   https://trade.fyers.in/api-login/redirect-uri/index.html?auth_code=XXXXX&state=...
   ```
5. **Copy Code**: Copy the `auth_code` value (the XXXXX part)
6. **Paste Code**: Paste it into the terminal when prompted
7. **Done!**: The script will:
   - Generate a new access token
   - Update `config/config.yaml` automatically
   - Verify the token works

### Example Output:

```
================================================================================
FYERS ACCESS TOKEN REFRESH
================================================================================

Client ID: IH3ULT2V0I-100
Redirect URI: https://trade.fyers.in/api-login/redirect-uri/index.html

STEP 1: Authorize Application
--------------------------------------------------------------------------------
Opening browser to Fyers login page...
✓ Browser opened

Enter the authorization code from redirect URL: 200xxxxxxxxxx

STEP 2: Generating Access Token
--------------------------------------------------------------------------------
✓ Access token generated successfully!

STEP 3: Updating Configuration
--------------------------------------------------------------------------------
✓ Config updated: /path/to/config/config.yaml

STEP 4: Verifying Token
--------------------------------------------------------------------------------
✓ Token verified successfully!
  User: Your Name
  Email: your.email@example.com
  Fyers ID: XB12345

================================================================================
✅ SUCCESS! Token refresh completed
================================================================================
```

---

## Step 2: Download Historical Data (Incremental Mode)

The incremental script is smart - it only downloads data you don't already have!

### Basic Usage

```bash
python scripts/download_fyers_data_incremental.py \
  --symbol NSE:NIFTY50-INDEX \
  --from 2025-01-01 \
  --to 2025-11-11 \
  --resolution 5
```

### What It Does:

1. **Checks Existing Data**: Queries your database for existing data
2. **Finds Gaps**: Identifies missing date ranges
3. **Downloads Only Gaps**: Fetches only the missing data
4. **Saves to Database**: Stores new data without duplicates

### Example Output:

```
================================================================================
Fyers Historical Data Downloader - Incremental Mode
================================================================================
Database initialized
Symbol: NSE:NIFTY50-INDEX (DB: NIFTY50-INDEX)
Date range: 2025-01-01 to 2025-11-11
Resolution: 5

Checking for existing data...
Found 1 existing data range(s):
  • 2024-11-04 to 2025-10-10 (341 days)

Found 1 missing range(s):
  • 2025-10-11 to 2025-11-11 (32 days)
Total missing: 32 days

================================================================================
Downloading missing data...
================================================================================

Downloading range: 2025-10-11 to 2025-11-11
  ✓ Retrieved 1200 candles

================================================================================
Total new candles downloaded: 1200
================================================================================

Saving to database...
✓ Added: 1200 records
✓ Updated: 0 records

================================================================================
✅ SUCCESS! Data download completed
================================================================================
```

### Parameters:

- `--symbol`: Fyers symbol (NSE:NIFTY50-INDEX, NSE:BANKNIFTY-INDEX, etc.)
- `--from`: Start date (YYYY-MM-DD)
- `--to`: End date (YYYY-MM-DD)
- `--resolution`: Time interval
  - Minutes: 1, 2, 3, 5, 10, 15, 20, 30
  - Hours: 60, 120, 240 (in minutes)
  - Day: D
  - Week: 1W
  - Month: 1M
- `--force`: (Optional) Re-download all data, ignoring existing data

### Force Mode:

If you want to re-download everything (not incremental):

```bash
python scripts/download_fyers_data_incremental.py \
  --symbol NSE:NIFTY50-INDEX \
  --from 2025-01-01 \
  --to 2025-11-11 \
  --resolution 5 \
  --force
```

---

## Common Symbols

### Indices
- `NSE:NIFTY50-INDEX` - NIFTY 50
- `NSE:BANKNIFTY-INDEX` - BANK NIFTY
- `NSE:FINNIFTY-INDEX` - FIN NIFTY

### Equities (Examples)
- `NSE:SBIN-EQ` - State Bank of India
- `NSE:RELIANCE-EQ` - Reliance Industries
- `NSE:TCS-EQ` - TCS
- `NSE:INFY-EQ` - Infosys

---

## Typical Workflow

### First Time Setup:
1. Refresh token (if expired)
2. Download initial data

### Daily Updates:
Just run the incremental script - it will only fetch new data!

```bash
# Get today's data
python scripts/download_fyers_data_incremental.py \
  --symbol NSE:NIFTY50-INDEX \
  --from 2025-11-01 \
  --to 2025-11-15 \
  --resolution 5
```

---

## Troubleshooting

### "Could not authenticate the user"
- Your token has expired
- Run `python scripts/refresh_fyers_token.py` first

### "No data received"
- Check if market was open on those dates
- Verify symbol format is correct
- Check date range is not in the future

### "All data already exists"
- This is good! It means you're up to date
- Use `--force` if you want to re-download anyway

### Browser doesn't open automatically
- Copy the authorization URL from terminal
- Paste it in your browser manually
- Complete the login process

---

## Data Storage

All data is stored in: `/Users/shobha/Documents/Python_Learn/trading_project/data/trading.db`

You can check your data using the web app at: `http://localhost:5001`
- Go to "Load Data" tab
- Click "View Data Stats"

---

## Quick Reference Commands

```bash
# 1. Refresh token (when expired)
python scripts/refresh_fyers_token.py

# 2. Download missing NIFTY data (5-min)
python scripts/download_fyers_data_incremental.py \
  --symbol NSE:NIFTY50-INDEX \
  --from 2025-01-01 \
  --to 2025-11-15 \
  --resolution 5

# 3. Download Bank Nifty
python scripts/download_fyers_data_incremental.py \
  --symbol NSE:BANKNIFTY-INDEX \
  --from 2025-01-01 \
  --to 2025-11-15 \
  --resolution 5

# 4. Check what's in database (via web app)
# Open browser: http://localhost:5001
# Click: Load Data → View Data Stats
```

---

## Notes

- **Token Validity**: Fyers tokens expire periodically (check with Fyers documentation)
- **API Limits**: Fyers has rate limits - the script handles this by chunking large requests
- **Market Hours**: Data is only available for market hours (9:15 AM - 3:30 PM IST on trading days)
- **Data Gaps**: Weekends and holidays will have no data (this is normal)

---

**Happy Trading! 📈**
