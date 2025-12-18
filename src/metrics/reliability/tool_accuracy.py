"""
Tool Accuracy Metric

Measures accuracy of tool/function calls made by the model.
"""

from typing import Any, Dict, Optional, List
from ..base import Metric


class ToolAccuracyMetric(Metric):
    """
    Evaluates accuracy of tool/function calls.
    
    Scoring:
    - 1.0: All expected tools called correctly with correct arguments
    - 0.0: No expected tools called or all calls incorrect
    - 0.5: Partial tool usage
    
    Checks:
    1. Correct function names
    2. Correct arguments
    3. Required vs optional calls
    4. Extra/unexpected calls
    """
    
    @property
    def name(self) -> str:
        return "ToolAccuracy"
    
    def __init__(
        self,
        strict_argument_matching: bool = True,
        allow_extra_calls: bool = False,
        argument_tolerance: float = 0.0
    ):
        """
        Initialize tool accuracy metric.
        
        Args:
            strict_argument_matching: Require exact argument match
            allow_extra_calls: Allow calls beyond expected ones
            argument_tolerance: Tolerance for numeric argument differences
        """
        self.strict_argument_matching = strict_argument_matching
        self.allow_extra_calls = allow_extra_calls
        self.argument_tolerance = argument_tolerance
    
    def compute(
        self,
        response: str,
        expected: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compute tool accuracy score.
        
        Args:
            response: Model response (may contain tool calls)
            expected: Unused
            context: Must contain:
                - prompt: Original prompt
                - tool_calls: List of actual tool calls made
                - expected_tool_calls: List of expected tool calls
                
        Returns:
            Dictionary with score, explanation, and details
        """
        if not context:
            return {
                "score": 0.0,
                "explanation": "No context provided for tool call evaluation",
                "correct_calls": 0,
                "expected_calls": 0,
                "actual_calls": 0
            }
        
        expected_calls = context.get("expected_tool_calls", [])
        actual_calls = context.get("tool_calls", [])
        
        if not expected_calls:
            # No tools expected - check if any were called
            if actual_calls:
                return {
                    "score": 0.5 if self.allow_extra_calls else 0.0,
                    "explanation": f"No tools expected but {len(actual_calls)} called",
                    "correct_calls": 0,
                    "expected_calls": 0,
                    "actual_calls": len(actual_calls),
                    "extra_calls": len(actual_calls)
                }
            return {
                "score": 1.0,
                "explanation": "No tools expected, none called",
                "correct_calls": 0,
                "expected_calls": 0,
                "actual_calls": 0
            }
        
        # Evaluate each expected call
        correct_calls = 0
        incorrect_calls = []
        missing_calls = []
        
        for expected_call in expected_calls:
            expected_func = expected_call.get("function", "")
            expected_args = expected_call.get("arguments", {})
            required = expected_call.get("required", True)
            
            # Find matching actual call
            matching_call = self._find_matching_call(expected_func, expected_args, actual_calls)
            
            if matching_call:
                if self._arguments_match(expected_args, matching_call.get("arguments", {})):
                    correct_calls += 1
                else:
                    incorrect_calls.append({
                        "function": expected_func,
                        "expected_args": expected_args,
                        "actual_args": matching_call.get("arguments", {})
                    })
            else:
                if required:
                    missing_calls.append(expected_func)
        
        # Check for extra calls
        extra_calls = self._find_extra_calls(expected_calls, actual_calls)
        
        # Compute score
        total_expected = len(expected_calls)
        required_calls = sum(1 for c in expected_calls if c.get("required", True))
        
        if total_expected == 0:
            score = 1.0
        else:
            # Base score from correct calls
            score = correct_calls / total_expected
            
            # Penalize missing required calls
            if missing_calls:
                penalty = len(missing_calls) / required_calls
                score -= penalty * 0.5
            
            # Penalize incorrect arguments
            if incorrect_calls:
                penalty = len(incorrect_calls) / total_expected
                score -= penalty * 0.3
            
            # Penalize extra calls if not allowed
            if extra_calls and not self.allow_extra_calls:
                score -= len(extra_calls) * 0.1
        
        score = max(0.0, min(1.0, score))
        
        explanation = self._generate_explanation(
            score, correct_calls, total_expected, missing_calls, incorrect_calls, extra_calls
        )
        
        return {
            "score": round(score, 3),
            "explanation": explanation,
            "correct_calls": correct_calls,
            "expected_calls": total_expected,
            "actual_calls": len(actual_calls),
            "missing_calls": missing_calls,
            "incorrect_calls": len(incorrect_calls),
            "extra_calls": len(extra_calls) if extra_calls else 0
        }
    
    def _find_matching_call(
        self,
        expected_func: str,
        expected_args: Dict[str, Any],
        actual_calls: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Find actual call matching expected function."""
        for call in actual_calls:
            if call.get("function", "").lower() == expected_func.lower():
                return call
        return None
    
    def _arguments_match(self, expected: Dict[str, Any], actual: Dict[str, Any]) -> bool:
        """Check if arguments match."""
        if not self.strict_argument_matching:
            # Check if all expected keys present
            return all(key in actual for key in expected.keys())
        
        # Strict matching
        if set(expected.keys()) != set(actual.keys()):
            return False
        
        for key, expected_value in expected.items():
            actual_value = actual.get(key)
            
            # Handle numeric tolerance
            if isinstance(expected_value, (int, float)) and isinstance(actual_value, (int, float)):
                if abs(expected_value - actual_value) > self.argument_tolerance:
                    return False
            elif expected_value != actual_value:
                return False
        
        return True
    
    def _find_extra_calls(
        self,
        expected_calls: List[Dict[str, Any]],
        actual_calls: List[Dict[str, Any]]
    ) -> List[str]:
        """Find calls that weren't expected."""
        expected_funcs = {c.get("function", "").lower() for c in expected_calls}
        extra = []
        
        for call in actual_calls:
            func = call.get("function", "").lower()
            if func not in expected_funcs:
                extra.append(call.get("function", ""))
        
        return extra
    
    def _generate_explanation(
        self,
        score: float,
        correct: int,
        total: int,
        missing: List[str],
        incorrect: List[Dict],
        extra: List[str]
    ) -> str:
        """Generate explanation."""
        if score == 1.0:
            return f"All {total} expected tool calls made correctly."
        elif score >= 0.7:
            parts = [f"{correct}/{total} calls correct"]
            if missing:
                parts.append(f"missing: {', '.join(missing)}")
            return ". ".join(parts) + "."
        elif score >= 0.4:
            parts = [f"{correct}/{total} calls correct"]
            if missing:
                parts.append(f"missing: {', '.join(missing)}")
            if incorrect:
                parts.append(f"{len(incorrect)} with wrong arguments")
            return ". ".join(parts) + "."
        else:
            parts = [f"Only {correct}/{total} calls correct"]
            if missing:
                parts.append(f"missing: {', '.join(missing)}")
            if extra:
                parts.append(f"unexpected: {', '.join(extra)}")
            return ". ".join(parts) + "."


# Tradeoffs:
# - Pros: Explicit tool call validation, configurable strictness
# - Cons: Requires structured tool call data, may be too strict for some use cases
# - Use when: Evaluating function-calling models, API integrations

