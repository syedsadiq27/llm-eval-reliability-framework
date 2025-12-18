"""
Relevance Metric

Measures how relevant the model's response is to the input prompt.
"""

import re
from typing import Any, Dict, List, Optional, Set
from ..base import Metric


class RelevanceMetric(Metric):
    """
    Measures response relevance to the prompt.
    
    Scoring:
    - 1.0: Highly relevant, directly addresses prompt
    - 0.0: Completely irrelevant or off-topic
    - 0.5: Partially relevant but misses key aspects
    
    Strategies:
    1. Keyword overlap (prompt vs response)
    2. Topic coherence (semantic similarity)
    3. Question answering completeness
    4. Off-topic detection
    """
    
    @property
    def name(self) -> str:
        return "Relevance"
    
    def __init__(
        self,
        keyword_weight: float = 0.3,
        require_all_keywords: bool = False,
        min_keyword_overlap: float = 0.2
    ):
        """
        Initialize relevance metric.
        
        Args:
            keyword_weight: Weight for keyword overlap (0-1)
            require_all_keywords: Require all prompt keywords in response
            min_keyword_overlap: Minimum keyword overlap ratio
        """
        self.keyword_weight = keyword_weight
        self.require_all_keywords = require_all_keywords
        self.min_keyword_overlap = min_keyword_overlap
    
    def compute(
        self,
        response: str,
        expected: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compute relevance score with explanation.
        
        Returns:
            Dictionary with:
            - score: float (0.0-1.0)
            - explanation: str
            - keyword_overlap: float
            - missing_keywords: List[str]
        """
        prompt = context.get("prompt", "") if context else ""
        if not prompt:
            # Fallback: use expected as reference
            prompt = expected or ""
        
        if not prompt:
            return {
                "score": 0.5,
                "explanation": "Cannot compute relevance without prompt",
                "keyword_overlap": 0.0,
                "missing_keywords": []
            }
        
        # Extract keywords from prompt (remove stop words)
        prompt_keywords = self._extract_keywords(prompt)
        response_keywords = self._extract_keywords(response)
        
        # Compute keyword overlap
        keyword_overlap = self._compute_keyword_overlap(prompt_keywords, response_keywords)
        
        # Check for missing important keywords
        missing_keywords = self._find_missing_keywords(prompt_keywords, response_keywords)
        
        # Compute base score from keyword overlap
        score = keyword_overlap
        
        # Penalize if critical keywords missing
        if missing_keywords and self.require_all_keywords:
            score -= 0.3 * len(missing_keywords) / max(len(prompt_keywords), 1)
        
        # Check for off-topic indicators
        off_topic_score = self._detect_off_topic(response, prompt_keywords)
        score = score * 0.7 + off_topic_score * 0.3
        
        # Normalize
        score = max(0.0, min(1.0, score))
        
        explanation = self._generate_explanation(score, keyword_overlap, missing_keywords)
        
        return {
            "score": round(score, 3),
            "explanation": explanation,
            "keyword_overlap": round(keyword_overlap, 3),
            "missing_keywords": missing_keywords[:5],  # Limit to top 5
            "prompt_keywords_count": len(prompt_keywords),
            "response_keywords_count": len(response_keywords)
        }
    
    def _extract_keywords(self, text: str) -> Set[str]:
        """Extract meaningful keywords from text."""
        # Remove common stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'are', 'was', 'were', 'be',
            'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
            'should', 'could', 'may', 'might', 'can', 'this', 'that', 'these',
            'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'what', 'which'
        }
        
        # Extract words (alphanumeric, at least 3 chars)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        keywords = {w for w in words if w not in stop_words}
        
        return keywords
    
    def _compute_keyword_overlap(self, prompt_keywords: Set[str], response_keywords: Set[str]) -> float:
        """Compute Jaccard similarity between keyword sets."""
        if not prompt_keywords:
            return 1.0 if response_keywords else 0.0
        
        intersection = len(prompt_keywords & response_keywords)
        union = len(prompt_keywords | response_keywords)
        
        if union == 0:
            return 0.0
        
        return intersection / union
    
    def _find_missing_keywords(self, prompt_keywords: Set[str], response_keywords: Set[str]) -> List[str]:
        """Find important keywords from prompt missing in response."""
        missing = prompt_keywords - response_keywords
        
        # Sort by importance (longer words might be more important)
        return sorted(missing, key=lambda x: (-len(x), x))
    
    def _detect_off_topic(self, response: str, prompt_keywords: Set[str]) -> float:
        """
        Detect if response is off-topic.
        
        Returns:
            Score: 1.0 if on-topic, 0.0 if completely off-topic
        """
        response_keywords = self._extract_keywords(response)
        
        if not prompt_keywords:
            return 0.5  # Can't determine
        
        # Check overlap
        overlap = len(prompt_keywords & response_keywords)
        
        if overlap == 0:
            return 0.0  # Completely off-topic
        
        # Score based on overlap ratio
        overlap_ratio = overlap / len(prompt_keywords)
        return min(1.0, overlap_ratio * 1.5)  # Boost for good overlap
    
    def _generate_explanation(
        self,
        score: float,
        keyword_overlap: float,
        missing_keywords: List[str]
    ) -> str:
        """Generate human-readable explanation."""
        if score >= 0.9:
            return f"Response is highly relevant with {keyword_overlap:.0%} keyword overlap."
        elif score >= 0.7:
            if missing_keywords:
                return f"Response is mostly relevant ({keyword_overlap:.0%} overlap) but missing keywords: {', '.join(missing_keywords[:3])}"
            return f"Response is mostly relevant with {keyword_overlap:.0%} keyword overlap."
        elif score >= 0.4:
            return f"Response is partially relevant ({keyword_overlap:.0%} overlap). Missing: {', '.join(missing_keywords[:3])}"
        else:
            return f"Response has low relevance ({keyword_overlap:.0%} overlap). Missing key concepts: {', '.join(missing_keywords[:3])}"


# Tradeoffs:
# - Pros: Simple, fast, explainable via keyword overlap
# - Cons: Keyword-based (misses semantic relevance), may penalize paraphrasing
# - Use when: Need quick relevance check, keyword overlap is meaningful
# - Future: Can be enhanced with semantic similarity (embeddings) for better accuracy

