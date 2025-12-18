"""Model-agnostic backend interface."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class Backend(ABC):
    """Abstract base class for LLM backends."""
    
    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """
        Generate a response from the model.
        
        Args:
            prompt: Input prompt
            **kwargs: Additional backend-specific parameters
            
        Returns:
            Generated response string
        """
        pass
    
    @abstractmethod
    def get_config(self) -> Dict[str, Any]:
        """Return backend configuration for reproducibility."""
        pass

