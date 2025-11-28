"""
Fyers Authentication Helper - Handles Fyers API v3 authentication flow
"""

import webbrowser
from typing import Dict, Any
import yaml


class FyersAuthHelper:
    """
    Helper class for Fyers API v3 authentication

    Authentication Flow:
    1. Generate login URL and redirect user to Fyers login
    2. User logs in and authorizes the app
    3. Fyers redirects back with auth_code
    4. Exchange auth_code for access_token
    5. Save access_token for future use
    """

    def __init__(
        self,
        client_id: str,
        secret_key: str,
        redirect_uri: str = "http://localhost:8080"
    ):
        """
        Initialize authentication helper

        Args:
            client_id: Fyers APP_ID (from API Dashboard)
            secret_key: Fyers secret key
            redirect_uri: Redirect URL (must match dashboard settings)
        """
        self.client_id = client_id
        self.secret_key = secret_key
        self.redirect_uri = redirect_uri

    def generate_auth_url(self) -> str:
        """
        Generate Fyers login URL using SessionModel

        Returns:
            Login URL to redirect user to
        """
        try:
            from fyers_apiv3 import fyersModel

            # Create session
            session = fyersModel.SessionModel(
                client_id=self.client_id,
                redirect_uri=self.redirect_uri,
                response_type="code",
                state="sample_state",
                secret_key=self.secret_key,
                grant_type="authorization_code"
            )

            # Generate auth code URL
            auth_url = session.generate_authcode()
            return auth_url

        except Exception as e:
            raise Exception(f"Error generating auth URL: {e}")

    def open_login_page(self) -> str:
        """
        Open login page in default browser and return the URL

        Returns:
            Login URL
        """
        url = self.generate_auth_url()
        print(f"\nOpening Fyers login page in browser...")
        print(f"Login URL: {url}")
        print("\nSteps:")
        print("1. Login with your Fyers credentials")
        print("2. Authorize the app")
        print("3. Copy the 'auth_code' from the redirect URL")
        print("\nThe redirect URL will look like:")
        print(f"{self.redirect_uri}?auth_code=XXXXX&state=sample_state")
        print("\nCopy the auth_code value (the XXXXX part)\n")

        webbrowser.open(url)
        return url

    def get_access_token(self, auth_code: str) -> Dict[str, Any]:
        """
        Exchange auth code for access token

        Args:
            auth_code: Auth code from Fyers redirect

        Returns:
            Dictionary containing access_token and other session data
        """
        try:
            from fyers_apiv3 import fyersModel

            # Create session
            session = fyersModel.SessionModel(
                client_id=self.client_id,
                redirect_uri=self.redirect_uri,
                response_type="code",
                state="sample_state",
                secret_key=self.secret_key,
                grant_type="authorization_code"
            )

            # Set auth code
            session.set_token(auth_code)

            # Generate access token
            response = session.generate_token()

            return response

        except Exception as e:
            raise Exception(f"Error generating access token: {e}")

    @staticmethod
    def save_access_token(
        access_token: str,
        config_path: str = "config/config.yaml"
    ) -> None:
        """
        Save access token to config file

        Args:
            access_token: Access token to save
            config_path: Path to config file
        """
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        # Update access token
        if 'fyers' not in config:
            config['fyers'] = {}

        config['fyers']['access_token'] = access_token

        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)

        print(f"\nAccess token saved to {config_path}")
        print("\nNote: Fyers access tokens are valid for the entire day")

    @staticmethod
    def print_session_info(session_data: Dict[str, Any]) -> None:
        """
        Print session information

        Args:
            session_data: Session data from generate_token
        """
        print("\n" + "="*50)
        print("LOGIN SUCCESSFUL")
        print("="*50)

        if 'access_token' in session_data:
            print(f"Access Token: {session_data['access_token'][:30]}...")
        else:
            print("Response:")
            for key, value in session_data.items():
                if isinstance(value, str) and len(value) > 50:
                    print(f"{key}: {value[:50]}...")
                else:
                    print(f"{key}: {value}")

        print("\nAccess token is valid for the entire day")
        print("="*50 + "\n")


def interactive_fyers_login(config_path: str = "config/config.yaml") -> str:
    """
    Interactive login flow for Fyers

    Args:
        config_path: Path to configuration file

    Returns:
        Access token
    """
    # Load config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    fyers_config = config.get('fyers', {})
    client_id = fyers_config.get('client_id')
    secret_key = fyers_config.get('secret_key')
    redirect_uri = fyers_config.get('redirect_uri', 'http://localhost:8080')

    if not client_id or client_id == "your_fyers_client_id":
        print("Error: Please update your Fyers client_id in config/config.yaml")
        print("Get your APP_ID from: https://myapi.fyers.in/dashboard/")
        return None

    if not secret_key or secret_key == "your_fyers_secret_key":
        print("Error: Please update your Fyers secret_key in config/config.yaml")
        return None

    # Initialize auth helper
    auth_helper = FyersAuthHelper(client_id, secret_key, redirect_uri)

    # Open login page
    try:
        auth_helper.open_login_page()
    except Exception as e:
        print(f"Error opening login page: {e}")
        print("\nPlease make sure fyers-apiv3 is installed:")
        print("pip install fyers-apiv3")
        return None

    # Get auth code from user
    auth_code = input("\nEnter the auth_code from redirect URL: ").strip()

    if not auth_code:
        print("Error: Auth code is required")
        return None

    try:
        # Get access token
        session_data = auth_helper.get_access_token(auth_code)

        # Print session info
        auth_helper.print_session_info(session_data)

        # Extract access token
        access_token = session_data.get('access_token')

        if not access_token:
            print("Error: Could not extract access token from response")
            print("Response:", session_data)
            return None

        # Save to config
        auth_helper.save_access_token(access_token, config_path)

        return access_token

    except Exception as e:
        print(f"\nError during login: {e}")
        print("\nPossible issues:")
        print("1. Auth code has expired (they're valid for only a few minutes)")
        print("2. API credentials are incorrect")
        print("3. Auth code was copied incorrectly")
        print("4. Redirect URI doesn't match dashboard settings")
        print("\nPlease try again.")
        return None


if __name__ == "__main__":
    """
    Run this script directly for interactive login

    Usage:
        python -m src.utils.fyers_auth_helper
    """
    print("\n" + "="*60)
    print("Fyers API v3 - Interactive Login")
    print("="*60)

    access_token = interactive_fyers_login()

    if access_token:
        print("\nLogin complete! You can now run your trading system.")
        print("\nTo use the access token in your code:")
        print("""
from src.utils import ConfigLoader
from src.data_manager import FyersDataManager

config = ConfigLoader.load_config('config/config.yaml')
fyers_dm = FyersDataManager(config)

# Now you can use fyers_dm to fetch data
        """)
    else:
        print("\nLogin failed. Please try again.")
