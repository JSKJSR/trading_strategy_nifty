# Quick Start Guide

Get started with your trading system in 5 minutes!

## Prerequisites

- Python 3.8+ installed
- Zerodha trading account
- API credentials from Kite Connect

## Step-by-Step Setup

### 1. Install Dependencies

```bash
cd /Users/shobha/Documents/Python_Learn/trading_project

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# OR
venv\Scripts\activate     # On Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Credentials

Your API credentials are already configured in `config/config.yaml`:

```yaml
zerodha:
  api_key: "qoi4x1c4trvuvgx2"
  api_secret: "0dv0vr007ma1th5txnu7zhviu7p0daww"
```

### 3. Login to Zerodha

```bash
python login.py
```

Follow the prompts to authenticate and save your access token.

### 4. Initialize Database

```bash
python -c "from src.database import DatabaseManager; from src.utils import ConfigLoader; config = ConfigLoader.load_config('config/config.yaml'); db = DatabaseManager(config); db.create_tables(); print('Database created')"
```

### 5. Download Historical Data

#### Update Instruments List

```bash
python download_historical_data.py --update-instruments --exchange NFO
```

#### Download NIFTY Data

```bash
python download_historical_data.py \
  --symbol NIFTY \
  --from 2024-01-01 \
  --to 2024-10-31 \
  --interval day
```

### 6. Run Example Backtest

```bash
python examples/download_and_backtest.py
```

## Common Commands

### Daily Login (Run Every Morning)

```bash
python login.py
```

### Download Yesterday's Data

```bash
python download_historical_data.py \
  --symbols NIFTY,BANKNIFTY \
  --from 2024-11-10 \
  --to 2024-11-11 \
  --interval day
```

### Download Options Data

```bash
python download_historical_data.py \
  --search "NIFTY24DEC" \
  --from 2024-11-01 \
  --to 2024-11-30 \
  --interval day \
  --include-oi
```

## File Structure

```
trading_project/
├── login.py                       # Daily authentication
├── download_historical_data.py    # Download historical data
├── config/
│   └── config.yaml               # Your configuration
├── data/
│   └── trading.db                # SQLite database
├── logs/
│   └── trading.log               # System logs
├── src/                          # Source code
└── examples/                     # Example scripts
```

## Next Steps

1. **Read the Documentation**
   - `README.md` - Full system documentation
   - `AUTHENTICATION.md` - Authentication guide
   - `HISTORICAL_DATA_GUIDE.md` - Data download guide

2. **Create Your First Strategy**
   - See `src/strategies/sample_strategy.py` for an example
   - Copy and modify for your own strategy

3. **Run Backtests**
   - Use downloaded historical data
   - Test your strategies before going live

4. **Paper Trading**
   - Test in paper mode before using real money
   - Set `trading.mode: paper` in config

## Troubleshooting

### "Access token invalid"
Run `python login.py` again (tokens expire daily at 6:00 AM IST)

### "Instrument not found"
Run `python download_historical_data.py --update-instruments`

### Database errors
Delete `data/trading.db` and re-run step 4

## Support

- Documentation: Check the .md files in this directory
- Logs: Check `logs/trading.log` for detailed error messages
- Zerodha API Docs: https://kite.trade/docs/connect/v3/

## Important Notes

- **Access tokens expire daily at 6:00 AM IST** - Run `login.py` every day
- **Start with paper trading** - Set `trading.mode: paper` in config
- **Never commit API credentials** - They're in `.gitignore` already
- **Test thoroughly** - Backtest strategies before going live

## Example Workflow

```bash
# Morning routine (before 9:15 AM)
python login.py

# Download yesterday's data
python download_historical_data.py \
  --symbols NIFTY,BANKNIFTY \
  --from 2024-11-10 \
  --to 2024-11-11

# Run your strategies (paper mode)
python your_strategy.py

# Check logs
tail -f logs/trading.log
```

Happy Trading! 📈
