"""
Custom 5-Minute Intraday Trading Strategy

Strategy Rules:
1. Calculate 'value' from first candle's open price
2. Wait for nth candle where n = value
3. Monitor for long/short setups based on high_n and low_n
4. Manage trades with calculated SL and TP
5. Max 3 trades per day OR 2 stop losses
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime, time
from trading.strategies.base_strategy import BaseStrategy, Signal


class Custom5MinStrategy(BaseStrategy):
    """
    Custom 5-Minute Intraday Strategy

    This strategy doesn't generate signals in the traditional way.
    Instead, it needs to be used with a specialized intraday backtester
    that can handle intra-candle TP/SL hits and day-based trade management.
    """

    def __init__(self, params: Optional[Dict[str, Any]] = None):
        """
        Initialize strategy

        Args:
            params: Strategy parameters including 'symbol'
        """
        super().__init__(name="Custom5MinIntradayStrategy", params=params)
        self.symbol = params.get('symbol', 'NIFTY50-INDEX')

    def _reduce_to_single_digit(self, number: int) -> int:
        """
        Reduce a number to a single digit by repeatedly summing its digits.

        Example: 75 -> 7+5=12 -> 1+2=3

        Args:
            number: Number to reduce

        Returns:
            Single digit (1-9)
        """
        while number >= 10:
            number = sum(int(digit) for digit in str(number))

        # If result is 0, return 1
        if number == 0:
            number = 1

        return number

    def calculate_value_from_open(self, open_price: float) -> int:
        """
        Calculate the value (n) from the first candle's open price

        Formula:
        1. value = round(mod((sqrt(open_price) * 180) - 225, 360))
        2. Reduce to single digit by repeatedly summing digits
        3. If value == 0, set value = 1

        Args:
            open_price: Open price of first candle

        Returns:
            Value (n) - which candle to use as reference (always 1-9)
        """
        value = round(((np.sqrt(open_price) * 180) - 225) % 360)

        # Reduce to single digit
        value = self._reduce_to_single_digit(int(value))

        return int(value)

    def generate_signals(self, data: pd.DataFrame) -> List[Signal]:
        """
        This method is required by BaseStrategy but not used for this intraday strategy.
        The actual logic is implemented in the specialized backtester.

        Args:
            data: Historical OHLCV data

        Returns:
            Empty list (signals handled by backtester)
        """
        return []

    def calculate_position_size(
        self,
        signal: Signal,
        capital: float,
        risk_params: Dict[str, Any]
    ) -> int:
        """
        Calculate position size for a trade

        For futures trading, typically use 1 lot
        For stocks, can calculate based on capital and risk

        Args:
            signal: Trading signal
            capital: Available capital
            risk_params: Risk parameters including stop loss distance

        Returns:
            Position size (quantity)
        """
        # For NIFTY futures, typically trade in lots
        # 1 lot = 25/50 depending on contract
        lot_size = risk_params.get('lot_size', 1)
        return lot_size

    def get_trade_setup_long(
        self,
        high_n: float,
        low_n: float,
        candle_high: float
    ) -> Dict[str, float]:
        """
        Calculate long trade parameters

        Args:
            high_n: High of reference candle (Cn)
            low_n: Low of reference candle (Cn)
            candle_high: High of trigger candle (X)

        Returns:
            Dictionary with entry_price, stop_loss, target
        """
        entry_price = candle_high
        sl_distance = candle_high - low_n

        return {
            'entry_price': entry_price,
            'stop_loss': entry_price - sl_distance,
            'target': entry_price + sl_distance,
            'sl_distance': sl_distance
        }

    def get_trade_setup_short(
        self,
        high_n: float,
        low_n: float,
        candle_low: float
    ) -> Dict[str, float]:
        """
        Calculate short trade parameters

        Args:
            high_n: High of reference candle (Cn)
            low_n: Low of reference candle (Cn)
            candle_low: Low of trigger candle (X)

        Returns:
            Dictionary with entry_price, stop_loss, target
        """
        entry_price = candle_low
        sl_distance = high_n - candle_low

        return {
            'entry_price': entry_price,
            'stop_loss': entry_price + sl_distance,
            'target': entry_price - sl_distance,
            'sl_distance': sl_distance
        }
