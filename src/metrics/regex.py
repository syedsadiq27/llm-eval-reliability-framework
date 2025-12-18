"""Regex-based metric."""

import re
from ..core.abstractions import Metric
from typing import Any, Dict, Optional


class RegexMatch(Metric):
    """Regex pattern matching metric."""
    
    @property
    def name(self) -> str:
        return "RegexMatch"
    
    def compute(self, response: str, expected: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Check if response matches regex pattern.
        
        Args:
            response: Model-generated response
            expected: Regex pattern (if provided)
            context: Test case context (may contain 'pattern' key)
            
        Returns:
            True if pattern matches, False otherwise. Returns None if no pattern provided.
        """
        pattern = expected
        if pattern is None and context:
            pattern = context.get("pattern")
        
        if pattern is None:
            return None
        
        return bool(re.search(pattern, response))

