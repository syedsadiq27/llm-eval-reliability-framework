"""Configuration loader."""

import json
import yaml
from pathlib import Path
from typing import Dict, Any


class ConfigLoader:
    """Load configuration from YAML or JSON files."""
    
    @staticmethod
    def load(file_path: Path) -> Dict[str, Any]:
        """
        Load configuration from file.
        
        Args:
            file_path: Path to config file (YAML or JSON)
            
        Returns:
            Configuration dictionary
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Config file not found: {file_path}")
        
        with open(file_path) as f:
            if file_path.suffix in [".yaml", ".yml"]:
                return yaml.safe_load(f) or {}
            elif file_path.suffix == ".json":
                return json.load(f)
            else:
                raise ValueError(f"Unsupported config file format: {file_path.suffix}")


def load_config(config_path: str) -> Dict[str, Any]:
    """Convenience function to load config."""
    return ConfigLoader.load(Path(config_path))

