#!/usr/bin/env python3
"""
Backtest Custom 5-Minute Intraday Strategy on NIFTY50

This script:
1. Loads 5-minute historical data from trading.db
2. Runs the custom intraday strategy backtest
3. Generates an HTML report with detailed trade analysis
4. Opens the report in a web browser

Strategy Rules:
- Calculate value from first candle's open price
- Wait for nth candle as reference
- Look for long/short setups based on high_n and low_n
- Manage trades with calculated SL and TP
- Max 3 trades per day OR 2 stop losses

Usage:
    python scripts/backtest_custom_5min_strategy.py
"""

import sys
import os
from datetime import datetime
import pandas as pd
import webbrowser

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.strategies.custom_5min_strategy import Custom5MinStrategy
from src.backtester.intraday_backtester import IntradayBacktester
from src.backtester.report_generator import HTMLReportGenerator
from src.database import DatabaseManager
from src.utils import ConfigLoader, setup_logger


def load_data_from_db(db_manager, symbol='NIFTY50-INDEX', interval='5'):
    """
    Load 5-minute data from database

    Args:
        db_manager: DatabaseManager instance
        symbol: Trading symbol
        interval: Data interval

    Returns:
        DataFrame with OHLCV data
    """
    print(f"\nLoading {interval} data for {symbol}...")

    # Get instrument
    session = db_manager.get_session()

    # First try to find by exact tradingsymbol
    from src.database.models import HistoricalData
    data_records = session.query(HistoricalData).filter(
        HistoricalData.tradingsymbol == symbol,
        HistoricalData.interval == interval
    ).order_by(HistoricalData.timestamp).all()

    session.close()

    if not data_records:
        print(f"No data found for {symbol} with interval {interval}")
        return None

    # Convert to DataFrame
    data_list = []
    for record in data_records:
        data_list.append({
            'timestamp': record.timestamp,
            'open': record.open,
            'high': record.high,
            'low': record.low,
            'close': record.close,
            'volume': record.volume
        })

    df = pd.DataFrame(data_list)
    df.set_index('timestamp', inplace=True)

    print(f"Loaded {len(df)} candles")
    print(f"Date range: {df.index[0]} to {df.index[-1]}")

    return df


def main():
    """Main function"""
    print("\n" + "="*80)
    print("Custom 5-Minute Intraday Strategy Backtest")
    print("="*80)

    # Load configuration
    config = ConfigLoader.load_config('config/config.yaml')

    # Setup logger
    logger = setup_logger(
        name="backtest_5min",
        log_file="logs/backtest_5min.log",
        level="INFO",
        console_output=True
    )

    # Initialize database manager
    db_manager = DatabaseManager(config)

    # Step 1: Load data from database
    print("\n" + "-"*80)
    print("Step 1: Loading Data from Database")
    print("-"*80)

    data = load_data_from_db(db_manager, symbol='NIFTY50-INDEX', interval='5')

    if data is None or len(data) == 0:
        print("\nError: No data available. Please download 5-minute data first.")
        print("You can use the historical data downloader to fetch 5-minute data.")
        return

    print(f"\nData Summary:")
    print(f"  Total candles: {len(data)}")
    print(f"  Date range: {data.index[0].date()} to {data.index[-1].date()}")
    print(f"  Trading days: {len(pd.unique(data.index.date))}")

    # Step 2: Initialize strategy
    print("\n" + "-"*80)
    print("Step 2: Initializing Strategy")
    print("-"*80)

    strategy = Custom5MinStrategy(params={
        'symbol': 'NIFTY50-INDEX'
    })

    print(f"Strategy: {strategy.name}")
    print(f"Symbol: {strategy.symbol}")

    # Step 3: Run backtest
    print("\n" + "-"*80)
    print("Step 3: Running Backtest")
    print("-"*80)

    # Configure backtest parameters
    quantity = 1  # Number of lots
    lot_size = 50  # NIFTY lot size (adjust as needed)

    backtester = IntradayBacktester(quantity=quantity, lot_size=lot_size)

    print(f"Quantity: {quantity} lot(s)")
    print(f"Lot size: {lot_size}")
    print(f"Effective quantity: {quantity * lot_size}")
    print("\nRunning backtest... This may take a moment.\n")

    result = backtester.run(strategy, data)

    # Step 4: Display results
    print("\n" + "-"*80)
    print("Step 4: Backtest Results")
    print("-"*80)

    summary = result.summary()

    print("\n" + "="*80)
    print("PERFORMANCE SUMMARY")
    print("="*80)
    print(f"Total Trades:           {summary['total_trades']}")
    print(f"Winning Trades:         {summary['winning_trades']}")
    print(f"Losing Trades:          {summary['losing_trades']}")
    print(f"Win Rate:               {summary['win_rate']:.2f}%")
    print("-"*80)
    print(f"Total P&L:              ₹{summary['total_pnl']:,.2f}")
    print(f"Total Points:           {summary['total_points']:,.2f}")
    print(f"Average P&L per Trade:  ₹{summary['avg_pnl']:,.2f}")
    print("-"*80)
    print(f"Average Win Points:     {summary['avg_win_points']:.2f}")
    print(f"Average Loss Points:    {summary['avg_loss_points']:.2f}")
    print(f"Profit Factor:          {summary['profit_factor']:.2f}")
    print(f"Max Drawdown:           ₹{summary['max_drawdown']:,.2f}")
    print("-"*80)
    print(f"Target Hits:            {summary['target_hits']}")
    print(f"Stop Loss Hits:         {summary['stop_loss_hits']}")
    print(f"EOD Exits:              {summary['eod_exits']}")
    print("="*80)

    # Step 5: Generate HTML report
    print("\n" + "-"*80)
    print("Step 5: Generating HTML Report")
    print("-"*80)

    # Create reports directory if it doesn't exist
    reports_dir = "reports"
    if not os.path.exists(reports_dir):
        os.makedirs(reports_dir)

    # Generate report filename with timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_file = os.path.join(reports_dir, f"backtest_report_{timestamp}.html")

    report_generator = HTMLReportGenerator(result)
    report_path = report_generator.generate_report(report_file)

    print(f"\nReport generated successfully!")
    print(f"Report location: {os.path.abspath(report_path)}")

    # Step 6: Open report in browser
    print("\n" + "-"*80)
    print("Step 6: Opening Report in Browser")
    print("-"*80)

    try:
        webbrowser.open(f'file://{os.path.abspath(report_path)}')
        print("Report opened in your default web browser.")
    except Exception as e:
        print(f"Could not open browser automatically: {e}")
        print(f"Please open the report manually: {os.path.abspath(report_path)}")

    print("\n" + "="*80)
    print("Backtest completed successfully!")
    print("="*80 + "\n")

    # Optional: Show sample trades
    if summary['total_trades'] > 0:
        print("\n" + "-"*80)
        print("Sample Trades (First 5)")
        print("-"*80)

        trades_df = result.get_trades_dataframe()
        print(trades_df.head().to_string())
        print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nBacktest interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
