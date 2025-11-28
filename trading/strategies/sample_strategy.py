"""
Sample Strategy - Simple moving average crossover strategy for options

This is a basic example to demonstrate how to create a trading strategy.
"""

import pandas as pd
from typing import Dict, List, Any
from .base_strategy import BaseStrategy, Signal


class MovingAverageCrossoverStrategy(BaseStrategy):
    """
    Simple Moving Average Crossover Strategy

    Generates BUY signal when short MA crosses above long MA
    Generates SELL signal when short MA crosses below long MA
    """

    def __init__(self, params: Dict[str, Any] = None):
        """
        Initialize strategy

        Args:
            params: Strategy parameters
                - short_window: Short moving average window (default: 10)
                - long_window: Long moving average window (default: 30)
                - symbol: Trading symbol
        """
        default_params = {
            'short_window': 10,
            'long_window': 30,
            'symbol': 'NIFTY'
        }

        if params:
            default_params.update(params)

        super().__init__(name="MA_Crossover", params=default_params)

        self.short_window = self.params['short_window']
        self.long_window = self.params['long_window']
        self.symbol = self.params['symbol']

    def generate_signals(self, data: pd.DataFrame) -> List[Signal]:
        """
        Generate trading signals based on MA crossover

        Args:
            data: Historical OHLCV data

        Returns:
            List of Signal objects
        """
        signals = []

        # Need enough data for long MA
        if len(data) < self.long_window:
            return signals

        # Calculate moving averages
        data = data.copy()
        data['short_ma'] = data['close'].rolling(window=self.short_window).mean()
        data['long_ma'] = data['close'].rolling(window=self.long_window).mean()

        # Get last two rows to detect crossover
        if len(data) < 2:
            return signals

        prev_row = data.iloc[-2]
        curr_row = data.iloc[-1]

        # Check for bullish crossover (BUY signal)
        if (prev_row['short_ma'] <= prev_row['long_ma'] and
            curr_row['short_ma'] > curr_row['long_ma']):

            # Check if we don't already have a position
            if self.symbol not in self.positions or self.positions[self.symbol] == 0:
                signal = Signal(
                    symbol=self.symbol,
                    action='BUY',
                    quantity=1,  # Will be calculated by position sizing
                    price=curr_row['close'],
                    metadata={
                        'short_ma': curr_row['short_ma'],
                        'long_ma': curr_row['long_ma'],
                        'signal_type': 'bullish_crossover'
                    }
                )
                signals.append(signal)

        # Check for bearish crossover (SELL signal)
        elif (prev_row['short_ma'] >= prev_row['long_ma'] and
              curr_row['short_ma'] < curr_row['long_ma']):

            # Check if we have a position to close
            if self.symbol in self.positions and self.positions[self.symbol] > 0:
                signal = Signal(
                    symbol=self.symbol,
                    action='SELL',
                    quantity=self.positions[self.symbol],
                    price=curr_row['close'],
                    metadata={
                        'short_ma': curr_row['short_ma'],
                        'long_ma': curr_row['long_ma'],
                        'signal_type': 'bearish_crossover'
                    }
                )
                signals.append(signal)

        return signals

    def calculate_position_size(
        self,
        signal: Signal,
        capital: float,
        risk_params: Dict[str, Any]
    ) -> int:
        """
        Calculate position size

        Simple fixed percentage method - risk 2% of capital per trade

        Args:
            signal: Trading signal
            capital: Available capital
            risk_params: Risk parameters

        Returns:
            Position size
        """
        risk_per_trade = 0.02  # 2% risk per trade
        stop_loss_pct = 0.02   # 2% stop loss

        # Calculate position size based on risk
        risk_amount = capital * risk_per_trade
        position_value = risk_amount / stop_loss_pct

        # Calculate quantity
        quantity = int(position_value / signal.price)

        # Ensure at least 1 lot
        return max(1, quantity)


# Example usage in comments:
"""
# How to use this strategy:

from src.strategies.sample_strategy import MovingAverageCrossoverStrategy
from src.backtester import Backtester
from src.utils import ConfigLoader
import pandas as pd

# Load configuration
config = ConfigLoader.load_config('config/config.yaml')

# Create strategy instance
strategy = MovingAverageCrossoverStrategy(params={
    'short_window': 10,
    'long_window': 30,
    'symbol': 'NIFTY24DEC20000CE'
})

# Load historical data
data = pd.read_csv('data/historical/NIFTY.csv', index_col=0, parse_dates=True)

# Create backtester
backtester = Backtester(config)

# Run backtest
results = backtester.run(strategy, data)

# Print results
results.print_summary()
"""
