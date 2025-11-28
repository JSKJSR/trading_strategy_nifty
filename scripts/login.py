#!/usr/bin/env python3
"""
Zerodha Kite Connect Login Script

This script helps you authenticate with Zerodha and save your access token.

Usage:
    python login.py

The script will:
1. Open Zerodha login page in your browser
2. Prompt you to login and authorize
3. Ask you to paste the request_token from the redirect URL
4. Generate and save the access_token to config/config.yaml

Note: Access tokens expire at 6:00 AM IST every day, so you'll need to
      run this script daily before trading.
"""

import sys
import os

# Add project root directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.auth_helper import interactive_login


def main():
    """Main login function"""
    print("\n" + "="*70)
    print(" "*15 + "Zerodha Kite Connect - Login Script")
    print("="*70)
    print("\nThis script will help you authenticate with Zerodha Kite Connect.")
    print("\nIMPORTANT:")
    print("- Make sure you have updated your API key and secret in config/config.yaml")
    print("- Access tokens expire at 6:00 AM IST daily")
    print("- You need to run this script every day before trading")
    print("\n" + "="*70 + "\n")

    # Check if user wants to continue
    response = input("Ready to login? (yes/no): ").strip().lower()

    if response not in ['yes', 'y']:
        print("\nLogin cancelled.")
        return

    # Run interactive login
    access_token = interactive_login()

    if access_token:
        print("\n" + "="*70)
        print("SUCCESS! You are now authenticated.")
        print("="*70)
        print("\nYour access token has been saved to config/config.yaml")
        print("\nYou can now run your trading strategies:")
        print("  - Backtesting: python examples/run_backtest.py")
        print("  - Live trading: python examples/run_live_trader.py")
        print("\n" + "="*70 + "\n")
    else:
        print("\n" + "="*70)
        print("LOGIN FAILED")
        print("="*70)
        print("\nPlease check:")
        print("1. Your API key and secret in config/config.yaml are correct")
        print("2. You copied the request_token correctly")
        print("3. The request_token hasn't expired (valid for only a few minutes)")
        print("\nTry running the script again.")
        print("="*70 + "\n")


if __name__ == "__main__":
    main()
