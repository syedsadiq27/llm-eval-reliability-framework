"""Main evaluation orchestrator."""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from .backend import Backend
from .registry import Registry


class Evaluator:
    """Orchestrates evaluation runs."""
    
    def __init__(self, backend: Backend, metrics: List[str], output_dir: Optional[Path] = None):
        """
        Initialize evaluator.
        
        Args:
            backend: Backend instance for model inference
            metrics: List of metric names to compute
            output_dir: Directory for saving results
        """
        self.backend = backend
        self.metrics = [Registry.get_metric(name)() for name in metrics]
        self.output_dir = output_dir or Path("results")
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def evaluate(self, dataset: List[Dict[str, Any]], run_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Evaluate a dataset.
        
        Args:
            dataset: List of test cases with 'prompt' and optional 'expected' fields
            run_name: Optional name for this evaluation run
            
        Returns:
            Evaluation results dictionary
        """
        run_name = run_name or datetime.now().strftime("%Y%m%d_%H%M%S")
        results = {
            "run_name": run_name,
            "timestamp": datetime.now().isoformat(),
            "backend_config": self.backend.get_config(),
            "metrics": [m.__class__.__name__ for m in self.metrics],
            "results": []
        }
        
        for i, test_case in enumerate(dataset):
            prompt = test_case["prompt"]
            expected = test_case.get("expected")
            
            # Generate response
            response = self.backend.generate(prompt)
            
            # Compute metrics
            metric_scores = {}
            for metric in self.metrics:
                score = metric.compute(response, expected, test_case)
                metric_scores[metric.__class__.__name__] = score
            
            results["results"].append({
                "test_id": test_case.get("id", i),
                "prompt": prompt,
                "expected": expected,
                "response": response,
                "scores": metric_scores
            })
        
        # Save results
        output_file = self.output_dir / f"{run_name}.json"
        with open(output_file, "w") as f:
            json.dump(results, f, indent=2)
        
        return results

