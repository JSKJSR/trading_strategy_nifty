#!/usr/bin/env python3
"""
Validation Script for Trading Project Reorganization

Tests:
1. All modules can be imported successfully
2. Flask app initializes without errors
3. All API endpoints are registered
4. Database models are accessible
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Color codes for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'

def print_header(text):
    print(f"\n{BLUE}{'='*80}{RESET}")
    print(f"{BLUE}{text}{RESET}")
    print(f"{BLUE}{'='*80}{RESET}\n")

def print_success(text):
    print(f"{GREEN}✓ {text}{RESET}")

def print_error(text):
    print(f"{RED}✗ {text}{RESET}")

def print_warning(text):
    print(f"{YELLOW}⚠ {text}{RESET}")

def test_trading_imports():
    """Test all trading module imports"""
    print_header("Testing Trading Module Imports")

    modules = [
        ('trading.database.manager', 'DatabaseManager'),
        ('trading.database.models', 'HistoricalData'),
        ('trading.strategies.base', 'BaseStrategy'),
        ('trading.strategies.custom_5min', 'Custom5MinStrategy'),
        ('trading.backtester.intraday', 'IntradayBacktester'),
        ('trading.data.fyers', 'FyersDataManager'),
        ('trading.risk.manager', 'RiskManager'),
        ('trading.utils.config', 'ConfigLoader'),
        ('trading.utils.logger', None),
    ]

    errors = []
    for module_path, class_name in modules:
        try:
            module = __import__(module_path, fromlist=[class_name] if class_name else [])
            if class_name:
                getattr(module, class_name)
            print_success(f"Imported {module_path}" + (f".{class_name}" if class_name else ""))
        except Exception as e:
            error_msg = f"Failed to import {module_path}" + (f".{class_name}" if class_name else "")
            print_error(f"{error_msg}: {e}")
            errors.append((module_path, str(e)))

    return len(errors) == 0, errors

def test_web_imports():
    """Test all web module imports"""
    print_header("Testing Web Module Imports")

    modules = [
        ('web.app', 'app'),
        ('web.api.backtest', 'bp'),
        ('web.api.data', 'bp'),
        ('web.api.results', 'bp'),
        ('web.api.auth', 'bp'),
        ('web.services.data_download', 'DataDownloadService'),
    ]

    errors = []
    for module_path, attr_name in modules:
        try:
            module = __import__(module_path, fromlist=[attr_name])
            getattr(module, attr_name)
            print_success(f"Imported {module_path}.{attr_name}")
        except Exception as e:
            error_msg = f"Failed to import {module_path}.{attr_name}"
            print_error(f"{error_msg}: {e}")
            errors.append((module_path, str(e)))

    return len(errors) == 0, errors

def test_flask_app():
    """Test Flask app initialization and endpoints"""
    print_header("Testing Flask Application")

    try:
        from web.app import app

        # Check that app is created
        if app is None:
            print_error("Flask app is None")
            return False, ["Flask app not initialized"]

        print_success("Flask app initialized")

        # Check registered blueprints
        expected_blueprints = ['backtest', 'data', 'results', 'auth']
        registered = [bp.name for bp in app.blueprints.values()]

        errors = []
        for bp_name in expected_blueprints:
            if bp_name in registered:
                print_success(f"Blueprint '{bp_name}' registered")
            else:
                print_error(f"Blueprint '{bp_name}' NOT registered")
                errors.append(f"Missing blueprint: {bp_name}")

        # List all routes
        print(f"\n{BLUE}Registered Routes:{RESET}")
        with app.app_context():
            for rule in app.url_map.iter_rules():
                methods = ','.join(sorted(rule.methods - {'HEAD', 'OPTIONS'}))
                print(f"  {methods:20} {rule.rule}")

        return len(errors) == 0, errors

    except Exception as e:
        print_error(f"Flask app initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False, [str(e)]

def test_directory_structure():
    """Verify new directory structure exists"""
    print_header("Testing Directory Structure")

    required_dirs = [
        'trading',
        'trading/database',
        'trading/strategies',
        'trading/backtester',
        'trading/data',
        'trading/risk',
        'trading/trader',
        'trading/utils',
        'web',
        'web/api',
        'web/services',
        'web/static',
        'web/static/js',
        'scripts/docs',
    ]

    errors = []
    for dir_path in required_dirs:
        full_path = project_root / dir_path
        if full_path.exists():
            print_success(f"Directory exists: {dir_path}")
        else:
            print_error(f"Directory missing: {dir_path}")
            errors.append(f"Missing directory: {dir_path}")

    return len(errors) == 0, errors

def test_critical_files():
    """Verify critical files exist"""
    print_header("Testing Critical Files")

    required_files = [
        'trading/__init__.py',
        'trading/database/manager.py',
        'trading/strategies/custom_5min.py',
        'trading/backtester/intraday.py',
        'web/app.py',
        'web/api/backtest.py',
        'web/services/data_download.py',
        'run_web.py',
    ]

    errors = []
    for file_path in required_files:
        full_path = project_root / file_path
        if full_path.exists():
            print_success(f"File exists: {file_path}")
        else:
            print_error(f"File missing: {file_path}")
            errors.append(f"Missing file: {file_path}")

    return len(errors) == 0, errors

def main():
    print(f"\n{BLUE}{'='*80}{RESET}")
    print(f"{BLUE}Trading Project Reorganization Validation{RESET}")
    print(f"{BLUE}{'='*80}{RESET}")

    results = {}

    # Run all tests
    results['Directory Structure'] = test_directory_structure()
    results['Critical Files'] = test_critical_files()
    results['Trading Imports'] = test_trading_imports()
    results['Web Imports'] = test_web_imports()
    results['Flask App'] = test_flask_app()

    # Summary
    print_header("Validation Summary")

    all_passed = True
    for test_name, (passed, errors) in results.items():
        if passed:
            print_success(f"{test_name}: PASSED")
        else:
            print_error(f"{test_name}: FAILED")
            for error in errors:
                print(f"    - {error}")
            all_passed = False

    print(f"\n{BLUE}{'='*80}{RESET}")
    if all_passed:
        print(f"{GREEN}✓ All validation tests PASSED!{RESET}")
        print(f"{GREEN}The reorganization is successful and the application is ready to use.{RESET}")
        print(f"\n{BLUE}To start the web application, run:{RESET}")
        print(f"  python run_web.py")
        print(f"{BLUE}{'='*80}{RESET}\n")
        return 0
    else:
        print(f"{RED}✗ Some validation tests FAILED{RESET}")
        print(f"{RED}Please fix the errors before using the application.{RESET}")
        print(f"{BLUE}{'='*80}{RESET}\n")
        return 1

if __name__ == '__main__':
    sys.exit(main())
