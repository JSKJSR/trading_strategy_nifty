"""
Database Models - SQLAlchemy models for trading system
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Trade(Base):
    """Trade execution records"""
    __tablename__ = 'trades'

    id = Column(Integer, primary_key=True)
    order_id = Column(String(100), unique=True, nullable=False)
    symbol = Column(String(50), nullable=False)
    strategy_name = Column(String(100), nullable=False)
    action = Column(String(10), nullable=False)  # BUY, SELL
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    order_type = Column(String(20), nullable=False)  # MARKET, LIMIT
    product_type = Column(String(20), nullable=False)  # MIS, NRML
    status = Column(String(20), nullable=False)  # EXECUTED, REJECTED, PENDING
    timestamp = Column(DateTime, default=datetime.utcnow)
    execution_time = Column(DateTime)
    commission = Column(Float, default=0.0)
    slippage = Column(Float, default=0.0)
    pnl = Column(Float, nullable=True)  # Profit/Loss (for closed positions)
    trade_metadata = Column(Text)  # JSON string for additional data

    def __repr__(self):
        return f"<Trade(symbol={self.symbol}, action={self.action}, qty={self.quantity}, price={self.price})>"


class Position(Base):
    """Current open positions"""
    __tablename__ = 'positions'

    id = Column(Integer, primary_key=True)
    symbol = Column(String(50), unique=True, nullable=False)
    strategy_name = Column(String(100), nullable=False)
    quantity = Column(Integer, nullable=False)
    entry_price = Column(Float, nullable=False)
    current_price = Column(Float, nullable=False)
    unrealized_pnl = Column(Float, nullable=False)
    stop_loss = Column(Float, nullable=True)
    target = Column(Float, nullable=True)
    entry_time = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Position(symbol={self.symbol}, qty={self.quantity}, pnl={self.unrealized_pnl})>"


class Order(Base):
    """Order management records"""
    __tablename__ = 'orders'

    id = Column(Integer, primary_key=True)
    order_id = Column(String(100), unique=True, nullable=False)
    symbol = Column(String(50), nullable=False)
    strategy_name = Column(String(100), nullable=False)
    action = Column(String(10), nullable=False)
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=True)
    order_type = Column(String(20), nullable=False)
    status = Column(String(20), nullable=False)  # PENDING, EXECUTED, REJECTED, CANCELLED
    placed_time = Column(DateTime, default=datetime.utcnow)
    executed_time = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    def __repr__(self):
        return f"<Order(order_id={self.order_id}, symbol={self.symbol}, status={self.status})>"


class StrategyPerformance(Base):
    """Strategy performance metrics"""
    __tablename__ = 'strategy_performance'

    id = Column(Integer, primary_key=True)
    strategy_name = Column(String(100), nullable=False)
    date = Column(DateTime, default=datetime.utcnow)
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    total_pnl = Column(Float, default=0.0)
    win_rate = Column(Float, default=0.0)
    avg_win = Column(Float, default=0.0)
    avg_loss = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    sharpe_ratio = Column(Float, nullable=True)
    total_capital_used = Column(Float, default=0.0)
    roi = Column(Float, default=0.0)  # Return on Investment

    def __repr__(self):
        return f"<StrategyPerformance(strategy={self.strategy_name}, pnl={self.total_pnl}, trades={self.total_trades})>"


class Capital(Base):
    """Capital management records"""
    __tablename__ = 'capital'

    id = Column(Integer, primary_key=True)
    date = Column(DateTime, default=datetime.utcnow)
    total_capital = Column(Float, nullable=False)
    available_capital = Column(Float, nullable=False)
    used_capital = Column(Float, nullable=False)
    reserved_capital = Column(Float, nullable=False)
    realized_pnl = Column(Float, default=0.0)
    unrealized_pnl = Column(Float, default=0.0)

    def __repr__(self):
        return f"<Capital(total={self.total_capital}, available={self.available_capital})>"


class Instrument(Base):
    """Instrument master data"""
    __tablename__ = 'instruments'

    id = Column(Integer, primary_key=True)
    instrument_token = Column(Integer, unique=True, nullable=False, index=True)
    exchange_token = Column(Integer, nullable=True)
    tradingsymbol = Column(String(100), nullable=False, index=True)
    name = Column(String(200), nullable=True)
    last_price = Column(Float, nullable=True)
    expiry = Column(DateTime, nullable=True)
    strike = Column(Float, nullable=True)
    tick_size = Column(Float, nullable=True)
    lot_size = Column(Integer, nullable=True)
    instrument_type = Column(String(20), nullable=True)  # EQ, FUT, CE, PE
    segment = Column(String(20), nullable=True)  # NSE, NFO, BSE, etc.
    exchange = Column(String(20), nullable=False, index=True)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Instrument(token={self.instrument_token}, symbol={self.tradingsymbol})>"


class HistoricalData(Base):
    """Historical OHLCV candle data"""
    __tablename__ = 'historical_data'

    id = Column(Integer, primary_key=True)
    instrument_token = Column(Integer, nullable=False, index=True)
    tradingsymbol = Column(String(100), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    interval = Column(String(20), nullable=False)  # minute, day, etc.
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Integer, nullable=False)
    oi = Column(Integer, nullable=True)  # Open Interest (for F&O)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<HistoricalData(symbol={self.tradingsymbol}, time={self.timestamp}, close={self.close})>"
