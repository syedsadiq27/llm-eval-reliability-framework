"""
Concrete implementations of core abstractions.

Provides default implementations that can be used directly or extended.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Iterator
from datetime import datetime

from .abstractions import (
    Dataset,
    ModelAdapter,
    Metric,
    Evaluator,
    EvaluationResult,
    TestCaseResult
)


# ============================================================================
# Dataset Implementation
# ============================================================================

class JsonDataset(Dataset):
    """
    Dataset loaded from a JSON file.
    
    Expected format:
        [
            {"id": "test_1", "prompt": "...", "expected": "...", ...},
            ...
        ]
    """
    
    def __init__(self, file_path: Path):
        """
        Initialize dataset from JSON file.
        
        Args:
            file_path: Path to JSON file containing test cases
        """
        self.file_path = Path(file_path)
        with open(self.file_path) as f:
            self._test_cases = json.load(f)
        
        if not isinstance(self._test_cases, list):
            raise ValueError("Dataset JSON must be a list of test cases")
        
        # Validate test cases
        for i, case in enumerate(self._test_cases):
            if not isinstance(case, dict):
                raise ValueError(f"Test case {i} must be a dictionary")
            if "prompt" not in case:
                raise ValueError(f"Test case {i} missing required 'prompt' field")
    
    def __iter__(self) -> Iterator[Dict[str, Any]]:
        """Iterate over test cases."""
        yield from self._test_cases
    
    def __len__(self) -> int:
        """Return number of test cases."""
        return len(self._test_cases)
    
    def get_test_case(self, index: int) -> Dict[str, Any]:
        """Get test case by index."""
        return self._test_cases[index]


class ListDataset(Dataset):
    """Dataset from a Python list of test cases."""
    
    def __init__(self, test_cases: List[Dict[str, Any]]):
        """
        Initialize dataset from list.
        
        Args:
            test_cases: List of test case dictionaries
        """
        self._test_cases = test_cases
        
        # Validate
        for i, case in enumerate(self._test_cases):
            if not isinstance(case, dict):
                raise ValueError(f"Test case {i} must be a dictionary")
            if "prompt" not in case:
                raise ValueError(f"Test case {i} missing required 'prompt' field")
    
    def __iter__(self) -> Iterator[Dict[str, Any]]:
        """Iterate over test cases."""
        yield from self._test_cases
    
    def __len__(self) -> int:
        """Return number of test cases."""
        return len(self._test_cases)
    
    def get_test_case(self, index: int) -> Dict[str, Any]:
        """Get test case by index."""
        return self._test_cases[index]


# ============================================================================
# Evaluator Implementation
# ============================================================================

class DefaultEvaluator(Evaluator):
    """
    Default evaluator implementation.
    
    Iterates through dataset, generates responses, computes metrics,
    and aggregates results into an EvaluationResult.
    """
    
    def evaluate(
        self,
        dataset: Dataset,
        model: ModelAdapter,
        metrics: List[Metric],
        run_id: Optional[str] = None,
        **kwargs
    ) -> EvaluationResult:
        """
        Run evaluation.
        
        Args:
            dataset: Dataset to evaluate
            model: Model adapter
            metrics: List of metrics to compute
            run_id: Optional run identifier (defaults to timestamp)
            **kwargs: Passed to model.generate()
            
        Returns:
            EvaluationResult with all test case results
        """
        run_id = run_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Collect test results
        test_results = []
        for test_case in dataset:
            test_id = test_case.get("id", f"test_{len(test_results)}")
            prompt = test_case["prompt"]
            expected = test_case.get("expected")
            metadata = {k: v for k, v in test_case.items() if k not in ["id", "prompt", "expected"]}
            
            # Generate response
            response = model.generate(prompt, **kwargs)
            
            # Compute metrics
            scores = {}
            for metric in metrics:
                score = metric.compute(response, expected, test_case)
                scores[metric.name] = score
            
            test_results.append(TestCaseResult(
                test_id=test_id,
                prompt=prompt,
                response=response,
                expected=expected,
                scores=scores,
                metadata=metadata
            ))
        
        # Compute summary statistics
        summary = self._compute_summary(test_results, metrics)
        
        return EvaluationResult(
            run_id=run_id,
            adapter_config=model.get_config(),
            metrics=[m.name for m in metrics],
            test_results=test_results,
            summary=summary
        )
    
    def _compute_summary(self, test_results: List[TestCaseResult], metrics: List[Metric]) -> Dict[str, Any]:
        """Compute aggregated statistics."""
        summary = {}
        
        for metric in metrics:
            metric_name = metric.name
            scores = [r.scores.get(metric_name) for r in test_results if metric_name in r.scores]
            
            # Filter out None values
            valid_scores = [s for s in scores if s is not None]
            
            if not valid_scores:
                continue
            
            # Compute statistics based on score type
            if all(isinstance(s, (int, float)) for s in valid_scores):
                summary[metric_name] = {
                    "mean": sum(valid_scores) / len(valid_scores),
                    "min": min(valid_scores),
                    "max": max(valid_scores),
                    "count": len(valid_scores)
                }
            elif all(isinstance(s, bool) for s in valid_scores):
                summary[metric_name] = {
                    "accuracy": sum(valid_scores) / len(valid_scores),
                    "count": len(valid_scores)
                }
            else:
                summary[metric_name] = {
                    "count": len(valid_scores),
                    "values": valid_scores
                }
        
        summary["total_tests"] = len(test_results)
        return summary

