"""
Intraday Backtester - Specialized backtester for 5-minute intraday strategies

This backtester handles:
- Day-based trade management
- Intra-candle SL/TP checking
- Multiple trades per day with limits
- Detailed trade logging for reporting
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, time
from collections import defaultdict


class IntradayTrade:
    """Represents a single intraday trade"""

    def __init__(
        self,
        trade_id: int,
        date: str,
        direction: str,
        entry_price: float,
        entry_time: datetime,
        entry_candle_index: int,
        entry_candle_number: int,
        stop_loss: float,
        target: float,
        quantity: int = 1,
        reference_candle_number: Optional[int] = None,
        total_candles_in_day: Optional[int] = None,
        open_price: Optional[float] = None
    ):
        self.trade_id = trade_id
        self.date = date
        self.direction = direction  # 'LONG' or 'SHORT'
        self.entry_price = entry_price
        self.entry_time = entry_time
        self.entry_candle_index = entry_candle_index
        self.entry_candle_number = entry_candle_number  # Candle number within the day (1-based)
        self.reference_candle_number = reference_candle_number  # The 'n' value
        self.total_candles_in_day = total_candles_in_day
        self.open_price = open_price  # First candle's open price
        self.stop_loss = stop_loss
        self.target = target
        self.quantity = quantity

        # Calculate strike price (rounded to nearest 50)
        self.strike_price = (round(entry_price / 50) * 50) - 50 if direction == "LONG" else (round(entry_price / 50) * 50) + 50

        # Exit details (filled when trade closes)
        self.exit_price: Optional[float] = None
        self.exit_time: Optional[datetime] = None
        self.exit_candle_index: Optional[int] = None
        self.exit_candle_number: Optional[int] = None  # Exit candle number within the day
        self.exit_reason: Optional[str] = None  # 'TARGET', 'STOP_LOSS', 'EOD'
        self.pnl: Optional[float] = None
        self.points: Optional[float] = None

    def close_trade(
        self,
        exit_price: float,
        exit_time: datetime,
        exit_candle_index: int,
        exit_candle_number: int,
        exit_reason: str
    ):
        """Close the trade and calculate P&L"""
        self.exit_price = exit_price
        self.exit_time = exit_time
        self.exit_candle_index = exit_candle_index
        self.exit_candle_number = exit_candle_number
        self.exit_reason = exit_reason

        # Calculate points
        if self.direction == 'LONG':
            self.points = exit_price - self.entry_price
        else:  # SHORT
            self.points = self.entry_price - exit_price

        # Calculate P&L (points * quantity)
        self.pnl = self.points * self.quantity

    def to_dict(self) -> Dict[str, Any]:
        """Convert trade to dictionary for reporting"""
        return {
            'trade_id': self.trade_id,
            'date': self.date,
            'direction': self.direction,
            'open_price': self.open_price,
            'reference_candle_number': self.reference_candle_number,
            'entry_candle_number': self.entry_candle_number,
            'entry_time': self.entry_time,
            'entry_price': self.entry_price,
            'strike_price': self.strike_price,
            'stop_loss': self.stop_loss,
            'target': self.target,
            'exit_candle_number': self.exit_candle_number,
            'exit_time': self.exit_time,
            'exit_price': self.exit_price,
            'exit_reason': self.exit_reason,
            'points': self.points,
            'pnl': self.pnl,
            'quantity': self.quantity,
            'total_candles_in_day': self.total_candles_in_day
        }


class IntradayBacktestResult:
    """Stores and analyzes backtest results"""

    def __init__(self, trades: List[IntradayTrade], strategy_params: Dict[str, Any], day_summaries: Optional[List[Dict[str, Any]]] = None):
        self.trades = trades
        self.strategy_params = strategy_params
        self.day_summaries = day_summaries or []
        self._calculate_metrics()

    def _calculate_metrics(self):
        """Calculate performance metrics"""
        if not self.trades:
            self.total_trades = 0
            self.winning_trades = 0
            self.losing_trades = 0
            self.total_pnl = 0.0
            self.total_points = 0.0
            self.win_rate = 0.0
            self.avg_win_points = 0.0
            self.avg_loss_points = 0.0
            self.avg_pnl = 0.0
            self.max_drawdown = 0.0
            self.profit_factor = 0.0
            return

        self.total_trades = len(self.trades)

        # Separate wins and losses
        wins = [t for t in self.trades if t.pnl > 0]
        losses = [t for t in self.trades if t.pnl <= 0]

        self.winning_trades = len(wins)
        self.losing_trades = len(losses)
        self.win_rate = (self.winning_trades / self.total_trades) * 100 if self.total_trades > 0 else 0

        # Calculate P&L metrics
        self.total_pnl = sum(t.pnl for t in self.trades)
        self.total_points = sum(t.points for t in self.trades)
        self.avg_pnl = self.total_pnl / self.total_trades if self.total_trades > 0 else 0

        # Win/Loss averages
        self.avg_win_points = np.mean([t.points for t in wins]) if wins else 0
        self.avg_loss_points = np.mean([t.points for t in losses]) if losses else 0

        # Profit factor
        total_profit = sum(t.pnl for t in wins)
        total_loss = abs(sum(t.pnl for t in losses))
        self.profit_factor = total_profit / total_loss if total_loss > 0 else 0

        # Max drawdown
        cumulative_pnl = 0
        peak = 0
        max_dd = 0

        for trade in self.trades:
            cumulative_pnl += trade.pnl
            if cumulative_pnl > peak:
                peak = cumulative_pnl
            drawdown = peak - cumulative_pnl
            if drawdown > max_dd:
                max_dd = drawdown

        self.max_drawdown = max_dd

        # Breakdown by exit reason
        self.target_hits = len([t for t in self.trades if t.exit_reason == 'TARGET'])
        self.stop_loss_hits = len([t for t in self.trades if t.exit_reason == 'STOP_LOSS'])
        self.eod_exits = len([t for t in self.trades if t.exit_reason == 'EOD'])

    def get_trades_dataframe(self) -> pd.DataFrame:
        """Get trades as a DataFrame"""
        return pd.DataFrame([t.to_dict() for t in self.trades])

    def summary(self) -> Dict[str, Any]:
        """Get summary statistics"""
        return {
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': self.win_rate,
            'total_pnl': self.total_pnl,
            'total_points': self.total_points,
            'avg_pnl': self.avg_pnl,
            'avg_win_points': self.avg_win_points,
            'avg_loss_points': self.avg_loss_points,
            'max_drawdown': self.max_drawdown,
            'profit_factor': self.profit_factor,
            'target_hits': self.target_hits,
            'stop_loss_hits': self.stop_loss_hits,
            'eod_exits': self.eod_exits
        }


class IntradayBacktester:
    """
    Specialized backtester for custom 5-minute intraday strategy
    """

    def __init__(self, quantity: int = 1, lot_size: int = 1):
        """
        Initialize backtester

        Args:
            quantity: Number of lots to trade
            lot_size: Size of each lot (e.g., 50 for NIFTY)
        """
        self.quantity = quantity * lot_size
        self.trade_counter = 0

    def run(
        self,
        strategy,
        data: pd.DataFrame
    ) -> IntradayBacktestResult:
        """
        Run backtest on the strategy

        Args:
            strategy: Custom5MinStrategy instance
            data: DataFrame with 5-minute OHLCV data

        Returns:
            IntradayBacktestResult with all trades and metrics
        """
        # Ensure data is sorted by timestamp
        data = data.sort_index()

        # Add date column for grouping
        data['date'] = data.index.date

        # Group data by trading day
        all_trades = []
        day_summaries = []

        for date, day_data in data.groupby('date'):
            day_trades, day_summary = self._backtest_single_day(strategy, day_data, str(date))
            all_trades.extend(day_trades)
            day_summaries.append(day_summary)

        # Create result object
        result = IntradayBacktestResult(all_trades, strategy.params, day_summaries)
        return result

    def _backtest_single_day(
        self,
        strategy,
        day_data: pd.DataFrame,
        date_str: str
    ) -> Tuple[List[IntradayTrade], Dict[str, Any]]:
        """
        Backtest a single trading day

        Args:
            strategy: Strategy instance
            day_data: DataFrame for one day
            date_str: Date string

        Returns:
            Tuple of (list of trades, day summary dict)
        """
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

        # Step 1: Calculate value from first candle
        first_candle = day_data.iloc[0]
        first_candle_open = first_candle['open']
        value = strategy.calculate_value_from_open(first_candle_open)
        # value is now 1-9 (1-based candle number)

        # Step 2: Check if we have enough candles
        if value > total_candles:
            # Not enough candles in the day
            day_summary = {
                'date': date_str,
                'total_candles': total_candles,
                'reference_candle_number': value,
                'reason': f'Reference candle {value} exceeds available candles {total_candles}',
                'trades_count': 0
            }
            return [], day_summary

        # Reference candle (Cn) - value is 1-based, so subtract 1 for 0-based index
        ref_candle = day_data.iloc[value - 1]
        high_n = ref_candle['high']
        low_n = ref_candle['low']

        # Step 3: Monitor subsequent candles for setups
        long_setup_triggered = False
        short_setup_triggered = False
        long_entry_candle_idx = None
        short_entry_candle_idx = None
        trigger_candle_high = None
        trigger_candle_low = None

        # Track open trades
        open_trade: Optional[IntradayTrade] = None

        # Iterate through candles after reference candle
        # value is 1-based, so we start from index value (which is the candle after ref_candle)
        for i in range(value, len(day_data)):
            candle = day_data.iloc[i]
            candle_idx = i

            # Check trade limits
            max_trades_reached = len(trades) >= 3
            max_sl_reached = stop_loss_count >= 2

            if max_trades_reached or max_sl_reached:
                # Close any open trade at EOD
                if open_trade:
                    open_trade.close_trade(
                        exit_price=candle['close'],
                        exit_time=day_data.index[i],
                        exit_candle_index=i,
                        exit_candle_number=i + 1,  # 1-based candle number
                        exit_reason='EOD'
                    )
                    trades.append(open_trade)
                break

            # If we have an open trade, check for SL/TP
            if open_trade:
                exit_result = self._check_exit_conditions(open_trade, candle, day_data.index[i], i)

                if exit_result:
                    exit_price, exit_reason = exit_result
                    open_trade.close_trade(
                        exit_price=exit_price,
                        exit_time=day_data.index[i],
                        exit_candle_index=i,
                        exit_candle_number=i + 1,  # 1-based candle number
                        exit_reason=exit_reason
                    )
                    trades.append(open_trade)

                    if exit_reason == 'STOP_LOSS':
                        stop_loss_count += 1

                    open_trade = None
                    continue

            # Look for new setups only if no open trade
            if not open_trade:
                # Check for LONG setup trigger
                if not long_setup_triggered and candle['close'] > high_n:
                    long_setup_triggered = True
                    long_entry_candle_idx = i
                    trigger_candle_high = candle['high']

                # Check for SHORT setup trigger
                if not short_setup_triggered and candle['close'] < low_n:
                    short_setup_triggered = True
                    short_entry_candle_idx = i
                    trigger_candle_low = candle['low']

                # Try to enter LONG trade
                if long_setup_triggered and long_entry_candle_idx == i - 1:
                    # This is candle Y (next candle after X)
                    # Enter if price crosses above high(X)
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
                            entry_candle_number=i + 1,  # 1-based candle number
                            stop_loss=trade_params['stop_loss'],
                            target=trade_params['target'],
                            quantity=self.quantity,
                            reference_candle_number=value,  # value is already 1-based (1-9)
                            total_candles_in_day=total_candles,
                            open_price=first_candle_open
                        )

                        # Check if SL/TP hit in same candle
                        exit_result = self._check_exit_conditions(open_trade, candle, day_data.index[i], i)
                        if exit_result:
                            exit_price, exit_reason = exit_result
                            open_trade.close_trade(
                                exit_price=exit_price,
                                exit_time=day_data.index[i],
                                exit_candle_index=i,
                                exit_candle_number=i + 1,  # 1-based candle number
                                exit_reason=exit_reason
                            )
                            trades.append(open_trade)

                            if exit_reason == 'STOP_LOSS':
                                stop_loss_count += 1

                            open_trade = None

                        long_setup_triggered = False  # Reset for next setup

                # Try to enter SHORT trade
                if short_setup_triggered and short_entry_candle_idx == i - 1:
                    # This is candle Y (next candle after X)
                    # Enter if price crosses below low(X)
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
                            entry_candle_number=i + 1,  # 1-based candle number
                            stop_loss=trade_params['stop_loss'],
                            target=trade_params['target'],
                            quantity=self.quantity,
                            reference_candle_number=value,  # value is already 1-based (1-9)
                            total_candles_in_day=total_candles,
                            open_price=first_candle_open
                        )

                        # Check if SL/TP hit in same candle
                        exit_result = self._check_exit_conditions(open_trade, candle, day_data.index[i], i)
                        if exit_result:
                            exit_price, exit_reason = exit_result
                            open_trade.close_trade(
                                exit_price=exit_price,
                                exit_time=day_data.index[i],
                                exit_candle_index=i,
                                exit_candle_number=i + 1,  # 1-based candle number
                                exit_reason=exit_reason
                            )
                            trades.append(open_trade)

                            if exit_reason == 'STOP_LOSS':
                                stop_loss_count += 1

                            open_trade = None

                        short_setup_triggered = False  # Reset for next setup

        # Close any remaining open trade at EOD
        if open_trade:
            last_candle = day_data.iloc[-1]
            open_trade.close_trade(
                exit_price=last_candle['close'],
                exit_time=day_data.index[-1],
                exit_candle_index=len(day_data) - 1,
                exit_candle_number=len(day_data),  # 1-based candle number
                exit_reason='EOD'
            )
            trades.append(open_trade)

        # Create day summary
        day_summary = {
            'date': date_str,
            'total_candles': total_candles,
            'reference_candle_number': value,  # value is already 1-based (1-9)
            'reason': 'Traded' if trades else 'No setups triggered',
            'trades_count': len(trades)
        }

        return trades, day_summary

    def _check_exit_conditions(
        self,
        trade: IntradayTrade,
        candle: pd.Series,
        timestamp: datetime,
        candle_idx: int
    ) -> Optional[Tuple[float, str]]:
        """
        Check if SL or TP is hit in the current candle

        For intra-candle evaluation:
        - If both SL and TP are within candle range, assume first hit chronologically
        - For LONG: SL below entry, TP above entry
        - For SHORT: SL above entry, TP below entry

        Args:
            trade: Open trade
            candle: Current candle data
            timestamp: Candle timestamp
            candle_idx: Candle index

        Returns:
            Tuple of (exit_price, exit_reason) if exit condition met, None otherwise
        """
        if trade.direction == 'LONG':
            # For long trade: SL is below entry, TP is above
            sl_hit = candle['low'] <= trade.stop_loss
            tp_hit = candle['high'] >= trade.target

            if sl_hit and tp_hit:
                # Both hit in same candle - assume SL hit first (conservative)
                return (trade.stop_loss, 'STOP_LOSS')
            elif sl_hit:
                return (trade.stop_loss, 'STOP_LOSS')
            elif tp_hit:
                return (trade.target, 'TARGET')

        else:  # SHORT
            # For short trade: SL is above entry, TP is below
            sl_hit = candle['high'] >= trade.stop_loss
            tp_hit = candle['low'] <= trade.target

            if sl_hit and tp_hit:
                # Both hit in same candle - assume SL hit first (conservative)
                return (trade.stop_loss, 'STOP_LOSS')
            elif sl_hit:
                return (trade.stop_loss, 'STOP_LOSS')
            elif tp_hit:
                return (trade.target, 'TARGET')

        return None
