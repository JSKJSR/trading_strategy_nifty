#!/usr/bin/env python3
"""
Fyers Token Refresh Script

This script helps you refresh your Fyers access token using OAuth2 flow.

Steps:
1. Opens browser to Fyers login page
2. You login and authorize the app
3. Copy the authorization code from redirect URL
4. Script exchanges code for access token
5. Updates config.yaml automatically
"""

import sys
import os
import webbrowser
import yaml
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fyers_apiv3 import fyersModel


def load_config():
    """Load configuration file"""
    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'config.yaml')
    with open(config_path, 'r') as f:
        return yaml.safe_load(f), config_path


def save_config(config, config_path):
    """Save updated configuration"""
    with open(config_path, 'w') as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)


def main():
    print("\n" + "="*80)
    print("FYERS ACCESS TOKEN REFRESH")
    print("="*80 + "\n")

    # Load config
    config, config_path = load_config()
    fyers_config = config.get('fyers', {})

    client_id = fyers_config.get('client_id')
    secret_key = fyers_config.get('secret_key')
    redirect_uri = fyers_config.get('redirect_uri')

    if not client_id or not secret_key:
        print("❌ Error: Fyers credentials not found in config.yaml")
        print("   Please add client_id and secret_key under fyers section")
        sys.exit(1)

    print(f"Client ID: {client_id}")
    print(f"Redirect URI: {redirect_uri}")
    print()

    # Step 1: Generate authorization URL
    session = fyersModel.SessionModel(
        client_id=client_id,
        secret_key=secret_key,
        redirect_uri=redirect_uri,
        response_type='code',
        grant_type='authorization_code'
    )

    auth_url = session.generate_authcode()

    print("STEP 1: Authorize Application")
    print("-" * 80)
    print("Opening browser to Fyers login page...")
    print()
    print("🌐 Authorization URL:")
    print(auth_url)
    print()

    # Open browser
    try:
        webbrowser.open(auth_url)
        print("✓ Browser opened")
    except:
        print("⚠️  Could not open browser automatically")
        print("   Please copy the URL above and paste it in your browser")

    print()
    print("Instructions:")
    print("1. Login to Fyers in the browser")
    print("2. Authorize the application")
    print("3. You will be redirected to a URL like:")
    print("   https://trade.fyers.in/api-login/redirect-uri/index.html?auth_code=XXXXX&state=...")
    print("4. Copy the 'auth_code' parameter from the URL")
    print()

    # Step 2: Get authorization code from user
    auth_code = input("Enter the authorization code from redirect URL: ").strip()

    if not auth_code:
        print("❌ Error: No authorization code provided")
        sys.exit(1)

    print()
    print("STEP 2: Generating Access Token")
    print("-" * 80)

    # Step 3: Exchange code for access token
    try:
        session.set_token(auth_code)
        response = session.generate_token()

        if 'access_token' in response:
            access_token = response['access_token']

            print("✓ Access token generated successfully!")
            print()
            print(f"New Access Token: {access_token[:50]}...")
            print()

            # Step 4: Update config
            print("STEP 3: Updating Configuration")
            print("-" * 80)

            config['fyers']['access_token'] = access_token
            save_config(config, config_path)

            print(f"✓ Config updated: {config_path}")
            print()

            # Step 5: Verify token
            print("STEP 4: Verifying Token")
            print("-" * 80)

            fyers = fyersModel.FyersModel(
                client_id=client_id,
                is_async=False,
                token=access_token,
                log_path=""
            )

            profile = fyers.get_profile()

            if profile.get('s') == 'ok':
                user_data = profile.get('data', {})
                print(f"✓ Token verified successfully!")
                print(f"  User: {user_data.get('name', 'N/A')}")
                print(f"  Email: {user_data.get('email_id', 'N/A')}")
                print(f"  Fyers ID: {user_data.get('fy_id', 'N/A')}")
                print()
                print("="*80)
                print("✅ SUCCESS! Token refresh completed")
                print("="*80)
                print()
                print("You can now use the download script to fetch historical data:")
                print("  python scripts/download_fyers_data.py --symbol NSE:NIFTY50-INDEX --from 2025-01-01 --to 2025-11-11 --resolution 5")
                print()
            else:
                print("⚠️  Warning: Could not verify token")
                print(f"   Response: {profile}")
                print()
                print("Token saved to config, but verification failed.")
                print("You may need to check if the token is valid.")

        else:
            print("❌ Error generating token")
            print(f"Response: {response}")
            sys.exit(1)

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(0)
