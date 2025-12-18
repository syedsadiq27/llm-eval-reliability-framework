"""Mock backend for testing."""

from typing import Dict, Any
from ..core.abstractions import ModelAdapter


class MockBackend(ModelAdapter):
    """
    Mock backend that returns configured responses.
    
    Useful for testing and development without actual model calls.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize mock backend.
        
        Args:
            config: Configuration dict with 'response' key for fixed response
        """
        self.config = config
    
    def generate(self, prompt: str, **kwargs) -> str:
        """
        Return mock response based on prompt.
        
        Args:
            prompt: Input prompt (unused in mock)
            **kwargs: Unused
            
        Returns:
            Mock response string
        """
        return self.config.get("response", f"Mock response to: {prompt[:50]}...")
    
    def get_config(self) -> Dict[str, Any]:
        """
        Return backend configuration.
        
        Returns:
            Configuration dictionary
        """
        return {
            "adapter_type": "MockBackend",
            "config": {k: v for k, v in self.config.items() if k != "response"}
        }

