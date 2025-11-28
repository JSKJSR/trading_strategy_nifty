"""
Backtester - Engine for backtesting trading strategies on historical data
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List
from datetime import datetime
from collections import defaultdict


class BacktestResult:
    """Stores and calculates backtest results"""

    def __init__(self, trades: List[Dict], initial_capital: float):
        self.trades = trades
        self.initial_capital = initial_capital
        self.final_capital = initial_capital
        self.equity_curve = []

        self._calculate_metrics()

    def _calculate_metrics(self) -> None:
        """Calculate performance metrics"""
        if not self.trades:
            self.total_trades = 0
            self.winning_trades = 0
            self.losing_trades = 0
            self.total_pnl = 0.0
            self.win_rate = 0.0
            self.avg_win = 0.0
            self.avg_loss = 0.0
            self.max_drawdown = 0.0
            self.sharpe_ratio = 0.0
            self.roi = 0.0
            return

        # Calculate basic metrics
        self.total_trades = len(self.trades)

        pnls = [t['pnl'] for t in self.trades if 'pnl' in t]
        self.total_pnl = sum(pnls)
        self.final_capital = self.initial_capital + self.total_pnl

        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]

        self.winning_trades = len(wins)
        self.losing_trades = len(losses)
        self.win_rate = self.winning_trades / self.total_trades if self.total_trades > 0 else 0

        self.avg_win = np.mean(wins) if wins else 0
        self.avg_loss = np.mean(losses) if losses else 0

        # Calculate equity curve and drawdown
        equity = self.initial_capital
        peak = equity
        max_dd = 0

        for pnl in pnls:
            equity += pnl
            self.equity_curve.append(equity)

            if equity > peak:
                peak = equity

            drawdown = (peak - equity) / peak if peak > 0 else 0
            max_dd = max(max_dd, drawdown)

        self.max_drawdown = max_dd

        # Calculate Sharpe ratio (simplified)
        if len(pnls) > 1:
            returns = np.array(pnls) / self.initial_capital
            self.sharpe_ratio = (np.mean(returns) / np.std(returns)) * np.sqrt(252) if np.std(returns) > 0 else 0
        else:
            self.sharpe_ratio = 0

        # ROI
        self.roi = (self.total_pnl / self.initial_capital) * 100

    def summary(self) -> Dict[str, Any]:
        """Get summary of backtest results"""
        return {
            'initial_capital': self.initial_capital,
            'final_capital': self.final_capital,
            'total_pnl': self.total_pnl,
            'roi': self.roi,
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': self.win_rate,
            'avg_win': self.avg_win,
            'avg_loss': self.avg_loss,
            'max_drawdown': self.max_drawdown,
            'sharpe_ratio': self.sharpe_ratio,
        }

    def print_summary(self) -> None:
        """Print formatted summary"""
        summary = self.summary()
        print("\n" + "="*50)
        print("BACKTEST RESULTS")
        print("="*50)
        print(f"Initial Capital: ₹{summary['initial_capital']:,.2f}")
        print(f"Final Capital: ₹{summary['final_capital']:,.2f}")
        print(f"Total P&L: ₹{summary['total_pnl']:,.2f}")
        print(f"ROI: {summary['roi']:.2f}%")
        print("-"*50)
        print(f"Total Trades: {summary['total_trades']}")
        print(f"Winning Trades: {summary['winning_trades']}")
        print(f"Losing Trades: {summary['losing_trades']}")
        print(f"Win Rate: {summary['win_rate']*100:.2f}%")
        print("-"*50)
        print(f"Average Win: ₹{summary['avg_win']:,.2f}")
        print(f"Average Loss: ₹{summary['avg_loss']:,.2f}")
        print(f"Max Drawdown: {summary['max_drawdown']*100:.2f}%")
        print(f"Sharpe Ratio: {summary['sharpe_ratio']:.2f}")
        print("="*50 + "\n")


class Backtester:
    """
    Backtesting engine for trading strategies

    Uses dependency injection - strategies and data are passed as parameters
    """

    def __init__(self, config: Dict[str, Any], logger=None):
        """
        Initialize Backtester

        Args:
            config: Configuration dictionary
            logger: Logger instance (injected)
        """
        self.config = config
        self.logger = logger

        # Load backtest parameters
        bt_config = config.get('backtesting', {})
        self.initial_capital = bt_config.get('initial_capital', 100000)
        self.commission = bt_config.get('commission', 0.0003)
        self.slippage = bt_config.get('slippage', 0.0005)

    def run(
        self,
        strategy: Any,  # Strategy instance
        data: pd.DataFrame,
        risk_manager: Optional[Any] = None
    ) -> BacktestResult:
        """
        Run backtest on strategy

        Args:
            strategy: Strategy instance
            data: Historical OHLCV data
            risk_manager: Optional risk manager instance

        Returns:
            BacktestResult object
        """
        if self.logger:
            self.logger.info(f"Starting backtest for strategy: {strategy.name}")

        # Initialize tracking variables
        capital = self.initial_capital
        positions = {}
        trades = []
        current_positions = []

        # Iterate through data
        for i in range(len(data)):
            current_data = data.iloc[:i+1]

            # Generate signals from strategy
            signals = strategy.generate_signals(current_data)

            # Process each signal
            for signal in signals:
                if signal.action == 'BUY':
                    # Check if we can open position
                    if signal.symbol in positions:
                        continue  # Already have position

                    # Get current price (with slippage)
                    price = data.iloc[i]['close'] * (1 + self.slippage)

                    # Calculate position size
                    if risk_manager:
                        quantity = risk_manager.calculate_position_size(
                            capital=capital,
                            price=price
                        )
                    else:
                        quantity = strategy.calculate_position_size(
                            signal=signal,
                            capital=capital,
                            risk_params={}
                        )

                    # Calculate cost
                    cost = quantity * price
                    commission_cost = cost * self.commission

                    # Check if we have enough capital
                    if cost + commission_cost > capital:
                        continue

                    # Open position
                    positions[signal.symbol] = {
                        'entry_price': price,
                        'quantity': quantity,
                        'entry_time': data.index[i],
                        'cost': cost + commission_cost
                    }

                    capital -= (cost + commission_cost)

                    current_positions.append({
                        'symbol': signal.symbol,
                        'quantity': quantity
                    })

                    if self.logger:
                        self.logger.debug(f"BUY {signal.symbol}: qty={quantity}, price={price:.2f}")

                elif signal.action == 'SELL':
                    # Check if we have position to close
                    if signal.symbol not in positions:
                        continue

                    position = positions[signal.symbol]

                    # Get current price (with slippage)
                    price = data.iloc[i]['close'] * (1 - self.slippage)

                    # Calculate proceeds
                    proceeds = position['quantity'] * price
                    commission_cost = proceeds * self.commission

                    # Calculate P&L
                    pnl = proceeds - position['cost'] - commission_cost

                    # Record trade
                    trade = {
                        'symbol': signal.symbol,
                        'entry_price': position['entry_price'],
                        'exit_price': price,
                        'quantity': position['quantity'],
                        'entry_time': position['entry_time'],
                        'exit_time': data.index[i],
                        'pnl': pnl,
                        'pnl_pct': (pnl / position['cost']) * 100
                    }
                    trades.append(trade)

                    # Update capital
                    capital += (proceeds - commission_cost)

                    # Remove position
                    del positions[signal.symbol]

                    # Update current_positions
                    current_positions = [
                        p for p in current_positions if p['symbol'] != signal.symbol
                    ]

                    if self.logger:
                        self.logger.debug(f"SELL {signal.symbol}: pnl={pnl:.2f}")

        # Close any remaining positions at the end
        if positions:
            last_price = data.iloc[-1]['close']
            for symbol, position in positions.items():
                proceeds = position['quantity'] * last_price
                commission_cost = proceeds * self.commission
                pnl = proceeds - position['cost'] - commission_cost

                trade = {
                    'symbol': symbol,
                    'entry_price': position['entry_price'],
                    'exit_price': last_price,
                    'quantity': position['quantity'],
                    'entry_time': position['entry_time'],
                    'exit_time': data.index[-1],
                    'pnl': pnl,
                    'pnl_pct': (pnl / position['cost']) * 100
                }
                trades.append(trade)

                capital += (proceeds - commission_cost)

        if self.logger:
            self.logger.info(f"Backtest completed: {len(trades)} trades executed")

        # Create and return result
        result = BacktestResult(trades, self.initial_capital)
        return result
