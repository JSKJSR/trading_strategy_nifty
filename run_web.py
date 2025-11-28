#!/usr/bin/env python3
"""
Trading Backtesting Platform - Web Application Entry Point
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import and run the Flask app
from web.app import app

if __name__ == '__main__':
    print("\n" + "="*80)
    print("🚀 Trading Backtesting Web Application Starting...")
    print("="*80)
    print(f"\n📊 Dashboard: http://localhost:5001")
    print(f"🔧 API Health: http://localhost:5001/health")
    print(f"📡 API Docs: http://localhost:5001/api/docs")
    print("\n" + "="*80 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5001)
