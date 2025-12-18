"""
Deterministic Evaluation Runner

Orchestrates evaluation execution with deterministic behavior, structured results,
and regression detection capabilities.
"""

import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict

from .abstractions import Dataset, ModelAdapter, Metric, EvaluationResult, TestCaseResult
from .implementations import DefaultEvaluator


@dataclass
class RunMetadata:
    """Metadata for an evaluation run."""
    run_id: str
    timestamp: str
    dataset_name: str
    dataset_version: Optional[str]
    model_config: Dict[str, Any]
    metrics: List[str]
    total_tests: int
    execution_time_seconds: float


@dataclass
class MetricSummary:
    """Summary statistics for a metric."""
    metric_name: str
    mean_score: float
    min_score: float
    max_score: float
    median_score: float
    passed_count: int
    failed_count: int
    total_count: int
    pass_rate: float


@dataclass
class RegressionCheck:
    """Regression detection result."""
    has_regression: bool
    metric_name: str
    baseline_score: float
    current_score: float
    delta: float
    threshold: float
    severity: str  # "critical", "warning", "none"


class EvaluationRunner:
    """
    Deterministic evaluation runner with regression detection.
    
    Features:
    - Deterministic execution (fixed order, seed control)
    - Structured result output
    - Regression comparison
    - CI failure support
    """
    
    def __init__(
        self,
        dataset: Dataset,
        model: ModelAdapter,
        metrics: List[Metric],
        output_dir: Path = Path("results"),
        run_id: Optional[str] = None,
        deterministic: bool = True
    ):
        """
        Initialize evaluation runner.
        
        Args:
            dataset: Dataset to evaluate
            model: Model adapter
            metrics: List of metrics to compute
            output_dir: Directory for saving results
            run_id: Optional run identifier (defaults to timestamp)
            deterministic: Ensure deterministic execution
        """
        self.dataset = dataset
        self.model = model
        self.metrics = metrics
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.run_id = run_id or self._generate_run_id()
        self.deterministic = deterministic
        
        self.evaluator = DefaultEvaluator()
    
    def run(self, **model_kwargs) -> Dict[str, Any]:
        """
        Execute evaluation run.
        
        Args:
            **model_kwargs: Additional arguments passed to model.generate()
            
        Returns:
            Complete evaluation result dictionary
        """
        start_time = time.time()
        
        # Ensure deterministic execution
        if self.deterministic:
            # Set seed if model supports it
            if hasattr(self.model, 'set_seed'):
                self.model.set_seed(42)
            # Ensure temperature is 0 for deterministic behavior
            model_kwargs.setdefault('temperature', 0.0)
        
        # Run evaluation
        evaluation_result = self.evaluator.evaluate(
            dataset=self.dataset,
            model=self.model,
            metrics=self.metrics,
            run_id=self.run_id,
            **model_kwargs
        )
        
        execution_time = time.time() - start_time
        
        # Build comprehensive result structure
        result = self._build_result(
            evaluation_result=evaluation_result,
            execution_time=execution_time
        )
        
        # Save results
        self._save_results(result)
        
        return result
    
    def _build_result(
        self,
        evaluation_result: EvaluationResult,
        execution_time: float
    ) -> Dict[str, Any]:
        """Build comprehensive result structure."""
        # Extract dataset info
        dataset_info = {}
        if hasattr(self.dataset, 'get_dataset_info'):
            dataset_info = self.dataset.get_dataset_info()
        
        # Compute metric summaries
        metric_summaries = self._compute_metric_summaries(evaluation_result)
        
        # Build result structure
        result = {
            "run_metadata": {
                "run_id": self.run_id,
                "timestamp": datetime.now().isoformat(),
                "dataset_name": dataset_info.get("name", "unknown"),
                "dataset_version": dataset_info.get("version"),
                "model_config": evaluation_result.adapter_config,
                "metrics": [m.name for m in self.metrics],
                "total_tests": len(evaluation_result.test_results),
                "execution_time_seconds": round(execution_time, 2)
            },
            "test_results": [
                {
                    "test_id": tr.test_id,
                    "prompt": tr.prompt,
                    "response": tr.response,
                    "expected": tr.expected,
                    "scores": self._normalize_scores(tr.scores),
                    "metadata": tr.metadata
                }
                for tr in evaluation_result.test_results
            ],
            "metric_summaries": [
                {
                    "metric_name": ms.metric_name,
                    "mean_score": round(ms.mean_score, 3),
                    "min_score": round(ms.min_score, 3),
                    "max_score": round(ms.max_score, 3),
                    "median_score": round(ms.median_score, 3),
                    "passed_count": ms.passed_count,
                    "failed_count": ms.failed_count,
                    "total_count": ms.total_count,
                    "pass_rate": round(ms.pass_rate, 3)
                }
                for ms in metric_summaries
            ],
            "summary": evaluation_result.summary,
            "deterministic": self.deterministic
        }
        
        return result
    
    def _compute_metric_summaries(self, evaluation_result: EvaluationResult) -> List[MetricSummary]:
        """Compute summary statistics for each metric."""
        summaries = []
        
        for metric in self.metrics:
            metric_name = metric.name
            scores = []
            
            # Extract scores for this metric
            for test_result in evaluation_result.test_results:
                score = test_result.scores.get(metric_name)
                if score is not None:
                    # Handle dict scores (extract 'score' field if present)
                    if isinstance(score, dict) and 'score' in score:
                        score = score['score']
                    # Handle boolean scores
                    if isinstance(score, bool):
                        score = 1.0 if score else 0.0
                    if isinstance(score, (int, float)):
                        scores.append(float(score))
            
            if not scores:
                continue
            
            scores_sorted = sorted(scores)
            mean_score = sum(scores) / len(scores)
            min_score = min(scores)
            max_score = max(scores)
            median_score = scores_sorted[len(scores_sorted) // 2]
            
            # Count passed/failed (assuming threshold of 0.5)
            passed_count = sum(1 for s in scores if s >= 0.5)
            failed_count = len(scores) - passed_count
            pass_rate = passed_count / len(scores) if scores else 0.0
            
            summaries.append(MetricSummary(
                metric_name=metric_name,
                mean_score=mean_score,
                min_score=min_score,
                max_score=max_score,
                median_score=median_score,
                passed_count=passed_count,
                failed_count=failed_count,
                total_count=len(scores),
                pass_rate=pass_rate
            ))
        
        return summaries
    
    def _normalize_scores(self, scores: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize scores to ensure JSON serializability."""
        normalized = {}
        for key, value in scores.items():
            if isinstance(value, dict):
                normalized[key] = value
            elif isinstance(value, bool):
                normalized[key] = value
            elif isinstance(value, (int, float)):
                normalized[key] = round(float(value), 3)
            else:
                normalized[key] = str(value)
        return normalized
    
    def _save_results(self, result: Dict[str, Any]):
        """Save results to JSON file."""
        output_file = self.output_dir / f"{self.run_id}.json"
        with open(output_file, "w") as f:
            json.dump(result, f, indent=2)
    
    def _generate_run_id(self) -> str:
        """Generate deterministic run ID."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"run_{timestamp}"
    
    def check_regression(
        self,
        baseline_run_id: str,
        regression_thresholds: Optional[Dict[str, float]] = None,
        fail_on_regression: bool = False
    ) -> Dict[str, Any]:
        """
        Check for regressions compared to baseline run.
        
        Args:
            baseline_run_id: ID of baseline run to compare against
            regression_thresholds: Dict mapping metric names to thresholds (default: 0.05)
            fail_on_regression: If True, raise exception on regression
            
        Returns:
            Regression check results
            
        Raises:
            RegressionDetected: If regression detected and fail_on_regression=True
        """
        from ..regression import RegressionTracker, ResultComparator
        
        regression_thresholds = regression_thresholds or {}
        default_threshold = 0.05  # 5% degradation threshold
        
        # Load baseline and current results
        tracker = RegressionTracker(self.output_dir)
        baseline_file = self.output_dir / f"{baseline_run_id}.json"
        current_file = self.output_dir / f"{self.run_id}.json"
        
        if not baseline_file.exists():
            raise FileNotFoundError(f"Baseline run not found: {baseline_run_id}")
        if not current_file.exists():
            raise FileNotFoundError(f"Current run not found: {self.run_id}")
        
        with open(baseline_file) as f:
            baseline = json.load(f)
        with open(current_file) as f:
            current = json.load(f)
        
        # Compare metric summaries
        regression_checks = []
        has_critical_regression = False
        
        baseline_summaries = {ms["metric_name"]: ms for ms in baseline.get("metric_summaries", [])}
        current_summaries = {ms["metric_name"]: ms for ms in current.get("metric_summaries", [])}
        
        all_metrics = set(baseline_summaries.keys()) | set(current_summaries.keys())
        
        for metric_name in all_metrics:
            baseline_ms = baseline_summaries.get(metric_name)
            current_ms = current_summaries.get(metric_name)
            
            if not baseline_ms or not current_ms:
                continue
            
            baseline_score = baseline_ms["mean_score"]
            current_score = current_ms["mean_score"]
            delta = current_score - baseline_score
            
            threshold = regression_thresholds.get(metric_name, default_threshold)
            
            # Determine severity
            if delta < -threshold:
                severity = "critical" if abs(delta) > threshold * 2 else "warning"
                if severity == "critical":
                    has_critical_regression = True
            else:
                severity = "none"
            
            regression_checks.append({
                "metric_name": metric_name,
                "baseline_score": round(baseline_score, 3),
                "current_score": round(current_score, 3),
                "delta": round(delta, 3),
                "threshold": threshold,
                "severity": severity,
                "has_regression": severity != "none"
            })
        
        result = {
            "baseline_run": baseline_run_id,
            "current_run": self.run_id,
            "regression_checks": regression_checks,
            "has_regression": any(rc["has_regression"] for rc in regression_checks),
            "has_critical_regression": has_critical_regression
        }
        
        # Fail CI if regression detected
        if fail_on_regression and has_critical_regression:
            raise RegressionDetected(result)
        
        return result


class RegressionDetected(Exception):
    """Exception raised when regression is detected."""
    
    def __init__(self, regression_result: Dict[str, Any]):
        self.regression_result = regression_result
        message = self._format_message(regression_result)
        super().__init__(message)
    
    def _format_message(self, result: Dict[str, Any]) -> str:
        """Format regression message."""
        lines = ["Regression detected!"]
        lines.append(f"Baseline: {result['baseline_run']}")
        lines.append(f"Current: {result['current_run']}")
        lines.append("\nMetric regressions:")
        
        for check in result["regression_checks"]:
            if check["has_regression"]:
                lines.append(
                    f"  {check['metric_name']}: {check['baseline_score']} → {check['current_score']} "
                    f"(delta: {check['delta']}, severity: {check['severity']})"
                )
        
        return "\n".join(lines)

