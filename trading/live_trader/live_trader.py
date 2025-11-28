"""
Live Trader - Executes strategies in real-time (paper or live mode)
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, time
import time as time_module
from threading import Thread, Event


class LiveTrader:
    """
    Live trading execution engine

    Uses dependency injection - all dependencies passed through constructor
    """

    def __init__(
        self,
        config: Dict[str, Any],
        data_manager: Any,
        risk_manager: Any,
        db_manager: Any,
        logger=None
    ):
        """
        Initialize Live Trader

        Args:
            config: Configuration dictionary
            data_manager: Data manager instance (injected)
            risk_manager: Risk manager instance (injected)
            db_manager: Database manager instance (injected)
            logger: Logger instance (injected)
        """
        self.config = config
        self.data_manager = data_manager
        self.risk_manager = risk_manager
        self.db_manager = db_manager
        self.logger = logger

        # Load trading configuration
        trading_config = config.get('trading', {})
        self.mode = trading_config.get('mode', 'paper')
        self.order_type = trading_config.get('order_type', 'MARKET')
        self.product_type = trading_config.get('product_type', 'MIS')

        # Market hours
        market_hours = trading_config.get('market_hours', {})
        self.market_start = self._parse_time(market_hours.get('start', '09:15'))
        self.market_end = self._parse_time(market_hours.get('end', '15:30'))

        # Trading state
        self.strategies = []
        self.positions = {}
        self.orders = {}
        self.is_running = False
        self.stop_event = Event()

        # Capital tracking
        capital_config = config.get('capital', {})
        self.initial_capital = capital_config.get('initial_capital', 100000)
        self.available_capital = self.initial_capital

    def _parse_time(self, time_str: str) -> time:
        """Parse time string to time object"""
        hour, minute = map(int, time_str.split(':'))
        return time(hour, minute)

    def add_strategy(self, strategy: Any) -> None:
        """
        Add strategy to trader

        Args:
            strategy: Strategy instance
        """
        self.strategies.append(strategy)
        strategy.activate()

        if self.logger:
            self.logger.info(f"Strategy added: {strategy.name}")

    def remove_strategy(self, strategy_name: str) -> None:
        """
        Remove strategy from trader

        Args:
            strategy_name: Name of strategy to remove
        """
        self.strategies = [s for s in self.strategies if s.name != strategy_name]

        if self.logger:
            self.logger.info(f"Strategy removed: {strategy_name}")

    def start(self) -> None:
        """Start live trading"""
        if self.is_running:
            if self.logger:
                self.logger.warning("Trader is already running")
            return

        self.is_running = True
        self.stop_event.clear()

        if self.logger:
            self.logger.info(f"Starting live trader in {self.mode} mode")

        # Start trading loop in separate thread
        trading_thread = Thread(target=self._trading_loop)
        trading_thread.start()

    def stop(self) -> None:
        """Stop live trading"""
        if self.logger:
            self.logger.info("Stopping live trader")

        self.is_running = False
        self.stop_event.set()

    def _trading_loop(self) -> None:
        """Main trading loop"""
        while self.is_running:
            try:
                # Check if market is open
                if not self._is_market_open():
                    if self.logger:
                        self.logger.debug("Market is closed, waiting...")
                    time_module.sleep(60)  # Check every minute
                    continue

                # Process each strategy
                for strategy in self.strategies:
                    if not strategy.is_active:
                        continue

                    self._process_strategy(strategy)

                # Update positions
                self._update_positions()

                # Check stop losses and targets
                self._check_exits()

                # Sleep before next iteration
                time_module.sleep(5)  # Check every 5 seconds

            except Exception as e:
                if self.logger:
                    self.logger.error(f"Error in trading loop: {e}", exc_info=True)
                time_module.sleep(5)

        if self.logger:
            self.logger.info("Trading loop stopped")

    def _is_market_open(self) -> bool:
        """Check if market is currently open"""
        now = datetime.now().time()
        return self.market_start <= now <= self.market_end

    def _process_strategy(self, strategy: Any) -> None:
        """
        Process strategy signals

        Args:
            strategy: Strategy instance
        """
        try:
            # Get current market data for strategy symbols
            # (In real implementation, would fetch actual data)
            data = None  # Placeholder

            # Generate signals
            signals = strategy.generate_signals(data)

            # Process each signal
            for signal in signals:
                self._process_signal(signal, strategy)

        except Exception as e:
            if self.logger:
                self.logger.error(
                    f"Error processing strategy {strategy.name}: {e}",
                    exc_info=True
                )

    def _process_signal(self, signal: Any, strategy: Any) -> None:
        """
        Process trading signal

        Args:
            signal: Trading signal
            strategy: Strategy that generated signal
        """
        # Get current price
        ltp = self.data_manager.get_ltp([signal.symbol])
        current_price = ltp.get(signal.symbol, {}).get('last_price', 0)

        if not current_price:
            if self.logger:
                self.logger.warning(f"Could not get price for {signal.symbol}")
            return

        # Get current positions list
        current_positions = [
            {'symbol': k, 'quantity': v['quantity']}
            for k, v in self.positions.items()
        ]

        # Validate with risk manager
        is_valid, rejection_reason = self.risk_manager.validate_trade(
            signal=signal,
            current_positions=current_positions,
            available_capital=self.available_capital,
            current_price=current_price
        )

        if not is_valid:
            if self.logger:
                self.logger.warning(
                    f"Trade rejected for {signal.symbol}: {rejection_reason}"
                )
            return

        # Calculate position size
        quantity = self.risk_manager.calculate_position_size(
            capital=self.available_capital,
            price=current_price
        )

        # Place order
        self._place_order(
            symbol=signal.symbol,
            action=signal.action,
            quantity=quantity,
            price=current_price,
            strategy_name=strategy.name
        )

    def _place_order(
        self,
        symbol: str,
        action: str,
        quantity: int,
        price: float,
        strategy_name: str
    ) -> None:
        """
        Place order

        Args:
            symbol: Trading symbol
            action: BUY or SELL
            quantity: Order quantity
            price: Order price
            strategy_name: Strategy name
        """
        if self.mode == 'paper':
            # Paper trading - simulate order execution
            order_id = f"PAPER_{datetime.now().timestamp()}"

            # Simulate execution
            self._on_order_executed(
                order_id=order_id,
                symbol=symbol,
                action=action,
                quantity=quantity,
                price=price,
                strategy_name=strategy_name
            )

        elif self.mode == 'live':
            # Live trading - place actual order through Zerodha
            try:
                order_id = self.data_manager.kite.place_order(
                    variety=self.data_manager.kite.VARIETY_REGULAR,
                    exchange=self.data_manager.kite.EXCHANGE_NFO,
                    tradingsymbol=symbol,
                    transaction_type=self.data_manager.kite.TRANSACTION_TYPE_BUY if action == 'BUY' else self.data_manager.kite.TRANSACTION_TYPE_SELL,
                    quantity=quantity,
                    product=self.product_type,
                    order_type=self.order_type
                )

                if self.logger:
                    self.logger.info(f"Order placed: {order_id}")

                # Store order
                self.orders[order_id] = {
                    'symbol': symbol,
                    'action': action,
                    'quantity': quantity,
                    'price': price,
                    'strategy_name': strategy_name,
                    'status': 'PENDING'
                }

            except Exception as e:
                if self.logger:
                    self.logger.error(f"Error placing order: {e}", exc_info=True)

    def _on_order_executed(
        self,
        order_id: str,
        symbol: str,
        action: str,
        quantity: int,
        price: float,
        strategy_name: str
    ) -> None:
        """
        Handle order execution

        Args:
            order_id: Order ID
            symbol: Trading symbol
            action: BUY or SELL
            quantity: Executed quantity
            price: Execution price
            strategy_name: Strategy name
        """
        # Update positions
        if action == 'BUY':
            self.positions[symbol] = {
                'quantity': quantity,
                'entry_price': price,
                'strategy_name': strategy_name,
                'entry_time': datetime.now()
            }
            self.available_capital -= (quantity * price)

        elif action == 'SELL' and symbol in self.positions:
            position = self.positions[symbol]
            pnl = (price - position['entry_price']) * position['quantity']

            self.available_capital += (quantity * price)
            del self.positions[symbol]

            # Update risk manager
            self.risk_manager.update_daily_pnl(pnl)

            if self.logger:
                self.logger.info(f"Position closed: {symbol}, P&L: {pnl:.2f}")

        # Save to database
        session = self.db_manager.get_session()
        try:
            self.db_manager.add_trade(session, {
                'order_id': order_id,
                'symbol': symbol,
                'strategy_name': strategy_name,
                'action': action,
                'quantity': quantity,
                'price': price,
                'order_type': self.order_type,
                'product_type': self.product_type,
                'status': 'EXECUTED',
                'execution_time': datetime.now()
            })
        finally:
            session.close()

    def _update_positions(self) -> None:
        """Update current positions with latest prices"""
        if not self.positions:
            return

        symbols = list(self.positions.keys())
        ltps = self.data_manager.get_ltp(symbols)

        for symbol, ltp_data in ltps.items():
            if symbol in self.positions:
                current_price = ltp_data.get('last_price', 0)
                position = self.positions[symbol]
                position['current_price'] = current_price
                position['unrealized_pnl'] = (
                    (current_price - position['entry_price']) * position['quantity']
                )

    def _check_exits(self) -> None:
        """Check stop losses and targets for open positions"""
        # Placeholder for stop loss and target checking logic
        pass

    def get_status(self) -> Dict[str, Any]:
        """
        Get current trader status

        Returns:
            Dictionary with trader status
        """
        return {
            'is_running': self.is_running,
            'mode': self.mode,
            'strategies': [s.name for s in self.strategies],
            'positions': self.positions,
            'available_capital': self.available_capital,
            'market_open': self._is_market_open()
        }
