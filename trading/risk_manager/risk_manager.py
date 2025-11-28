"""
Risk Manager - Handles position sizing, risk validation, and stop-loss management
"""

from typing import Dict, Any, Optional, List
from datetime import datetime


class RiskManager:
    """
    Manages risk across the portfolio

    Uses dependency injection - receives data through method parameters
    """

    def __init__(self, config: Dict[str, Any], logger=None):
        """
        Initialize Risk Manager

        Args:
            config: Configuration dictionary
            logger: Logger instance (injected)
        """
        self.config = config
        self.logger = logger

        # Load risk parameters
        risk_config = config.get('risk_management', {})
        self.max_portfolio_risk = risk_config.get('max_portfolio_risk', 0.02)
        self.max_position_size = risk_config.get('max_position_size', 0.1)
        self.max_daily_loss = risk_config.get('max_daily_loss', 0.05)
        self.max_positions = risk_config.get('max_positions', 5)
        self.default_stop_loss = risk_config.get('default_stop_loss', 0.02)
        self.position_sizing_method = risk_config.get('position_sizing_method', 'fixed_percentage')

        # Load capital info
        capital_config = config.get('capital', {})
        self.initial_capital = capital_config.get('initial_capital', 100000)
        self.reserve_capital = capital_config.get('reserve_capital', 20000)

        # Track daily P&L
        self.daily_pnl = 0.0
        self.current_date = datetime.now().date()

    def validate_trade(
        self,
        signal: Any,  # Signal object from strategy
        current_positions: List[Dict[str, Any]],
        available_capital: float,
        current_price: float
    ) -> tuple[bool, Optional[str]]:
        """
        Validate if trade meets risk requirements

        Args:
            signal: Trading signal
            current_positions: List of current positions
            available_capital: Available capital
            current_price: Current price of instrument

        Returns:
            Tuple of (is_valid, rejection_reason)
        """
        # Check max positions limit
        if signal.action == 'BUY' and len(current_positions) >= self.max_positions:
            reason = f"Maximum positions limit reached ({self.max_positions})"
            if self.logger:
                self.logger.warning(f"Trade rejected: {reason}")
            return False, reason

        # Check if position already exists (for the same symbol)
        existing_position = next(
            (p for p in current_positions if p.get('symbol') == signal.symbol),
            None
        )

        if signal.action == 'BUY' and existing_position:
            reason = f"Position already exists for {signal.symbol}"
            if self.logger:
                self.logger.warning(f"Trade rejected: {reason}")
            return False, reason

        # Calculate position value
        position_value = signal.quantity * current_price

        # Check available capital
        if position_value > available_capital:
            reason = f"Insufficient capital (need: {position_value}, available: {available_capital})"
            if self.logger:
                self.logger.warning(f"Trade rejected: {reason}")
            return False, reason

        # Check position size limit
        max_position_value = self.initial_capital * self.max_position_size
        if position_value > max_position_value:
            reason = f"Position size exceeds limit (max: {max_position_value}, attempted: {position_value})"
            if self.logger:
                self.logger.warning(f"Trade rejected: {reason}")
            return False, reason

        # Check daily loss limit
        if self._check_daily_loss_limit():
            reason = f"Daily loss limit reached ({self.max_daily_loss * 100}%)"
            if self.logger:
                self.logger.warning(f"Trade rejected: {reason}")
            return False, reason

        return True, None

    def calculate_position_size(
        self,
        capital: float,
        price: float,
        risk_per_trade: Optional[float] = None,
        volatility: Optional[float] = None
    ) -> int:
        """
        Calculate position size based on sizing method

        Args:
            capital: Available capital
            price: Current price
            risk_per_trade: Risk per trade (optional)
            volatility: Instrument volatility (optional)

        Returns:
            Position size (number of contracts)
        """
        if risk_per_trade is None:
            risk_per_trade = self.default_stop_loss

        if self.position_sizing_method == 'fixed_percentage':
            position_value = capital * self.max_position_size
            quantity = int(position_value / price)

        elif self.position_sizing_method == 'volatility_based':
            if volatility is None:
                volatility = 0.02  # Default 2% volatility

            # Adjust position size based on volatility
            target_risk = capital * risk_per_trade
            position_value = target_risk / volatility
            quantity = int(position_value / price)

        elif self.position_sizing_method == 'kelly':
            # Simplified Kelly Criterion (requires win rate and avg win/loss)
            # For now, use fixed percentage
            position_value = capital * self.max_position_size
            quantity = int(position_value / price)

        else:
            # Default to fixed percentage
            position_value = capital * self.max_position_size
            quantity = int(position_value / price)

        # Ensure at least 1 lot
        return max(1, quantity)

    def calculate_stop_loss(
        self,
        entry_price: float,
        action: str,
        stop_loss_pct: Optional[float] = None
    ) -> float:
        """
        Calculate stop loss price

        Args:
            entry_price: Entry price
            action: BUY or SELL
            stop_loss_pct: Stop loss percentage (optional)

        Returns:
            Stop loss price
        """
        if stop_loss_pct is None:
            stop_loss_pct = self.default_stop_loss

        if action == 'BUY':
            stop_loss = entry_price * (1 - stop_loss_pct)
        else:  # SELL
            stop_loss = entry_price * (1 + stop_loss_pct)

        return round(stop_loss, 2)

    def calculate_target(
        self,
        entry_price: float,
        action: str,
        risk_reward_ratio: float = 2.0
    ) -> float:
        """
        Calculate target price based on risk-reward ratio

        Args:
            entry_price: Entry price
            action: BUY or SELL
            risk_reward_ratio: Risk-reward ratio (default 2:1)

        Returns:
            Target price
        """
        risk = self.default_stop_loss * risk_reward_ratio

        if action == 'BUY':
            target = entry_price * (1 + risk)
        else:  # SELL
            target = entry_price * (1 - risk)

        return round(target, 2)

    def update_daily_pnl(self, pnl: float) -> None:
        """
        Update daily P&L tracking

        Args:
            pnl: Profit/Loss amount
        """
        current_date = datetime.now().date()

        # Reset daily P&L if it's a new day
        if current_date != self.current_date:
            self.daily_pnl = 0.0
            self.current_date = current_date

        self.daily_pnl += pnl

        if self.logger:
            self.logger.info(f"Daily P&L updated: {self.daily_pnl}")

    def _check_daily_loss_limit(self) -> bool:
        """
        Check if daily loss limit has been reached

        Returns:
            True if limit reached, False otherwise
        """
        max_loss = self.initial_capital * self.max_daily_loss
        return self.daily_pnl < -max_loss

    def get_risk_metrics(self) -> Dict[str, Any]:
        """
        Get current risk metrics

        Returns:
            Dictionary of risk metrics
        """
        return {
            'max_portfolio_risk': self.max_portfolio_risk,
            'max_position_size': self.max_position_size,
            'max_daily_loss': self.max_daily_loss,
            'max_positions': self.max_positions,
            'default_stop_loss': self.default_stop_loss,
            'daily_pnl': self.daily_pnl,
            'daily_loss_limit_reached': self._check_daily_loss_limit()
        }

    def reset_daily_metrics(self) -> None:
        """Reset daily metrics (called at start of new day)"""
        self.daily_pnl = 0.0
        self.current_date = datetime.now().date()

        if self.logger:
            self.logger.info("Daily metrics reset")
