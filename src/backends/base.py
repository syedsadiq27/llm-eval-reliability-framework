"""Base backend implementation (legacy compatibility)."""

from typing import Dict, Any
from ..core.abstractions import ModelAdapter


class BaseBackend(ModelAdapter):
    """
    Base backend with common functionality (legacy compatibility).
    
    Note: New code should inherit directly from ModelAdapter.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize backend with configuration."""
        self.config = config
    
    def generate(self, prompt: str, **kwargs) -> str:
        """Must be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement generate()")
    
    def get_config(self) -> Dict[str, Any]:
        """Return backend configuration."""
        return self.config.copy()

