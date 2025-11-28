# Zerodha Kite Connect Authentication Guide

This guide explains how to authenticate with Zerodha Kite Connect API and get your access token.

## Overview

The authentication implementation is split across multiple files:

1. **`src/data_manager/data_manager.py`** - Core `login()` method (lines 54-96)
2. **`src/utils/auth_helper.py`** - Complete authentication helper with interactive login
3. **`login.py`** - Simple script for daily authentication

## Authentication Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    Zerodha Authentication Flow                   │
└─────────────────────────────────────────────────────────────────┘

1. Generate Login URL
   https://kite.zerodha.com/connect/login?v=3&api_key=YOUR_API_KEY

2. User Opens URL → Logs in with Zerodha credentials → Authorizes app

3. Zerodha Redirects Back
   http://localhost?request_token=XXXXX&action=login&status=success

4. Extract request_token from URL
   request_token = "XXXXX"

5. Generate Checksum
   checksum = SHA256(api_key + request_token + api_secret)

6. Exchange for Access Token
   POST to https://api.kite.trade/session/token
   with api_key, request_token, checksum

7. Receive Access Token
   {
     "access_token": "yyy",
     "user_id": "ABC123",
     "user_name": "Your Name",
     "email": "email@example.com",
     ...
   }

8. Save Access Token to config.yaml
   (Token valid until 6:00 AM IST next day)
```

## Quick Start - Using the Login Script

The easiest way to authenticate is using the provided login script:

### Step 1: Update Your API Credentials

Edit `config/config.yaml`:

```yaml
zerodha:
  api_key: "qoi4x1c4trvuvgx2"      # Your API key (already configured)
  api_secret: "0dv0vr007ma1th5txnu7zhviu7p0daww"  # Your API secret (already configured)
  access_token: null                 # Will be auto-filled after login
  user_id: "your_user_id"           # Will be auto-filled after login
```

### Step 2: Run the Login Script

```bash
python login.py
```

### Step 3: Follow the Prompts

The script will:
1. Open Zerodha login page in your browser
2. Prompt you to login with your credentials
3. Ask you to copy the `request_token` from the redirect URL
4. Generate and save your `access_token` to `config/config.yaml`

### Example Session

```
======================================================================
               Zerodha Kite Connect - Login Script
======================================================================

This script will help you authenticate with Zerodha Kite Connect.

IMPORTANT:
- Make sure you have updated your API key and secret in config/config.yaml
- Access tokens expire at 6:00 AM IST daily
- You need to run this script every day before trading

======================================================================

Ready to login? (yes/no): yes

Opening Zerodha login page in browser...
Login URL: https://kite.zerodha.com/connect/login?v=3&api_key=qoi4x1c4trvuvgx2

Steps:
1. Login with your Zerodha credentials
2. Authorize the app
3. Copy the 'request_token' from the redirect URL

The redirect URL will look like:
http://localhost?request_token=XXXXX&action=login&status=success

Copy the request_token value (the XXXXX part)

Enter the request_token from redirect URL: H06I6Gh95y4BWrv85ygKtxJflXECwsl7

==================================================
LOGIN SUCCESSFUL
==================================================
User ID: ABC123
User Name: Your Name
Email: email@example.com
User Type: individual
Broker: zerodha
Access Token: xyz123abc456def789...

Access token is valid until 6:00 AM IST tomorrow
==================================================

Access token saved to config/config.yaml
User ID: ABC123

Note: Access token expires at 6:00 AM IST next day
```

## Manual Authentication (Programmatic)

If you want to handle authentication in your own code:

```python
from src.utils import ConfigLoader
from src.data_manager import DataManager

# Load config
config = ConfigLoader.load_config('config/config.yaml')

# Create data manager
data_manager = DataManager(config)

# Option 1: If you already have a request_token
request_token = "your_request_token_here"
session_data = data_manager.login(request_token)

print(f"Access Token: {session_data['access_token']}")
print(f"User ID: {session_data['user_id']}")

# Option 2: Use the interactive login helper
from src.utils import interactive_login

access_token = interactive_login('config/config.yaml')
```

## Using the Auth Helper Directly

For more control over the authentication process:

```python
from src.utils.auth_helper import ZerodhaAuthHelper
from kiteconnect import KiteConnect

# Your credentials
api_key = "qoi4x1c4trvuvgx2"
api_secret = "0dv0vr007ma1th5txnu7zhviu7p0daww"

# Initialize auth helper
auth_helper = ZerodhaAuthHelper(api_key, api_secret)

# Step 1: Get login URL
login_url = auth_helper.get_login_url()
print(f"Visit: {login_url}")

# Or open in browser automatically
auth_helper.open_login_page()

# Step 2: After user logs in, get request_token from redirect URL
request_token = input("Enter request_token: ")

# Step 3: Exchange for access token
kite = KiteConnect(api_key=api_key)
session_data = auth_helper.get_access_token(request_token, kite)

# Step 4: Print session info
auth_helper.print_session_info(session_data)

# Step 5: Save to config
auth_helper.save_access_token(
    session_data['access_token'],
    session_data['user_id'],
    'config/config.yaml'
)
```

## Important Notes

### Access Token Expiry
- **Access tokens expire at 6:00 AM IST every day**
- You need to re-authenticate daily before trading
- Plan to run the login script as part of your daily routine

### Request Token Expiry
- Request tokens are **valid for only a few minutes**
- If you get an error, the request token may have expired
- Simply run the login process again

### Security Best Practices

1. **Never share your API credentials**
   - Don't commit `config.yaml` with real credentials to version control
   - Use `.gitignore` to exclude sensitive files (already configured)

2. **Store credentials securely**
   - Consider using environment variables for production
   - Use separate credentials for testing and production

3. **Revoke access tokens**
   - If compromised, revoke tokens from your Kite Connect dashboard
   - Generate new API credentials if needed

## Automating Daily Login

Since access tokens expire daily, you can automate the login process:

### Option 1: Manual Daily Login
Run the login script every morning before 9:15 AM:
```bash
python login.py
```

### Option 2: Store Refresh Token (Advanced)
Kite Connect provides refresh tokens for longer-term access. However, this requires additional setup and is beyond the scope of this basic implementation.

### Option 3: Selenium Automation (Advanced)
You can use Selenium to automate the browser login flow. However, this should be used carefully and in compliance with Zerodha's terms of service.

## Troubleshooting

### Error: "Invalid API credentials"
- Check that your `api_key` and `api_secret` in `config/config.yaml` are correct
- Verify on your Kite Connect dashboard

### Error: "Request token has expired"
- Request tokens are valid for only 2-3 minutes
- Run the login process again and paste the token quickly

### Error: "Access token invalid"
- Access tokens expire at 6:00 AM IST daily
- Run the login script again to get a fresh token

### Browser doesn't open
- Manually copy the login URL and open it in your browser
- The URL format: `https://kite.zerodha.com/connect/login?v=3&api_key=YOUR_KEY`

## File Locations

All authentication-related code is in these files:

```
trading_project/
├── login.py                          # Simple login script
├── AUTHENTICATION.md                 # This guide
├── config/
│   └── config.yaml                  # Stores API credentials and access token
└── src/
    ├── data_manager/
    │   └── data_manager.py          # Core login() method (lines 54-96)
    └── utils/
        └── auth_helper.py           # Authentication helper class
```

## API Reference

For more details on the Zerodha Kite Connect authentication API, visit:
https://kite.trade/docs/connect/v3/user/#authentication-and-token-exchange

## Support

If you encounter issues:
1. Check the Kite Connect documentation
2. Verify your API credentials on the Kite Connect dashboard
3. Ensure you're following the authentication flow correctly
4. Check the logs in `logs/trading.log` for detailed error messages
