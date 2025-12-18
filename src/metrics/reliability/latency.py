"""
Latency Metric

Measures response time/latency of model inference.
"""

from typing import Any, Dict, Optional
from ..base import Metric


class LatencyMetric(Metric):
    """
    Measures model response latency.
    
    Scoring:
    - 1.0: Latency within acceptable threshold
    - 0.0: Latency exceeds maximum threshold
    - Linear interpolation between thresholds
    
    Note: This metric requires timing information in context.
    """
    
    @property
    def name(self) -> str:
        return "Latency"
    
    def __init__(
        self,
        max_latency_ms: float = 5000.0,
        target_latency_ms: float = 1000.0,
        strict_mode: bool = False
    ):
        """
        Initialize latency metric.
        
        Args:
            max_latency_ms: Maximum acceptable latency (score = 0.0)
            target_latency_ms: Target latency (score = 1.0)
            strict_mode: If True, any latency > max_latency_ms scores 0.0
        """
        self.max_latency_ms = max_latency_ms
        self.target_latency_ms = target_latency_ms
        self.strict_mode = strict_mode
    
    def compute(
        self,
        response: str,
        expected: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compute latency score.
        
        Context should contain:
            - latency_ms: Response latency in milliseconds
            - Or: start_time and end_time timestamps
            
        Returns:
            Dictionary with score, latency, and explanation
        """
        # Extract latency from context
        latency_ms = self._extract_latency(context)
        
        if latency_ms is None:
            return {
                "score": 0.0,
                "explanation": "Latency information not provided in context",
                "latency_ms": None
            }
        
        # Compute score
        if latency_ms <= self.target_latency_ms:
            score = 1.0
        elif latency_ms >= self.max_latency_ms:
            score = 0.0 if self.strict_mode else 0.1
        else:
            # Linear interpolation
            ratio = (latency_ms - self.target_latency_ms) / (self.max_latency_ms - self.target_latency_ms)
            score = 1.0 - ratio
        
        score = max(0.0, min(1.0, score))
        
        explanation = self._generate_explanation(latency_ms, score)
        
        return {
            "score": round(score, 3),
            "explanation": explanation,
            "latency_ms": round(latency_ms, 2),
            "target_ms": self.target_latency_ms,
            "max_ms": self.max_latency_ms
        }
    
    def _extract_latency(self, context: Optional[Dict[str, Any]]) -> Optional[float]:
        """Extract latency from context."""
        if not context:
            return None
        
        # Direct latency
        if "latency_ms" in context:
            return float(context["latency_ms"])
        
        # Compute from timestamps
        if "start_time" in context and "end_time" in context:
            start = context["start_time"]
            end = context["end_time"]
            
            # Handle different timestamp formats
            if isinstance(start, (int, float)) and isinstance(end, (int, float)):
                return (end - start) * 1000  # Convert to ms
            # Could add datetime parsing here if needed
        
        return None
    
    def _generate_explanation(self, latency_ms: float, score: float) -> str:
        """Generate explanation."""
        if score >= 0.9:
            return f"Latency {latency_ms:.0f}ms is excellent (target: {self.target_latency_ms:.0f}ms)"
        elif score >= 0.7:
            return f"Latency {latency_ms:.0f}ms is good (target: {self.target_latency_ms:.0f}ms)"
        elif score >= 0.4:
            return f"Latency {latency_ms:.0f}ms is acceptable but above target ({self.target_latency_ms:.0f}ms)"
        else:
            return f"Latency {latency_ms:.0f}ms exceeds maximum threshold ({self.max_latency_ms:.0f}ms)"


# Tradeoffs:
# - Pros: Simple, objective, important for production systems
# - Cons: Requires timing instrumentation, thresholds are use-case specific
# - Use when: Performance is critical, need SLA monitoring

