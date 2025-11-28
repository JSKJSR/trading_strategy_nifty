# Options Trading System

A modular Python-based options trading system with Fyers and Zerodha API integration, designed for backtesting and live trading of options strategies with a modern web interface.

## Features

- **Multi-Broker Support**: Integrated with both Fyers and Zerodha APIs
- **Modular Architecture**: Each component is independent with clear interfaces
- **Web Dashboard**: Modern web interface for backtesting, data management, and results visualization
- **Backtesting Engine**: Test strategies on historical data with detailed performance metrics
- **Risk Management**: Built-in position sizing, stop-loss, and capital management
- **Database Support**: SQLite (default) with easy migration to PostgreSQL
- **Live Trading**: Execute strategies in real-time (paper and live modes)
- **Comprehensive Logging**: Track all system activities
- **Data Management**: Automated historical data download and caching

## Project Structure

```
trading_project/
├── config/                  # Configuration files
│   ├── config.yaml         # Main configuration (git-ignored)
│   └── config.example.yaml # Configuration template
│
├── trading/                # Core trading logic
│   ├── backtester/        # Backtesting engines
│   ├── database/          # Database models and manager
│   ├── data_manager/      # Data fetching and management
│   ├── strategies/        # Trading strategies
│   ├── risk_manager/      # Risk management
│   ├── live_trader/       # Live trading execution
│   └── utils/             # Utility functions
│
├── web/                   # Web application
│   ├── api/              # REST API endpoints
│   ├── services/         # Business logic services
│   ├── static/           # Frontend files (HTML, JS, CSS)
│   └── app.py            # Flask application
│
├── scripts/               # Utility scripts
│   ├── login_fyers.py    # Fyers authentication
│   ├── download_fyers_data.py # Historical data downloader
│   └── backtest_custom_5min_strategy.py # Run backtests
│
├── docs/                  # Documentation
├── data/                  # Data storage (git-ignored)
├── logs/                  # Log files (git-ignored)
├── reports/               # Backtest reports (git-ignored)
├── tests/                 # Unit and integration tests
│
├── .env.example          # Environment variables template
├── requirements.txt      # Python dependencies
├── run_web.py           # Web application entry point
└── README.md            # This file
```

## Prerequisites

- Python 3.8 or higher
- Fyers and/or Zerodha trading account (for live trading)
- Basic understanding of options trading

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/JSKJSR/trading_strategy_nifty.git
cd trading_strategy_nifty
```

### 2. Create Virtual Environment

**On macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**On Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure the System

1. Copy the example configuration:
   ```bash
   cp config/config.example.yaml config/config.yaml
   cp .env.example .env
   ```

2. Edit `config/config.yaml` and add your API credentials:
   - Fyers: `client_id`, `secret_key`
   - Zerodha: `api_key`, `api_secret`
   - Database settings
   - Risk management parameters

3. Update `.env` with your credentials (alternative to config.yaml)

### 5. Create Required Directories

```bash
mkdir -p data logs reports data/historical
```

## Configuration

The main configuration file is `config/config.yaml`. Key sections:

### API Credentials

**Never commit real credentials to git!** Always use the example file as a template.

```yaml
fyers:
  client_id: YOUR_FYERS_CLIENT_ID_HERE
  secret_key: YOUR_FYERS_SECRET_KEY_HERE
  access_token: YOUR_FYERS_ACCESS_TOKEN_HERE

zerodha:
  api_key: YOUR_ZERODHA_API_KEY_HERE
  api_secret: YOUR_ZERODHA_API_SECRET_HERE
```

### Risk Management

```yaml
risk_management:
  max_portfolio_risk: 0.1       # 10% of total capital
  max_position_size: 0.1        # 10% per position
  max_daily_loss: 0.1           # 10% max daily loss
  default_stop_loss: 0.1        # 10% stop loss per trade
  max_positions: 5              # Maximum concurrent positions
```

### Trading Mode

```yaml
trading:
  mode: paper  # Use "paper" for testing, "live" for real trading
  product_type: MIS  # MIS (intraday) or NRML (overnight)
```

## Usage

### Web Dashboard (Recommended)

Start the web application:

```bash
python run_web.py
```

Then open your browser to `http://localhost:5001`

Features available:
- Token refresh and authentication
- Historical data download (full and incremental)
- Strategy backtesting with visual reports
- Results analysis and comparison

### Command Line Usage

#### Authenticate with Fyers

```bash
python scripts/login_fyers.py
```

#### Download Historical Data

```bash
python scripts/download_fyers_data.py \
  --symbol NSE:NIFTY50-INDEX \
  --from 2024-01-01 \
  --to 2024-11-01 \
  --resolution D
```

#### Run Backtests

```bash
python scripts/backtest_custom_5min_strategy.py
```

### Creating a New Strategy

Create a new file in `trading/strategies/` (e.g., `my_strategy.py`):

```python
from trading.strategies.base_strategy import BaseStrategy, Signal

class MyStrategy(BaseStrategy):
    def __init__(self, params=None):
        super().__init__(name="MyStrategy", params=params)

    def generate_signals(self, data):
        """
        Generate trading signals based on data
        Returns: List of Signal objects
        """
        # Your strategy logic here
        pass

    def calculate_position_size(self, signal, capital):
        """
        Calculate position size based on signal and available capital
        """
        # Your position sizing logic here
        pass
```

## Module Overview

### Data Manager
- Fetches real-time and historical data from Fyers/Zerodha
- Caches data to reduce API calls
- Manages instrument lists and contract details

### Strategies
- Base strategy class for all strategies
- Each strategy is independent and modular
- Strategies receive data and return signals

### Risk Manager
- Validates trades against risk parameters
- Calculates position sizes
- Manages stop-loss orders
- Tracks daily and portfolio-level risk

### Backtester
- Simulates strategy performance on historical data
- Calculates performance metrics (Sharpe ratio, max drawdown, etc.)
- Generates detailed HTML reports

### Live Trader
- Executes strategies in real-time
- Manages order placement and tracking
- Supports both paper and live trading modes

### Database
- Stores trades, positions, and performance data
- SQLite by default (easy to switch to PostgreSQL)
- Tracks historical strategy performance

## Testing

Run all tests:
```bash
pytest tests/ -v
```

Run with coverage:
```bash
pytest tests/ --cov=trading --cov-report=html
```

## Security Notes

⚠️ **IMPORTANT SECURITY GUIDELINES**

1. **Never commit API credentials** to version control
2. Use `.env` or separate credential files (already git-ignored)
3. `config/config.yaml` is git-ignored - keep your credentials there
4. Review `.gitignore` before committing
5. Start with paper trading before going live
6. Always test strategies thoroughly in backtests

## Development Workflow

1. **Develop Strategy**: Create and test strategy in isolation
2. **Backtest**: Validate on historical data using the web dashboard
3. **Paper Trade**: Test in real-time with paper money
4. **Monitor**: Watch performance and logs
5. **Go Live**: Deploy with real capital (if satisfied)

## Logging

Logs are stored in `logs/trading.log`. Log levels:
- **DEBUG**: Detailed information for debugging
- **INFO**: General system information
- **WARNING**: Warning messages
- **ERROR**: Error messages
- **CRITICAL**: Critical issues

Configure log level in `config/config.yaml`:
```yaml
logging:
  level: INFO
  file_path: logs/trading.log
```

## Troubleshooting

### Virtual Environment Issues
```bash
# Deactivate current environment
deactivate

# Remove old environment
rm -rf .venv

# Create new environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Database Issues
```bash
# Reset database (WARNING: Deletes all data)
rm data/trading.db
python -c "from trading.database import DatabaseManager; DatabaseManager().create_tables()"
```

### API Authentication Issues
- Ensure your access tokens are fresh (they expire)
- Run the appropriate login script to refresh tokens
- Check that your API keys are correct in config.yaml

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

**USE AT YOUR OWN RISK**

Trading in options and derivatives involves substantial risk of loss. This software is provided as-is without any guarantees. Always test thoroughly before using real capital. The authors and contributors are not responsible for any financial losses incurred while using this system.

This is educational software. Past performance does not guarantee future results.

## Support

For issues and questions:
1. Check the documentation in the `docs/` folder
2. Review logs in `logs/trading.log`
3. Enable DEBUG logging for detailed information
4. Open an issue on GitHub

## Resources

- [Fyers API Documentation](https://api-docs.fyers.in/)
- [Zerodha Kite Connect Documentation](https://kite.trade/docs/connect/v3/)
- [Options Trading Basics](https://zerodha.com/varsity/)
- [Risk Management in Trading](https://zerodha.com/varsity/module/risk-management/)
