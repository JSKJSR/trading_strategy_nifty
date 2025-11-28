"""
Backtesting API Endpoints
"""

from flask import Blueprint, jsonify, request
import sys
import os
import pandas as pd
from datetime import datetime
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from trading.strategies.custom_5min_strategy import Custom5MinStrategy
from trading.backtester.intraday_backtester import IntradayBacktester
from trading.database import DatabaseManager
from trading.utils import ConfigLoader

bp = Blueprint('backtest', __name__)
logger = logging.getLogger(__name__)


@bp.route('/run', methods=['POST'])
def run_backtest():
    """
    Run backtesting with specified parameters

    Request body:
    {
        "symbol": "NIFTY50-INDEX",
        "interval": "5",
        "start_date": "2025-01-01",
        "end_date": "2025-12-31",
        "quantity": 1,
        "lot_size": 50,
        "max_trades_per_day": 3,
        "max_sl_per_day": 2
    }
    """
    try:
        data = request.get_json()

        # Extract parameters and convert to appropriate types
        symbol = data.get('symbol', 'NIFTY50-INDEX')
        interval = data.get('interval', '5')
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        quantity = int(data.get('quantity', 1))
        lot_size = int(data.get('lot_size', 50))
        max_trades_per_day = int(data.get('max_trades_per_day', 3))
        max_sl_per_day = int(data.get('max_sl_per_day', 2))

        logger.info(f"Starting backtest for {symbol} from {start_date} to {end_date}")

        # Load configuration and data
        # Get path to config file relative to project root
        # web/api/backtest_api.py -> go up 2 levels to reach trading_project/
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_path = os.path.join(project_root, 'config', 'config.yaml')

        config = ConfigLoader.load_config(config_path)

        # Fix database path to be absolute
        if config['database']['type'] == 'sqlite':
            db_path = config['database']['sqlite']['path']
            if not os.path.isabs(db_path):
                config['database']['sqlite']['path'] = os.path.join(project_root, db_path)

        db_manager = DatabaseManager(config)

        # Load historical data
        from trading.database.models import HistoricalData
        session = db_manager.get_session()

        query = session.query(HistoricalData).filter(
            HistoricalData.tradingsymbol == symbol,
            HistoricalData.interval == interval
        )

        if start_date:
            query = query.filter(HistoricalData.timestamp >= start_date)
        if end_date:
            query = query.filter(HistoricalData.timestamp <= end_date)

        data_records = query.order_by(HistoricalData.timestamp).all()

        if not data_records:
            session.close()
            return jsonify({
                'error': 'No data found for the specified parameters'
            }), 404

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

        session.close()

        logger.info(f"Loaded {len(df)} candles")

        # Initialize strategy and backtester
        strategy = Custom5MinStrategy(params={'symbol': symbol})
        backtester = IntradayBacktester(quantity=quantity, lot_size=lot_size)

        # Run backtest
        result = backtester.run(strategy, df)
        summary = result.summary()

        # Get trades data
        trades_data = []
        for trade in result.trades:
            trades_data.append({
                'trade_id': trade.trade_id,
                'date': trade.date,
                'direction': trade.direction,
                'entry_price': trade.entry_price,
                'exit_price': trade.exit_price,
                'entry_time': trade.entry_time.isoformat() if trade.entry_time else None,
                'exit_time': trade.exit_time.isoformat() if trade.exit_time else None,
                'pnl': trade.pnl,
                'pnl_points': trade.points,  # Note: attribute is 'points' not 'pnl_points'
                'exit_reason': trade.exit_reason,
                'entry_candle_number': trade.entry_candle_number,
                'exit_candle_number': trade.exit_candle_number,
                'reference_candle_number': trade.reference_candle_number,
                'open_price': trade.open_price,
                'strike_price': trade.strike_price
            })

        # Get daily summaries
        daily_summaries = []
        for day_summary in result.day_summaries:
            daily_summaries.append({
                'date': day_summary['date'],
                'total_candles': day_summary['total_candles'],
                'reference_candle_number': day_summary['reference_candle_number'],
                'trades_count': day_summary['trades_count'],
                'reason': day_summary['reason']
            })

        logger.info(f"Backtest completed: {summary['total_trades']} trades, P&L: ₹{summary['total_pnl']:,.2f}")

        return jsonify({
            'success': True,
            'summary': summary,
            'trades': trades_data,
            'daily_summaries': daily_summaries,
            'parameters': {
                'symbol': symbol,
                'interval': interval,
                'start_date': start_date,
                'end_date': end_date,
                'quantity': quantity,
                'lot_size': lot_size,
                'max_trades_per_day': max_trades_per_day,
                'max_sl_per_day': max_sl_per_day,
                'total_candles': len(df),
                'date_range': f"{df.index[0].date()} to {df.index[-1].date()}",
                'trading_days': len(pd.unique(df.index.date))
            }
        })

    except Exception as e:
        logger.error(f"Backtest error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/status', methods=['GET'])
def get_backtest_status():
    """Get current backtest status"""
    return jsonify({
        'status': 'ready',
        'timestamp': datetime.now().isoformat()
    })


@bp.route('/strategies', methods=['GET'])
def get_strategies():
    """Get available trading strategies"""
    return jsonify({
        'strategies': [
            {
                'id': 'custom_5min',
                'name': 'Custom 5-Minute Intraday Strategy',
                'description': 'Mathematical reference candle-based strategy with single-digit calculation',
                'interval': '5',
                'type': 'intraday'
            }
        ]
    })
