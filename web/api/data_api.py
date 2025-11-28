"""
Data Management API Endpoints
"""

from flask import Blueprint, jsonify, request
import sys
import os
import pandas as pd
from datetime import datetime, timedelta
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from trading.database import DatabaseManager
from trading.utils import ConfigLoader

# Data loader import - make it optional
try:
    from trading.data_manager.data_manager import DataManager
    DATA_LOADER_AVAILABLE = True
except ImportError:
    DATA_LOADER_AVAILABLE = False

bp = Blueprint('data', __name__)
logger = logging.getLogger(__name__)


@bp.route('/load', methods=['POST'])
def load_data():
    """
    DEPRECATED - Use /download-full or /download-incremental instead
    """
    return jsonify({
        'success': False,
        'error': 'This endpoint is deprecated. Please use /download-full or /download-incremental'
    }), 410


@bp.route('/download-full', methods=['POST'])
def download_full():
    """
    Download full historical data for selected instruments

    Request body:
    {
        "symbols": ["NSE:NIFTY50-INDEX", "NSE:SENSEX-INDEX"],
        "resolution": "5",
        "start_date": "2025-01-01",
        "end_date": "2025-11-14",
        "storage_path": null  // optional
    }
    """
    try:
        data = request.get_json()

        # Validate required parameters
        symbols = data.get('symbols', [])
        resolution = data.get('resolution', '5')
        start_date_str = data.get('start_date')
        end_date_str = data.get('end_date')
        storage_path = data.get('storage_path')

        if not symbols:
            return jsonify({
                'success': False,
                'error': 'Parameter Missing',
                'message': 'At least one symbol must be selected'
            }), 400

        if not start_date_str or not end_date_str:
            return jsonify({
                'success': False,
                'error': 'Parameter Missing',
                'message': 'start_date and end_date are required'
            }), 400

        # Parse dates
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        except ValueError as e:
            return jsonify({
                'success': False,
                'error': 'Invalid Date Format',
                'message': 'Dates must be in YYYY-MM-DD format'
            }), 400

        logger.info(f"Full download request: {len(symbols)} symbols, resolution={resolution}")

        # Load configuration
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_path = os.path.join(project_root, 'config', 'config.yaml')
        config = ConfigLoader.load_config(config_path)

        # Fix database path
        if config['database']['type'] == 'sqlite':
            db_path = config['database']['sqlite']['path']
            if not os.path.isabs(db_path):
                config['database']['sqlite']['path'] = os.path.join(project_root, db_path)

        # Initialize database manager
        db_manager = DatabaseManager(config)

        # Import service
        from web.services.data_download_service import DataDownloadService

        # Create service instance
        service = DataDownloadService(config, db_manager)

        # Download data
        result = service.download_full_historical(
            symbols=symbols,
            resolution=resolution,
            start_date=start_date,
            end_date=end_date,
            storage_path=storage_path
        )

        return jsonify(result)

    except Exception as e:
        logger.error(f"Full download error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Server Error',
            'message': str(e),
            'error_type': 'server_error'
        }), 500


@bp.route('/download-incremental', methods=['POST'])
def download_incremental():
    """
    Download incremental data (only new data since last timestamp)

    Request body:
    {
        "symbols": ["NSE:NIFTY50-INDEX", "NSE:SENSEX-INDEX"],
        "resolution": "5",
        "storage_path": null  // optional
    }
    """
    try:
        data = request.get_json()

        # Validate required parameters
        symbols = data.get('symbols', [])
        resolution = data.get('resolution', '5')
        storage_path = data.get('storage_path')

        if not symbols:
            return jsonify({
                'success': False,
                'error': 'Parameter Missing',
                'message': 'At least one symbol must be selected'
            }), 400

        logger.info(f"Incremental update request: {len(symbols)} symbols, resolution={resolution}")

        # Load configuration
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_path = os.path.join(project_root, 'config', 'config.yaml')
        config = ConfigLoader.load_config(config_path)

        # Fix database path
        if config['database']['type'] == 'sqlite':
            db_path = config['database']['sqlite']['path']
            if not os.path.isabs(db_path):
                config['database']['sqlite']['path'] = os.path.join(project_root, db_path)

        # Initialize database manager
        db_manager = DatabaseManager(config)

        # Import service
        from web.services.data_download_service import DataDownloadService

        # Create service instance
        service = DataDownloadService(config, db_manager)

        # Download incremental data
        result = service.download_incremental(
            symbols=symbols,
            resolution=resolution,
            storage_path=storage_path
        )

        return jsonify(result)

    except Exception as e:
        logger.error(f"Incremental download error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Server Error',
            'message': str(e),
            'error_type': 'server_error'
        }), 500


@bp.route('/stats', methods=['GET'])
def get_data_stats():
    """Get statistics about available historical data"""
    try:
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        config_path = os.path.join(project_root, 'config', 'config.yaml')

        config = ConfigLoader.load_config(config_path)

        # Fix database path to be absolute
        if config['database']['type'] == 'sqlite':
            db_path = config['database']['sqlite']['path']
            if not os.path.isabs(db_path):
                config['database']['sqlite']['path'] = os.path.join(project_root, db_path)

        db_manager = DatabaseManager(config)

        from trading.database.models import HistoricalData
        session = db_manager.get_session()

        # Get symbols
        symbols = session.query(HistoricalData.tradingsymbol).distinct().all()
        symbols = [s[0] for s in symbols]

        stats = []
        for symbol in symbols:
            for interval in ['5', '15', '60', 'D']:
                count = session.query(HistoricalData).filter(
                    HistoricalData.tradingsymbol == symbol,
                    HistoricalData.interval == interval
                ).count()

                if count > 0:
                    first_record = session.query(HistoricalData).filter(
                        HistoricalData.tradingsymbol == symbol,
                        HistoricalData.interval == interval
                    ).order_by(HistoricalData.timestamp.asc()).first()

                    last_record = session.query(HistoricalData).filter(
                        HistoricalData.tradingsymbol == symbol,
                        HistoricalData.interval == interval
                    ).order_by(HistoricalData.timestamp.desc()).first()

                    stats.append({
                        'symbol': symbol,
                        'interval': interval,
                        'count': count,
                        'start_date': first_record.timestamp.isoformat(),
                        'end_date': last_record.timestamp.isoformat()
                    })

        session.close()

        return jsonify({
            'success': True,
            'stats': stats
        })

    except Exception as e:
        logger.error(f"Stats error: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/symbols', methods=['GET'])
def get_symbols():
    """Get list of available symbols"""
    return jsonify({
        'symbols': [
            {
                'id': 'NSE:NIFTY50-INDEX',
                'name': 'NIFTY 50',
                'exchange': 'NSE',
                'type': 'INDEX'
            },
            {
                'id': 'NSE:BANKNIFTY-INDEX',
                'name': 'BANK NIFTY',
                'exchange': 'NSE',
                'type': 'INDEX'
            }
        ]
    })
