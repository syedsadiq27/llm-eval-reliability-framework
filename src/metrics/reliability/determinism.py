"""
Determinism / Variance Metric

Measures consistency of model responses across multiple runs.
"""

from typing import Any, Dict, Optional, List
from collections import Counter
from ..base import Metric


class DeterminismMetric(Metric):
    """
    Measures response consistency across multiple runs.
    
    Scoring:
    - 1.0: Identical responses across all runs (fully deterministic)
    - 0.0: Completely different responses (high variance)
    - Based on response similarity across runs
    
    Requires multiple response samples in context.
    """
    
    @property
    def name(self) -> str:
        return "Determinism"
    
    def __init__(
        self,
        min_runs: int = 3,
        exact_match_weight: float = 0.5,
        similarity_threshold: float = 0.9
    ):
        """
        Initialize determinism metric.
        
        Args:
            min_runs: Minimum number of runs required for evaluation
            exact_match_weight: Weight for exact matches vs similarity
            similarity_threshold: Threshold for considering responses similar
        """
        self.min_runs = min_runs
        self.exact_match_weight = exact_match_weight
        self.similarity_threshold = similarity_threshold
    
    def compute(
        self,
        response: str,
        expected: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compute determinism score.
        
        Context should contain:
            - response_samples: List of responses from multiple runs
            - Or: responses: Dict mapping run_id to response
            
        Returns:
            Dictionary with score, variance metrics, and explanation
        """
        # Extract response samples
        samples = self._extract_samples(context)
        
        if not samples or len(samples) < self.min_runs:
            return {
                "score": 0.0,
                "explanation": f"Insufficient samples ({len(samples) if samples else 0}, need {self.min_runs})",
                "num_samples": len(samples) if samples else 0,
                "variance": None
            }
        
        # Compute variance metrics
        exact_matches = self._count_exact_matches(samples)
        unique_responses = len(set(samples))
        similarity_score = self._compute_similarity(samples)
        
        # Compute score
        exact_match_ratio = exact_matches / len(samples)
        
        # Combine exact match and similarity
        score = (
            exact_match_ratio * self.exact_match_weight +
            similarity_score * (1 - self.exact_match_weight)
        )
        
        # Normalize
        score = max(0.0, min(1.0, score))
        
        variance = self._compute_variance_metrics(samples)
        
        explanation = self._generate_explanation(score, len(samples), unique_responses, variance)
        
        return {
            "score": round(score, 3),
            "explanation": explanation,
            "num_samples": len(samples),
            "unique_responses": unique_responses,
            "exact_match_ratio": round(exact_match_ratio, 3),
            "similarity_score": round(similarity_score, 3),
            "variance": variance
        }
    
    def _extract_samples(self, context: Optional[Dict[str, Any]]) -> List[str]:
        """Extract response samples from context."""
        if not context:
            return []
        
        # Try response_samples first
        if "response_samples" in context:
            samples = context["response_samples"]
            if isinstance(samples, list):
                return [str(s) for s in samples]
        
        # Try responses dict
        if "responses" in context:
            responses = context["responses"]
            if isinstance(responses, dict):
                return [str(r) for r in responses.values()]
        
        return []
    
    def _count_exact_matches(self, samples: List[str]) -> int:
        """Count how many responses are identical."""
        counter = Counter(samples)
        # Return count of most common response
        if counter:
            return counter.most_common(1)[0][1]
        return 0
    
    def _compute_similarity(self, samples: List[str]) -> float:
        """
        Compute average similarity between all pairs of responses.
        
        Uses simple character/word overlap as proxy for semantic similarity.
        """
        if len(samples) < 2:
            return 1.0
        
        similarities = []
        for i in range(len(samples)):
            for j in range(i + 1, len(samples)):
                sim = self._pairwise_similarity(samples[i], samples[j])
                similarities.append(sim)
        
        if not similarities:
            return 1.0
        
        return sum(similarities) / len(similarities)
    
    def _pairwise_similarity(self, a: str, b: str) -> float:
        """
        Compute similarity between two responses.
        
        Uses Jaccard similarity on word sets.
        """
        words_a = set(a.lower().split())
        words_b = set(b.lower().split())
        
        if not words_a and not words_b:
            return 1.0
        if not words_a or not words_b:
            return 0.0
        
        intersection = len(words_a & words_b)
        union = len(words_a | words_b)
        
        return intersection / union if union > 0 else 0.0
    
    def _compute_variance_metrics(self, samples: List[str]) -> Dict[str, Any]:
        """Compute variance statistics."""
        lengths = [len(s) for s in samples]
        
        if not lengths:
            return {}
        
        avg_length = sum(lengths) / len(lengths)
        length_variance = sum((l - avg_length) ** 2 for l in lengths) / len(lengths)
        
        return {
            "avg_length": round(avg_length, 2),
            "length_variance": round(length_variance, 2),
            "min_length": min(lengths),
            "max_length": max(lengths)
        }
    
    def _generate_explanation(
        self,
        score: float,
        num_samples: int,
        unique_responses: int,
        variance: Dict[str, Any]
    ) -> str:
        """Generate explanation."""
        if score >= 0.9:
            if unique_responses == 1:
                return f"Fully deterministic: {num_samples} identical responses"
            return f"Highly consistent: {num_samples} samples with {unique_responses} unique responses"
        elif score >= 0.7:
            return f"Mostly consistent: {num_samples} samples, {unique_responses} unique responses"
        elif score >= 0.4:
            return f"Moderate variance: {num_samples} samples produced {unique_responses} different responses"
        else:
            return f"High variance: {num_samples} samples produced {unique_responses} very different responses"


# Tradeoffs:
# - Pros: Measures consistency, important for reliability
# - Cons: Requires multiple runs (costly), similarity heuristic may miss semantic differences
# - Use when: Need deterministic behavior, testing with temperature=0, regression testing

