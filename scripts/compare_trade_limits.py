#!/usr/bin/env python3
"""
Compare backtest results with different max trades per day limits

This script runs the strategy with 1, 2, and 3 max trades per day
and compares the performance metrics.
"""

import sys
import os
from datetime import datetime
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.strategies.custom_5min_strategy import Custom5MinStrategy
from src.backtester.intraday_backtester import IntradayBacktester
from src.database import DatabaseManager
from src.utils import ConfigLoader


def run_backtest_with_limit(data, strategy, quantity, lot_size, max_trades_per_day, max_sl_per_day=2):
    """
    Run backtest with specific trade limit

    Args:
        data: Historical data DataFrame
        strategy: Strategy instance
        quantity: Number of lots
        lot_size: Lot size
        max_trades_per_day: Maximum trades per day
        max_sl_per_day: Maximum stop losses per day

    Returns:
        Result object
    """
    # Import here to avoid circular import
    from src.backtester.intraday_backtester import IntradayBacktester as CustomBacktester
    import pandas as pd
    import numpy as np
    from typing import List, Tuple, Dict, Any, Optional
    from datetime import datetime
    from src.backtester.intraday_backtester import IntradayTrade, IntradayBacktestResult

    # Create a custom backtester with modified limits
    class LimitedBacktester(CustomBacktester):
        def __init__(self, quantity, lot_size, max_trades, max_sl):
            super().__init__(quantity, lot_size)
            self.max_trades_per_day = max_trades
            self.max_sl_per_day = max_sl

        def _backtest_single_day(self, strategy, day_data, date_str):
            """Override to use custom limits"""
            total_candles = len(day_data)

            if total_candles < 2:
                day_summary = {
                    'date': date_str,
                    'total_candles': total_candles,
                    'reference_candle_number': None,
                    'reason': 'Insufficient candles',
                    'trades_count': 0
                }
                return [], day_summary

            trades = []
            stop_loss_count = 0

            first_candle = day_data.iloc[0]
            first_candle_open = first_candle['open']
            value = strategy.calculate_value_from_open(first_candle_open)

            if value > total_candles:
                day_summary = {
                    'date': date_str,
                    'total_candles': total_candles,
                    'reference_candle_number': value,
                    'reason': f'Reference candle {value} exceeds available candles {total_candles}',
                    'trades_count': 0
                }
                return [], day_summary

            ref_candle = day_data.iloc[value - 1]
            high_n = ref_candle['high']
            low_n = ref_candle['low']

            long_setup_triggered = False
            short_setup_triggered = False
            long_entry_candle_idx = None
            short_entry_candle_idx = None
            trigger_candle_high = None
            trigger_candle_low = None
            open_trade = None

            for i in range(value, len(day_data)):
                candle = day_data.iloc[i]
                candle_idx = i

                # Use custom limits
                max_trades_reached = len(trades) >= self.max_trades_per_day
                max_sl_reached = stop_loss_count >= self.max_sl_per_day

                if max_trades_reached or max_sl_reached:
                    if open_trade:
                        open_trade.close_trade(
                            exit_price=candle['close'],
                            exit_time=day_data.index[i],
                            exit_candle_index=i,
                            exit_candle_number=i + 1,
                            exit_reason='EOD'
                        )
                        trades.append(open_trade)
                    break

                if open_trade:
                    exit_result = self._check_exit_conditions(open_trade, candle, day_data.index[i], i)

                    if exit_result:
                        exit_price, exit_reason = exit_result
                        open_trade.close_trade(
                            exit_price=exit_price,
                            exit_time=day_data.index[i],
                            exit_candle_index=i,
                            exit_candle_number=i + 1,
                            exit_reason=exit_reason
                        )
                        trades.append(open_trade)

                        if exit_reason == 'STOP_LOSS':
                            stop_loss_count += 1

                        open_trade = None
                        continue

                if not open_trade:
                    if not long_setup_triggered and candle['close'] > high_n:
                        long_setup_triggered = True
                        long_entry_candle_idx = i
                        trigger_candle_high = candle['high']

                    if not short_setup_triggered and candle['close'] < low_n:
                        short_setup_triggered = True
                        short_entry_candle_idx = i
                        trigger_candle_low = candle['low']

                    if long_setup_triggered and long_entry_candle_idx == i - 1:
                        if candle['high'] > trigger_candle_high:
                            trade_params = strategy.get_trade_setup_long(
                                high_n, low_n, trigger_candle_high
                            )

                            self.trade_counter += 1
                            open_trade = IntradayTrade(
                                trade_id=self.trade_counter,
                                date=date_str,
                                direction='LONG',
                                entry_price=trade_params['entry_price'],
                                entry_time=day_data.index[i],
                                entry_candle_index=i,
                                entry_candle_number=i + 1,
                                stop_loss=trade_params['stop_loss'],
                                target=trade_params['target'],
                                quantity=self.quantity,
                                reference_candle_number=value,
                                total_candles_in_day=total_candles,
                                open_price=first_candle_open
                            )

                            exit_result = self._check_exit_conditions(open_trade, candle, day_data.index[i], i)
                            if exit_result:
                                exit_price, exit_reason = exit_result
                                open_trade.close_trade(
                                    exit_price=exit_price,
                                    exit_time=day_data.index[i],
                                    exit_candle_index=i,
                                    exit_candle_number=i + 1,
                                    exit_reason=exit_reason
                                )
                                trades.append(open_trade)

                                if exit_reason == 'STOP_LOSS':
                                    stop_loss_count += 1

                                open_trade = None

                            long_setup_triggered = False

                    if short_setup_triggered and short_entry_candle_idx == i - 1:
                        if candle['low'] < trigger_candle_low:
                            trade_params = strategy.get_trade_setup_short(
                                high_n, low_n, trigger_candle_low
                            )

                            self.trade_counter += 1
                            open_trade = IntradayTrade(
                                trade_id=self.trade_counter,
                                date=date_str,
                                direction='SHORT',
                                entry_price=trade_params['entry_price'],
                                entry_time=day_data.index[i],
                                entry_candle_index=i,
                                entry_candle_number=i + 1,
                                stop_loss=trade_params['stop_loss'],
                                target=trade_params['target'],
                                quantity=self.quantity,
                                reference_candle_number=value,
                                total_candles_in_day=total_candles,
                                open_price=first_candle_open
                            )

                            exit_result = self._check_exit_conditions(open_trade, candle, day_data.index[i], i)
                            if exit_result:
                                exit_price, exit_reason = exit_result
                                open_trade.close_trade(
                                    exit_price=exit_price,
                                    exit_time=day_data.index[i],
                                    exit_candle_index=i,
                                    exit_candle_number=i + 1,
                                    exit_reason=exit_reason
                                )
                                trades.append(open_trade)

                                if exit_reason == 'STOP_LOSS':
                                    stop_loss_count += 1

                                open_trade = None

                            short_setup_triggered = False

            if open_trade:
                last_candle = day_data.iloc[-1]
                open_trade.close_trade(
                    exit_price=last_candle['close'],
                    exit_time=day_data.index[-1],
                    exit_candle_index=len(day_data) - 1,
                    exit_candle_number=len(day_data),
                    exit_reason='EOD'
                )
                trades.append(open_trade)

            day_summary = {
                'date': date_str,
                'total_candles': total_candles,
                'reference_candle_number': value,
                'reason': 'Traded' if trades else 'No setups triggered',
                'trades_count': len(trades)
            }

            return trades, day_summary

    backtester = LimitedBacktester(quantity, lot_size, max_trades_per_day, max_sl_per_day)
    result = backtester.run(strategy, data)

    return result


def main():
    print("\n" + "="*100)
    print("COMPARING STRATEGY WITH DIFFERENT MAX TRADES PER DAY LIMITS")
    print("="*100 + "\n")

    # Load configuration and data
    config = ConfigLoader.load_config('config/config.yaml')
    db_manager = DatabaseManager(config)

    # Load data
    from src.database.models import HistoricalData
    session = db_manager.get_session()

    data_records = session.query(HistoricalData).filter(
        HistoricalData.tradingsymbol == 'NIFTY50-INDEX',
        HistoricalData.interval == '5'
    ).order_by(HistoricalData.timestamp).all()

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

    session.close()

    print(f"Loaded {len(df)} candles")
    print(f"Date range: {df.index[0].date()} to {df.index[-1].date()}")
    print(f"Trading days: {len(pd.unique(df.index.date))}")
    print()

    # Initialize strategy
    strategy = Custom5MinStrategy(params={'symbol': 'NIFTY50-INDEX'})
    quantity = 1
    lot_size = 50

    # Run backtests with different limits
    limits = [1, 2, 3]
    results = {}

    for limit in limits:
        print(f"\n{'='*100}")
        print(f"Running backtest with MAX {limit} TRADE(S) PER DAY...")
        print(f"{'='*100}\n")

        result = run_backtest_with_limit(df, strategy, quantity, lot_size, limit)
        results[limit] = result.summary()

    # Display comparison
    print("\n" + "="*100)
    print("COMPARISON RESULTS")
    print("="*100 + "\n")

    # Create comparison table
    comparison_data = []
    for limit in limits:
        summary = results[limit]
        comparison_data.append({
            'Max Trades/Day': limit,
            'Total Trades': summary['total_trades'],
            'Winning Trades': summary['winning_trades'],
            'Losing Trades': summary['losing_trades'],
            'Win Rate %': f"{summary['win_rate']:.2f}",
            'Total P&L': f"₹{summary['total_pnl']:,.2f}",
            'Total Points': f"{summary['total_points']:.2f}",
            'Avg P&L/Trade': f"₹{summary['avg_pnl']:.2f}",
            'Target Hits': summary['target_hits'],
            'SL Hits': summary['stop_loss_hits'],
            'EOD Exits': summary['eod_exits'],
            'Profit Factor': f"{summary['profit_factor']:.2f}",
            'Max Drawdown': f"₹{summary['max_drawdown']:,.2f}"
        })

    comparison_df = pd.DataFrame(comparison_data)

    print(comparison_df.to_string(index=False))
    print()

    # Key insights
    print("\n" + "="*100)
    print("KEY INSIGHTS")
    print("="*100 + "\n")

    for limit in limits:
        summary = results[limit]
        print(f"📊 MAX {limit} TRADE(S) PER DAY:")
        print(f"   • Total Trades: {summary['total_trades']}")
        print(f"   • Total P&L: ₹{summary['total_pnl']:,.2f} ({summary['total_points']:.2f} points)")
        print(f"   • Win Rate: {summary['win_rate']:.2f}%")
        print(f"   • Avg P&L per Trade: ₹{summary['avg_pnl']:.2f}")
        print()

    # Best configuration
    best_limit = max(limits, key=lambda x: results[x]['total_pnl'])
    print(f"🏆 BEST CONFIGURATION: Max {best_limit} trade(s) per day")
    print(f"   Total P&L: ₹{results[best_limit]['total_pnl']:,.2f}")
    print()

    print("="*100 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
