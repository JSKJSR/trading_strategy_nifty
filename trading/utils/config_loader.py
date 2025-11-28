"""
Configuration Loader - Loads and validates configuration from YAML files
"""

import yaml
import os
from typing import Dict, Any


class ConfigLoader:
    """Handles loading and validation of configuration files"""

    @staticmethod
    def load_config(config_path: str = "config/config.yaml") -> Dict[str, Any]:
        """
        Load configuration from YAML file

        Args:
            config_path: Path to configuration file

        Returns:
            Dictionary containing configuration

        Raises:
            FileNotFoundError: If config file doesn't exist
            yaml.YAMLError: If config file is invalid
        """
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        try:
            with open(config_path, 'r') as file:
                config = yaml.safe_load(file)

            # Validate required sections
            ConfigLoader._validate_config(config)

            return config
        except yaml.YAMLError as e:
            raise ValueError(f"Error parsing configuration file: {e}")

    @staticmethod
    def _validate_config(config: Dict[str, Any]) -> None:
        """
        Validate that required configuration sections exist

        Args:
            config: Configuration dictionary

        Raises:
            ValueError: If required sections are missing
        """
        required_sections = [
            'zerodha',
            'database',
            'risk_management',
            'capital',
            'trading',
            'logging'
        ]

        for section in required_sections:
            if section not in config:
                raise ValueError(f"Missing required configuration section: {section}")

        # Validate Zerodha credentials
        if not config['zerodha'].get('api_key'):
            raise ValueError("Zerodha API key is required")

        # Validate capital
        if config['capital']['initial_capital'] <= 0:
            raise ValueError("Initial capital must be positive")

    @staticmethod
    def get_env_variable(var_name: str, default: Any = None) -> Any:
        """
        Get environment variable with optional default

        Args:
            var_name: Name of environment variable
            default: Default value if variable not found

        Returns:
            Value of environment variable or default
        """
        return os.environ.get(var_name, default)
