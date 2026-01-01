"""Configuration loader utility."""

import os
import yaml
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv


class ConfigLoader:
    """Loads and manages configuration."""

    def __init__(self, config_path: str = "config/config.yaml"):
        load_dotenv()
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self._merge_env_vars()

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)

    def _merge_env_vars(self):
        """Merge environment variables into config."""
        # Override with environment variables if present
        if api_key := os.getenv('OPENAI_API_KEY'):
            if 'openai' not in self.config:
                self.config['openai'] = {}
            self.config['openai']['api_key'] = api_key

        if model := os.getenv('OPENAI_MODEL'):
            if 'openai' not in self.config:
                self.config['openai'] = {}
            self.config['openai']['model'] = model

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot-notation key."""
        keys = key.split('.')
        value = self.config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k, default)
            else:
                return default

        return value

    def get_openai_config(self) -> Dict[str, Any]:
        """Get OpenAI configuration."""
        return self.config.get('openai', {})

    def get_agent_config(self, agent_name: str) -> Dict[str, Any]:
        """Get configuration for a specific agent."""
        return self.config.get('agents', {}).get(agent_name, {})

    def get_path(self, path_key: str) -> Path:
        """Get path from configuration."""
        path_str = self.config.get('paths', {}).get(path_key, '')
        return Path(path_str)
