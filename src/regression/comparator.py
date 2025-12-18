"""Compare evaluation runs."""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional


class ResultComparator:
    """Compare evaluation results between runs."""
    
    @staticmethod
    def compare(baseline: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compare two evaluation runs.
        
        Args:
            baseline: Baseline evaluation results
            current: Current evaluation results
            
        Returns:
            Comparison report
        """
        baseline_scores = ResultComparator._aggregate_scores(baseline)
        current_scores = ResultComparator._aggregate_scores(current)
        
        comparison = {
            "baseline_run": baseline.get("run_name"),
            "current_run": current.get("run_name"),
            "metric_comparisons": {}
        }
        
        # Compare each metric
        all_metrics = set(baseline_scores.keys()) | set(current_scores.keys())
        for metric in all_metrics:
            baseline_val = baseline_scores.get(metric)
            current_val = current_scores.get(metric)
            
            comparison["metric_comparisons"][metric] = {
                "baseline": baseline_val,
                "current": current_val,
                "delta": current_val - baseline_val if (baseline_val is not None and current_val is not None) else None
            }
        
        return comparison
    
    @staticmethod
    def _aggregate_scores(results: Dict[str, Any]) -> Dict[str, float]:
        """Aggregate scores across all test cases."""
        metric_scores = {}
        
        for result in results.get("results", []):
            for metric_name, score in result.get("scores", {}).items():
                if metric_name not in metric_scores:
                    metric_scores[metric_name] = []
                
                # Handle boolean scores
                if isinstance(score, bool):
                    score = 1.0 if score else 0.0
                elif score is not None:
                    metric_scores[metric_name].append(score)
        
        # Average scores
        return {k: sum(v) / len(v) if v else None for k, v in metric_scores.items()}

