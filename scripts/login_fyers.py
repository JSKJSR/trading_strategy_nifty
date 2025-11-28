#!/usr/bin/env python3
"""
Fyers API v3 Login Script

This script helps you authenticate with Fyers and save your access token.

Usage:
    python login_fyers.py

The script will:
1. Open Fyers login page in your browser
2. Prompt you to login and authorize
3. Ask you to paste the auth_code from the redirect URL
4. Generate and save the access_token to config/config.yaml

Note: Fyers access tokens are valid for the entire day.
"""

import sys
import os

# Add project root directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.fyers_auth_helper import interactive_fyers_login


def main():
    """Main login function"""
    print("\n" + "="*70)
    print(" "*18 + "Fyers API v3 - Login Script")
    print("="*70)
    print("\nThis script will help you authenticate with Fyers API v3.")
    print("\nIMPORTANT:")
    print("- Make sure you have created an APP on Fyers API Dashboard")
    print("  Visit: https://myapi.fyers.in/dashboard/")
    print("- Update your client_id and secret_key in config/config.yaml")
    print("- The redirect_uri must match the one in your dashboard settings")
    print("- Access tokens are valid for the entire day")
    print("\n" + "="*70 + "\n")

    # Check if user wants to continue
    response = input("Ready to login? (yes/no): ").strip().lower()

    if response not in ['yes', 'y']:
        print("\nLogin cancelled.")
        return

    # Run interactive login
    access_token = interactive_fyers_login()

    if access_token:
        print("\n" + "="*70)
        print("SUCCESS! You are now authenticated with Fyers.")
        print("="*70)
        print("\nYour access token has been saved to config/config.yaml")
        print("\nYou can now:")
        print("  - Download historical data for NIFTY 50")
        print("  - Fetch real-time market data")
        print("  - Place orders (if enabled)")
        print("\nExample:")
        print("  python download_fyers_data.py --symbol NSE:NIFTY50-INDEX")
        print("\n" + "="*70 + "\n")
    else:
        print("\n" + "="*70)
        print("LOGIN FAILED")
        print("="*70)
        print("\nPlease check:")
        print("1. Your client_id and secret_key in config/config.yaml are correct")
        print("2. You have created an APP on Fyers dashboard")
        print("3. The redirect_uri matches your dashboard settings")
        print("4. You copied the auth_code correctly")
        print("5. The auth_code hasn't expired (valid for only a few minutes)")
        print("\nTry running the script again.")
        print("="*70 + "\n")


if __name__ == "__main__":
    main()
