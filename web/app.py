"""
Enterprise Trading Backtesting Web Application
Backend API Server using Flask
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import sys
import os
from datetime import datetime
import logging

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from web.api import backtest_api, data_api, results_api, auth_api

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__,
            static_folder='static',
            static_url_path='')
CORS(app)  # Enable CORS for all routes

# Register API blueprints
app.register_blueprint(backtest_api.bp, url_prefix='/api/backtest')
app.register_blueprint(data_api.bp, url_prefix='/api/data')
app.register_blueprint(results_api.bp, url_prefix='/api/results')
app.register_blueprint(auth_api.bp, url_prefix='/api/auth')


@app.route('/')
def index():
    """Serve the main application page"""
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    print("\n" + "="*80)
    print("🚀 Trading Backtesting Web Application Starting...")
    print("="*80)
    print(f"\n📊 Dashboard: http://localhost:5001")
    print(f"🔧 API Health: http://localhost:5001/health")
    print(f"📡 API Docs: http://localhost:5001/api/docs")
    print("\n" + "="*80 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5001)
