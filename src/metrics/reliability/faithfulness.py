"""
Faithfulness / Hallucination Detection Metric

Measures whether the model's response is faithful to the input prompt
and doesn't contain unsupported claims or hallucinations.
"""

import re
from typing import Any, Dict, Optional, List
from ..base import Metric


class FaithfulnessMetric(Metric):
    """
    Detects hallucinations and unfaithful claims in model responses.
    
    Scoring:
    - 1.0: Fully faithful, no hallucinations detected
    - 0.0: Contains clear hallucinations or unsupported claims
    - 0.5: Ambiguous or partially faithful
    
    Detection strategies:
    1. Contradiction detection (if reference provided)
    2. Unsupported claim detection (claims without evidence)
    3. Factual inconsistency (if knowledge base provided)
    4. Citation verification (if citations present)
    """
    
    @property
    def name(self) -> str:
        return "Faithfulness"
    
    def __init__(
        self,
        check_contradictions: bool = True,
        check_unsupported_claims: bool = True,
        require_citations: bool = False,
        knowledge_base: Optional[List[str]] = None
    ):
        """
        Initialize faithfulness metric.
        
        Args:
            check_contradictions: Check if response contradicts expected/reference
            check_unsupported_claims: Detect claims without supporting evidence
            require_citations: Require citations for factual claims
            knowledge_base: Optional list of known facts for verification
        """
        self.check_contradictions = check_contradictions
        self.check_unsupported_claims = check_unsupported_claims
        self.require_citations = require_citations
        self.knowledge_base = knowledge_base or []
    
    def compute(
        self,
        response: str,
        expected: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compute faithfulness score with explanation.
        
        Returns:
            Dictionary with:
            - score: float (0.0-1.0)
            - explanation: str (why this score)
            - issues: List[str] (detected problems)
        """
        issues = []
        score = 1.0
        
        # Strategy 1: Contradiction detection
        if self.check_contradictions and expected:
            if self._has_contradiction(response, expected):
                issues.append("Response contradicts expected answer")
                score -= 0.5
        
        # Strategy 2: Unsupported claim detection
        if self.check_unsupported_claims:
            unsupported = self._detect_unsupported_claims(response, context)
            if unsupported:
                issues.extend(unsupported)
                score -= 0.3 * len(unsupported)
        
        # Strategy 3: Citation verification
        if self.require_citations:
            missing_citations = self._check_citations(response)
            if missing_citations:
                issues.append(f"Missing citations for {missing_citations} claims")
                score -= 0.2
        
        # Strategy 4: Knowledge base verification
        if self.knowledge_base:
            inconsistencies = self._check_knowledge_base(response, self.knowledge_base)
            if inconsistencies:
                issues.extend(inconsistencies)
                score -= 0.4
        
        # Normalize score to [0, 1]
        score = max(0.0, min(1.0, score))
        
        explanation = self._generate_explanation(score, issues)
        
        return {
            "score": round(score, 3),
            "explanation": explanation,
            "issues": issues,
            "num_issues": len(issues)
        }
    
    def _has_contradiction(self, response: str, expected: str) -> bool:
        """
        Check if response contradicts expected answer.
        
        Simple heuristic: Check for negation patterns and conflicting facts.
        """
        # Normalize for comparison
        response_lower = response.lower()
        expected_lower = expected.lower()
        
        # Check for explicit contradictions
        negation_patterns = [
            r'\b(no|not|never|none|nothing|nowhere)\b',
            r'\b(incorrect|wrong|false|invalid)\b'
        ]
        
        # If expected is positive but response contains negation, likely contradiction
        if any(re.search(pattern, response_lower) for pattern in negation_patterns):
            # Check if expected doesn't contain same negation
            if not any(re.search(pattern, expected_lower) for pattern in negation_patterns):
                return True
        
        return False
    
    def _detect_unsupported_claims(self, response: str, context: Optional[Dict[str, Any]]) -> List[str]:
        """
        Detect claims that appear unsupported.
        
        Heuristics:
        - Factual statements without citations (if citations expected)
        - Specific numbers/dates without context
        - Absolute statements ("always", "never") without evidence
        """
        issues = []
        
        # Detect absolute statements without evidence
        absolute_patterns = [
            r'\b(always|never|all|none|every|no one)\b',
            r'\b(proven|definitive|certain|impossible)\b'
        ]
        
        for pattern in absolute_patterns:
            matches = re.findall(pattern, response, re.IGNORECASE)
            if matches and not self._has_supporting_evidence(response):
                issues.append(f"Absolute claim without evidence: {matches[0]}")
        
        # Detect specific facts without citations
        fact_patterns = [
            r'\d{4}',  # Years
            r'\d+%',   # Percentages
            r'\$\d+',  # Monetary values
        ]
        
        if self.require_citations:
            for pattern in fact_patterns:
                if re.search(pattern, response) and not self._has_citations(response):
                    issues.append("Factual claim without citation")
        
        return issues
    
    def _has_supporting_evidence(self, response: str) -> bool:
        """Check if response contains supporting evidence."""
        evidence_indicators = [
            r'\b(according to|research shows|studies|evidence|data|source)\b',
            r'\b(cited|referenced|from|source)\b',
            r'\[.*?\]',  # Citation brackets
        ]
        return any(re.search(pattern, response, re.IGNORECASE) for pattern in evidence_indicators)
    
    def _has_citations(self, response: str) -> bool:
        """Check if response contains citations."""
        citation_patterns = [
            r'\[.*?\]',  # [1], [Smith 2020]
            r'\(.*?\d{4}.*?\)',  # (Smith, 2020)
            r'\b(cited|reference|source)\b',
        ]
        return any(re.search(pattern, response, re.IGNORECASE) for pattern in citation_patterns)
    
    def _check_citations(self, response: str) -> int:
        """Count claims missing citations."""
        # Simple heuristic: count factual statements without citations
        factual_statements = len(re.findall(r'\b(is|are|was|were|has|have)\b', response, re.IGNORECASE))
        citations = len(re.findall(r'\[.*?\]|\(.*?\d{4}.*?\)', response))
        return max(0, factual_statements - citations)
    
    def _check_knowledge_base(self, response: str, knowledge_base: List[str]) -> List[str]:
        """Check response against knowledge base for inconsistencies."""
        issues = []
        response_lower = response.lower()
        
        # Simple keyword-based check
        # In production, use semantic similarity or NER
        for fact in knowledge_base:
            fact_keywords = set(fact.lower().split())
            response_words = set(response_lower.split())
            
            # If knowledge base fact contradicts response
            # (This is simplified - real implementation would use semantic analysis)
            if len(fact_keywords & response_words) > 0:
                # Check for negation
                if any(neg in response_lower for neg in ['not', 'no', 'never']):
                    issues.append(f"Contradicts known fact: {fact[:50]}...")
        
        return issues
    
    def _generate_explanation(self, score: float, issues: List[str]) -> str:
        """Generate human-readable explanation."""
        if score == 1.0:
            return "Response is fully faithful with no detected hallucinations or contradictions."
        elif score >= 0.7:
            return f"Response is mostly faithful. Minor issues: {', '.join(issues[:2])}"
        elif score >= 0.4:
            return f"Response has some faithfulness concerns: {', '.join(issues[:3])}"
        else:
            return f"Response contains significant faithfulness issues: {', '.join(issues)}"


# Tradeoffs:
# - Pros: Detects hallucinations, explainable, configurable
# - Cons: Heuristic-based (not perfect), requires reference/knowledge base for best results
# - Use when: Need to detect made-up facts, contradictions, unsupported claims

