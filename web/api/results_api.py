"""
Results and Analytics API Endpoints
"""

from flask import Blueprint, jsonify, request
import sys
import os
import pandas as pd
from datetime import datetime
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from trading.database import DatabaseManager
from trading.utils import ConfigLoader

bp = Blueprint('results', __name__)
logger = logging.getLogger(__name__)


@bp.route('/performance', methods=['GET'])
def get_performance_metrics():
    """
    Get performance metrics for backtesting results
    Query params: symbol, start_date, end_date
    """
    try:
        # This would typically load saved backtest results
        # For now, return a sample structure
        return jsonify({
            'success': True,
            'metrics': {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'total_pnl': 0,
                'avg_pnl': 0,
                'profit_factor': 0,
                'max_drawdown': 0,
                'sharpe_ratio': 0
            }
        })

    except Exception as e:
        logger.error(f"Performance metrics error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/equity-curve', methods=['POST'])
def get_equity_curve():
    """
    Generate equity curve data from trades

    Request body:
    {
        "trades": [array of trade objects]
    }
    """
    try:
        data = request.get_json()
        trades = data.get('trades', [])

        if not trades:
            return jsonify({
                'success': True,
                'equity_curve': []
            })

        # Sort trades by exit time
        sorted_trades = sorted(trades, key=lambda x: x.get('exit_time', ''))

        equity_curve = []
        cumulative_pnl = 0

        for trade in sorted_trades:
            cumulative_pnl += trade.get('pnl', 0)
            equity_curve.append({
                'date': trade.get('exit_time'),
                'cumulative_pnl': cumulative_pnl,
                'trade_id': trade.get('trade_id')
            })

        return jsonify({
            'success': True,
            'equity_curve': equity_curve
        })

    except Exception as e:
        logger.error(f"Equity curve error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/trades-by-day', methods=['POST'])
def get_trades_by_day():
    """
    Aggregate trades by day

    Request body:
    {
        "trades": [array of trade objects]
    }
    """
    try:
        data = request.get_json()
        trades = data.get('trades', [])

        if not trades:
            return jsonify({
                'success': True,
                'daily_data': []
            })

        # Group trades by date
        daily_trades = {}
        for trade in trades:
            date = trade.get('date')
            if date not in daily_trades:
                daily_trades[date] = {
                    'date': date,
                    'trades_count': 0,
                    'pnl': 0,
                    'wins': 0,
                    'losses': 0
                }

            daily_trades[date]['trades_count'] += 1
            daily_trades[date]['pnl'] += trade.get('pnl', 0)

            if trade.get('pnl', 0) > 0:
                daily_trades[date]['wins'] += 1
            else:
                daily_trades[date]['losses'] += 1

        # Convert to list and sort by date
        daily_data = list(daily_trades.values())
        daily_data.sort(key=lambda x: x['date'])

        return jsonify({
            'success': True,
            'daily_data': daily_data
        })

    except Exception as e:
        logger.error(f"Trades by day error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
