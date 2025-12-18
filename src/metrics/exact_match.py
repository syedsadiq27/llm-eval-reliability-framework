"""Exact match metric."""

from ..core.abstractions import Metric
from typing import Any, Dict, Optional


class ExactMatch(Metric):
    """Exact string match metric."""
    
    @property
    def name(self) -> str:
        return "ExactMatch"
    
    def compute(self, response: str, expected: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Return True if response exactly matches expected.
        
        Args:
            response: Model-generated response
            expected: Expected output string
            context: Unused
            
        Returns:
            True if exact match, False otherwise. Returns None if expected is not provided.
        """
        if expected is None:
            return None
        return response.strip() == expected.strip()

