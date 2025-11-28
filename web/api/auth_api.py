"""
Authentication API Endpoints

Handles Fyers OAuth token refresh directly from the web UI
"""

from flask import Blueprint, jsonify, request
import sys
import os
import yaml
from datetime import datetime
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fyers_apiv3 import fyersModel

bp = Blueprint('auth', __name__)
logger = logging.getLogger(__name__)


def get_config_path():
    """Get absolute path to config file"""
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(project_root, 'config', 'config.yaml')


def load_config():
    """Load configuration file"""
    config_path = get_config_path()
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def save_config(config):
    """Save updated configuration"""
    config_path = get_config_path()
    with open(config_path, 'w') as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)


@bp.route('/get-auth-url', methods=['GET'])
def get_auth_url():
    """
    Get Fyers authorization URL

    Returns:
        JSON with authorization URL
    """
    try:
        config = load_config()
        fyers_config = config.get('fyers', {})

        client_id = fyers_config.get('client_id')
        secret_key = fyers_config.get('secret_key')
        redirect_uri = fyers_config.get('redirect_uri')

        if not client_id or not secret_key:
            return jsonify({
                'success': False,
                'error': 'Fyers credentials not configured in config.yaml'
            }), 400

        # Generate authorization URL
        session = fyersModel.SessionModel(
            client_id=client_id,
            secret_key=secret_key,
            redirect_uri=redirect_uri,
            response_type='code',
            grant_type='authorization_code'
        )

        auth_url = session.generate_authcode()

        return jsonify({
            'success': True,
            'auth_url': auth_url,
            'client_id': client_id,
            'redirect_uri': redirect_uri
        })

    except Exception as e:
        logger.error(f"Error generating auth URL: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/refresh-token', methods=['POST'])
def refresh_token():
    """
    Exchange authorization code for access token

    Request body:
    {
        "auth_code": "200xxxxx..."
    }
    """
    try:
        data = request.get_json()
        auth_code = data.get('auth_code', '').strip()

        if not auth_code:
            return jsonify({
                'success': False,
                'error': 'Authorization code is required'
            }), 400

        config = load_config()
        fyers_config = config.get('fyers', {})

        client_id = fyers_config.get('client_id')
        secret_key = fyers_config.get('secret_key')
        redirect_uri = fyers_config.get('redirect_uri')

        # Generate access token
        session = fyersModel.SessionModel(
            client_id=client_id,
            secret_key=secret_key,
            redirect_uri=redirect_uri,
            response_type='code',
            grant_type='authorization_code'
        )

        session.set_token(auth_code)
        response = session.generate_token()

        if 'access_token' not in response:
            error_msg = response.get('message', 'Failed to generate token')
            return jsonify({
                'success': False,
                'error': error_msg,
                'response': response
            }), 400

        access_token = response['access_token']

        # Update config with new token
        config['fyers']['access_token'] = access_token
        config['fyers']['token_generated_at'] = datetime.now().isoformat()
        save_config(config)

        # Verify token
        try:
            fyers = fyersModel.FyersModel(
                client_id=client_id,
                is_async=False,
                token=access_token,
                log_path=""
            )

            profile = fyers.get_profile()

            if profile.get('s') == 'ok':
                user_data = profile.get('data', {})
                return jsonify({
                    'success': True,
                    'message': 'Token refreshed successfully',
                    'token_generated_at': config['fyers']['token_generated_at'],
                    'user': {
                        'name': user_data.get('name', 'N/A'),
                        'email': user_data.get('email_id', 'N/A'),
                        'fy_id': user_data.get('fy_id', 'N/A')
                    }
                })
            else:
                return jsonify({
                    'success': False,
                    'error': 'Token generated but verification failed',
                    'message': 'Token saved but could not verify. Try using it anyway.'
                }), 200

        except Exception as e:
            logger.warning(f"Token verification failed: {e}")
            return jsonify({
                'success': True,
                'message': 'Token refreshed (verification skipped)',
                'token_generated_at': config['fyers']['token_generated_at'],
                'warning': 'Could not verify token'
            })

    except Exception as e:
        logger.error(f"Error refreshing token: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/token-info', methods=['GET'])
def get_token_info():
    """
    Get information about current token

    Returns:
        JSON with token info including last refresh time
    """
    try:
        config = load_config()
        fyers_config = config.get('fyers', {})

        client_id = fyers_config.get('client_id', 'Not configured')
        access_token = fyers_config.get('access_token', '')
        token_generated_at = fyers_config.get('token_generated_at', None)

        # Mask token for display
        if access_token and len(access_token) > 20:
            masked_token = access_token[:10] + '••••••••••' + access_token[-4:]
        else:
            masked_token = '••••••••••••'

        return jsonify({
            'success': True,
            'client_id': client_id,
            'access_token_masked': masked_token,
            'token_generated_at': token_generated_at,
            'has_token': bool(access_token)
        })

    except Exception as e:
        logger.error(f"Error getting token info: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
