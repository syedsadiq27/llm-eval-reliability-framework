"""Configuration schema validation."""

from typing import Dict, Any, List


def validate_config(config: Dict[str, Any]) -> bool:
    """
    Validate configuration structure.
    
    Args:
        config: Configuration dictionary
        
    Returns:
        True if valid, raises ValueError otherwise
    """
    required_keys = ["backend", "metrics"]
    
    for key in required_keys:
        if key not in config:
            raise ValueError(f"Missing required config key: {key}")
    
    if not isinstance(config["backend"], dict):
        raise ValueError("'backend' must be a dictionary")
    
    if "name" not in config["backend"]:
        raise ValueError("'backend' must have a 'name' field")
    
    if not isinstance(config["metrics"], list):
        raise ValueError("'metrics' must be a list")
    
    return True

