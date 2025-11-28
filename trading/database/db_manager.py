"""
Database Manager - Handles database connections and operations
"""

from sqlalchemy import create_engine, and_, desc
from sqlalchemy.orm import sessionmaker, Session
from typing import Dict, Any, Optional, List
from datetime import datetime
import os

from .models import Base, Trade, Position, Order, StrategyPerformance, Capital, Instrument, HistoricalData


class DatabaseManager:
    """Manages database connections and operations"""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize database manager

        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.engine = None
        self.SessionLocal = None
        self._initialize_engine()

    def _initialize_engine(self) -> None:
        """Initialize database engine based on configuration"""
        db_config = self.config.get('database', {})
        db_type = db_config.get('type', 'sqlite')

        if db_type == 'sqlite':
            db_path = db_config.get('sqlite', {}).get('path', 'data/trading.db')

            # Create data directory if it doesn't exist
            db_dir = os.path.dirname(db_path)
            if db_dir and not os.path.exists(db_dir):
                os.makedirs(db_dir)

            connection_string = f"sqlite:///{db_path}"

        elif db_type == 'postgresql':
            pg_config = db_config.get('postgresql', {})
            host = pg_config.get('host', 'localhost')
            port = pg_config.get('port', 5432)
            database = pg_config.get('database', 'trading_db')
            user = pg_config.get('user', 'postgres')
            password = pg_config.get('password', '')

            connection_string = f"postgresql://{user}:{password}@{host}:{port}/{database}"

        else:
            raise ValueError(f"Unsupported database type: {db_type}")

        self.engine = create_engine(
            connection_string,
            echo=False,  # Set to True for SQL debugging
            pool_pre_ping=True
        )

        self.SessionLocal = sessionmaker(bind=self.engine)

    def create_tables(self) -> None:
        """Create all database tables"""
        Base.metadata.create_all(bind=self.engine)

    def drop_tables(self) -> None:
        """Drop all database tables (use with caution!)"""
        Base.metadata.drop_all(bind=self.engine)

    def get_session(self) -> Session:
        """
        Get database session

        Returns:
            SQLAlchemy session
        """
        return self.SessionLocal()

    def close(self) -> None:
        """Close database connection"""
        if self.engine:
            self.engine.dispose()

    # Trade operations
    def add_trade(self, session: Session, trade_data: Dict[str, Any]) -> Trade:
        """Add new trade record"""
        trade = Trade(**trade_data)
        session.add(trade)
        session.commit()
        return trade

    def get_trades_by_strategy(
        self,
        session: Session,
        strategy_name: str,
        limit: Optional[int] = None
    ) -> list:
        """Get trades for a specific strategy"""
        query = session.query(Trade).filter(Trade.strategy_name == strategy_name)
        if limit:
            query = query.limit(limit)
        return query.all()

    # Position operations
    def update_position(
        self,
        session: Session,
        symbol: str,
        position_data: Dict[str, Any]
    ) -> Position:
        """Update or create position"""
        position = session.query(Position).filter(Position.symbol == symbol).first()

        if position:
            for key, value in position_data.items():
                setattr(position, key, value)
        else:
            position = Position(symbol=symbol, **position_data)
            session.add(position)

        session.commit()
        return position

    def get_all_positions(self, session: Session) -> list:
        """Get all open positions"""
        return session.query(Position).all()

    def delete_position(self, session: Session, symbol: str) -> None:
        """Delete position (when closed)"""
        session.query(Position).filter(Position.symbol == symbol).delete()
        session.commit()

    # Order operations
    def add_order(self, session: Session, order_data: Dict[str, Any]) -> Order:
        """Add new order record"""
        order = Order(**order_data)
        session.add(order)
        session.commit()
        return order

    def update_order_status(
        self,
        session: Session,
        order_id: str,
        status: str,
        executed_time: Optional[Any] = None,
        rejection_reason: Optional[str] = None
    ) -> None:
        """Update order status"""
        order = session.query(Order).filter(Order.order_id == order_id).first()
        if order:
            order.status = status
            if executed_time:
                order.executed_time = executed_time
            if rejection_reason:
                order.rejection_reason = rejection_reason
            session.commit()

    # Performance tracking
    def update_strategy_performance(
        self,
        session: Session,
        strategy_name: str,
        performance_data: Dict[str, Any]
    ) -> StrategyPerformance:
        """Update strategy performance metrics"""
        perf = StrategyPerformance(strategy_name=strategy_name, **performance_data)
        session.add(perf)
        session.commit()
        return perf

    def get_strategy_performance(
        self,
        session: Session,
        strategy_name: str
    ) -> list:
        """Get performance history for strategy"""
        return session.query(StrategyPerformance).filter(
            StrategyPerformance.strategy_name == strategy_name
        ).all()

    # Instrument operations
    def save_instruments(self, session: Session, instruments: List[Dict[str, Any]]) -> int:
        """
        Save or update instruments in bulk

        Args:
            session: Database session
            instruments: List of instrument dictionaries

        Returns:
            Number of instruments saved
        """
        count = 0
        for inst_data in instruments:
            # Check if instrument exists
            existing = session.query(Instrument).filter(
                Instrument.instrument_token == inst_data['instrument_token']
            ).first()

            if existing:
                # Update existing
                for key, value in inst_data.items():
                    setattr(existing, key, value)
            else:
                # Create new
                instrument = Instrument(**inst_data)
                session.add(instrument)

            count += 1

        session.commit()
        return count

    def get_instrument_by_token(self, session: Session, instrument_token: int) -> Optional[Instrument]:
        """Get instrument by token"""
        return session.query(Instrument).filter(
            Instrument.instrument_token == instrument_token
        ).first()

    def get_instrument_by_symbol(self, session: Session, symbol: str) -> Optional[Instrument]:
        """Get instrument by trading symbol"""
        return session.query(Instrument).filter(
            Instrument.tradingsymbol == symbol
        ).first()

    def search_instruments_db(
        self,
        session: Session,
        query: str,
        exchange: Optional[str] = None
    ) -> List[Instrument]:
        """Search instruments in database"""
        filters = [Instrument.tradingsymbol.ilike(f'%{query}%')]

        if exchange:
            filters.append(Instrument.exchange == exchange)

        return session.query(Instrument).filter(and_(*filters)).all()

    # Historical data operations
    def save_historical_data_bulk(
        self,
        session: Session,
        historical_data: List[Dict[str, Any]]
    ) -> int:
        """
        Save historical data in bulk (batch insert for performance)

        Args:
            session: Database session
            historical_data: List of candle dictionaries

        Returns:
            Number of candles saved
        """
        if not historical_data:
            return 0

        # Use bulk insert for better performance
        session.bulk_insert_mappings(HistoricalData, historical_data)
        session.commit()

        return len(historical_data)

    def get_historical_data(
        self,
        session: Session,
        instrument_token: int,
        interval: str,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None
    ) -> List[HistoricalData]:
        """
        Retrieve historical data from database

        Args:
            session: Database session
            instrument_token: Instrument token
            interval: Candle interval
            from_date: Start date (optional)
            to_date: End date (optional)

        Returns:
            List of HistoricalData objects
        """
        query = session.query(HistoricalData).filter(
            and_(
                HistoricalData.instrument_token == instrument_token,
                HistoricalData.interval == interval
            )
        )

        if from_date:
            query = query.filter(HistoricalData.timestamp >= from_date)

        if to_date:
            query = query.filter(HistoricalData.timestamp <= to_date)

        return query.order_by(HistoricalData.timestamp).all()

    def check_historical_data_exists(
        self,
        session: Session,
        instrument_token: int,
        interval: str,
        from_date: datetime,
        to_date: datetime
    ) -> bool:
        """
        Check if historical data exists for given parameters

        Args:
            session: Database session
            instrument_token: Instrument token
            interval: Candle interval
            from_date: Start date
            to_date: End date

        Returns:
            True if data exists, False otherwise
        """
        count = session.query(HistoricalData).filter(
            and_(
                HistoricalData.instrument_token == instrument_token,
                HistoricalData.interval == interval,
                HistoricalData.timestamp >= from_date,
                HistoricalData.timestamp <= to_date
            )
        ).count()

        return count > 0

    def delete_historical_data(
        self,
        session: Session,
        instrument_token: int,
        interval: Optional[str] = None
    ) -> int:
        """
        Delete historical data for instrument

        Args:
            session: Database session
            instrument_token: Instrument token
            interval: Optional interval filter

        Returns:
            Number of records deleted
        """
        query = session.query(HistoricalData).filter(
            HistoricalData.instrument_token == instrument_token
        )

        if interval:
            query = query.filter(HistoricalData.interval == interval)

        count = query.count()
        query.delete()
        session.commit()

        return count
