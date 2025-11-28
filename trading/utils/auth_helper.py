"""
Authentication Helper - Handles Zerodha Kite Connect authentication flow
"""

import hashlib
import webbrowser
from typing import Dict, Any, Optional
import yaml


class ZerodhaAuthHelper:
    """
    Helper class for Zerodha Kite Connect authentication

    Authentication Flow:
    1. Generate login URL and redirect user to Zerodha login
    2. User logs in and authorizes the app
    3. Zerodha redirects back with request_token
    4. Exchange request_token for access_token
    5. Save access_token for future use
    """

    def __init__(self, api_key: str, api_secret: str, redirect_url: str = "http://localhost"):
        """
        Initialize authentication helper

        Args:
            api_key: Zerodha API key
            api_secret: Zerodha API secret
            redirect_url: Redirect URL (must match the one registered on Kite Connect)
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.redirect_url = redirect_url
        self.login_url = "https://kite.zerodha.com/connect/login"
        self.session_url = "https://api.kite.trade/session/token"

    def get_login_url(self) -> str:
        """
        Generate Kite Connect login URL

        Returns:
            Login URL to redirect user to
        """
        login_url = f"{self.login_url}?v=3&api_key={self.api_key}"
        return login_url

    def open_login_page(self) -> str:
        """
        Open login page in default browser and return the URL

        Returns:
            Login URL
        """
        url = self.get_login_url()
        print(f"\nOpening Zerodha login page in browser...")
        print(f"Login URL: {url}")
        print("\nSteps:")
        print("1. Login with your Zerodha credentials")
        print("2. Authorize the app")
        print("3. Copy the 'request_token' from the redirect URL")
        print("\nThe redirect URL will look like:")
        print(f"{self.redirect_url}?request_token=XXXXX&action=login&status=success")
        print("\nCopy the request_token value (the XXXXX part)\n")

        webbrowser.open(url)
        return url

    def generate_checksum(self, request_token: str) -> str:
        """
        Generate SHA-256 checksum for session token generation

        Checksum formula: SHA-256(api_key + request_token + api_secret)

        Args:
            request_token: Request token from redirect URL

        Returns:
            SHA-256 checksum string
        """
        checksum_string = f"{self.api_key}{request_token}{self.api_secret}"
        checksum = hashlib.sha256(checksum_string.encode()).hexdigest()
        return checksum

    def get_access_token(self, request_token: str, kite_instance) -> Dict[str, Any]:
        """
        Exchange request token for access token

        Args:
            request_token: Request token from Zerodha redirect
            kite_instance: KiteConnect instance

        Returns:
            Dictionary containing access_token, user_id, and other session data
        """
        # The KiteConnect library handles checksum generation internally
        session_data = kite_instance.generate_session(
            request_token=request_token,
            api_secret=self.api_secret
        )

        return session_data

    @staticmethod
    def save_access_token(
        access_token: str,
        user_id: str,
        config_path: str = "config/config.yaml"
    ) -> None:
        """
        Save access token to config file

        Args:
            access_token: Access token to save
            user_id: User ID
            config_path: Path to config file
        """
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        # Update access token and user ID
        config['zerodha']['access_token'] = access_token
        config['zerodha']['user_id'] = user_id

        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)

        print(f"\nAccess token saved to {config_path}")
        print(f"User ID: {user_id}")
        print("\nNote: Access token expires at 6:00 AM IST next day")

    @staticmethod
    def print_session_info(session_data: Dict[str, Any]) -> None:
        """
        Print session information

        Args:
            session_data: Session data from generate_session
        """
        print("\n" + "="*50)
        print("LOGIN SUCCESSFUL")
        print("="*50)
        print(f"User ID: {session_data.get('user_id')}")
        print(f"User Name: {session_data.get('user_name')}")
        print(f"Email: {session_data.get('email')}")
        print(f"User Type: {session_data.get('user_type')}")
        print(f"Broker: {session_data.get('broker')}")
        print(f"Access Token: {session_data.get('access_token')[:20]}...")
        print("\nAccess token is valid until 6:00 AM IST tomorrow")
        print("="*50 + "\n")


def interactive_login(config_path: str = "config/config.yaml") -> str:
    """
    Interactive login flow for first-time setup

    Args:
        config_path: Path to configuration file

    Returns:
        Access token
    """
    from kiteconnect import KiteConnect

    # Load config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    api_key = config['zerodha']['api_key']
    api_secret = config['zerodha']['api_secret']

    if not api_key or api_key == "your_api_key_here":
        print("Error: Please update your API key in config/config.yaml")
        return None

    if not api_secret or api_secret == "your_api_secret_here":
        print("Error: Please update your API secret in config/config.yaml")
        return None

    # Initialize auth helper
    auth_helper = ZerodhaAuthHelper(api_key, api_secret)

    # Open login page
    auth_helper.open_login_page()

    # Get request token from user
    request_token = input("\nEnter the request_token from redirect URL: ").strip()

    if not request_token:
        print("Error: Request token is required")
        return None

    # Initialize KiteConnect
    kite = KiteConnect(api_key=api_key)

    try:
        # Get access token
        session_data = auth_helper.get_access_token(request_token, kite)

        # Print session info
        auth_helper.print_session_info(session_data)

        # Save to config
        access_token = session_data['access_token']
        user_id = session_data['user_id']
        auth_helper.save_access_token(access_token, user_id, config_path)

        return access_token

    except Exception as e:
        print(f"\nError during login: {e}")
        print("\nPossible issues:")
        print("1. Request token has expired (they're valid for only a few minutes)")
        print("2. API credentials are incorrect")
        print("3. Request token was copied incorrectly")
        print("\nPlease try again.")
        return None


if __name__ == "__main__":
    """
    Run this script directly for interactive login

    Usage:
        python -m src.utils.auth_helper
    """
    print("\n" + "="*60)
    print("Zerodha Kite Connect - Interactive Login")
    print("="*60)

    access_token = interactive_login()

    if access_token:
        print("\nLogin complete! You can now run your trading system.")
        print("\nTo use the access token in your code:")
        print("""
from src.utils import ConfigLoader
from src.data_manager import DataManager

config = ConfigLoader.load_config('config/config.yaml')
data_manager = DataManager(config)

# Now you can use data_manager to fetch data
        """)
    else:
        print("\nLogin failed. Please try again.")
