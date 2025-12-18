"""
CLI interface for deterministic evaluation runner.

Supports:
- Running evaluations
- Regression checking
- CI failure on regression
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from ..config import load_config, validate_config
from ..core import (
    ComprehensiveDataset,
    JsonDataset,
    ListDataset,
    EvaluationRunner,
    RegressionDetected
)
from ..core.registry import Registry
from ..metrics.reliability import (
    FaithfulnessMetric,
    RelevanceMetric,
    ToolAccuracyMetric,
    LatencyMetric,
    DeterminismMetric
)


def create_metrics_from_config(config: dict) -> list:
    """Create metric instances from config."""
    metrics = []
    metric_classes = {
        "Faithfulness": FaithfulnessMetric,
        "Relevance": RelevanceMetric,
        "ToolAccuracy": ToolAccuracyMetric,
        "Latency": LatencyMetric,
        "Determinism": DeterminismMetric,
    }
    
    for metric_name in config.get("metrics", []):
        if metric_name in metric_classes:
            metric_class = metric_classes[metric_name]
            # Get metric-specific config if present
            metric_config = config.get("metric_configs", {}).get(metric_name, {})
            metrics.append(metric_class(**metric_config))
        else:
            # Try registry for other metrics
            try:
                metric_class = Registry.get_metric(metric_name)
                metrics.append(metric_class())
            except ValueError:
                print(f"Warning: Unknown metric '{metric_name}', skipping", file=sys.stderr)
    
    return metrics


def create_model_from_config(config: dict):
    """Create model adapter from config."""
    backend_config = config.get("model", config.get("backend", {}))
    backend_name = backend_config.get("name", "mock")
    
    # Remove name from config
    backend_params = {k: v for k, v in backend_config.items() if k != "name"}
    
    # Get backend class
    try:
        backend_class = Registry.get_backend(backend_name)
    except ValueError:
        # Fallback to mock
        from ..backends import MockBackend
        backend_class = MockBackend
    
    return backend_class(backend_params)


def load_dataset(dataset_path: Path) -> ComprehensiveDataset:
    """Load dataset from file."""
    if dataset_path.suffix in [".yaml", ".yml"]:
        return ComprehensiveDataset(dataset_path)
    elif dataset_path.suffix == ".json":
        # Check if it's comprehensive format or simple format
        with open(dataset_path) as f:
            data = json.load(f)
        if "dataset" in data:
            return ComprehensiveDataset(dataset_path)
        else:
            # Simple format - convert to ListDataset
            from ..core import ListDataset
            return ListDataset(data)
    else:
        raise ValueError(f"Unsupported dataset format: {dataset_path.suffix}")


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Deterministic LLM Evaluation Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run evaluation
  llm-eval-runner run --config configs/eval.yaml --dataset datasets/test.json
  
  # Run with regression check
  llm-eval-runner run --config configs/eval.yaml --dataset datasets/test.json \\
                     --baseline run_20240101_120000 --check-regression
  
  # CI mode (fails on regression)
  llm-eval-runner run --config configs/eval.yaml --dataset datasets/test.json \\
                     --baseline run_20240101_120000 --check-regression --fail-on-regression
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Run command
    run_parser = subparsers.add_parser("run", help="Run evaluation")
    run_parser.add_argument("--config", required=True, help="Path to config file")
    run_parser.add_argument("--dataset", required=True, help="Path to dataset file")
    run_parser.add_argument("--output-dir", default="results", help="Output directory")
    run_parser.add_argument("--run-id", help="Run ID (defaults to timestamp)")
    run_parser.add_argument("--baseline", help="Baseline run ID for regression check")
    run_parser.add_argument("--check-regression", action="store_true", help="Check for regressions")
    run_parser.add_argument("--fail-on-regression", action="store_true", help="Fail CI on regression")
    run_parser.add_argument("--regression-threshold", type=float, default=0.05, help="Regression threshold (default: 0.05)")
    run_parser.add_argument("--non-deterministic", action="store_true", help="Allow non-deterministic execution")
    
    args = parser.parse_args()
    
    if args.command == "run":
        exit_code = run_evaluation(args)
        sys.exit(exit_code)
    else:
        parser.print_help()
        sys.exit(1)


def run_evaluation(args) -> int:
    """Run evaluation with optional regression check."""
    try:
        # Load config
        config = load_config(args.config)
        validate_config(config)
        
        # Load dataset
        dataset_path = Path(args.dataset)
        if not dataset_path.exists():
            print(f"Error: Dataset file not found: {dataset_path}", file=sys.stderr)
            return 1
        
        dataset = load_dataset(dataset_path)
        
        # Create model
        model = create_model_from_config(config)
        
        # Create metrics
        metrics = create_metrics_from_config(config)
        if not metrics:
            print("Error: No valid metrics configured", file=sys.stderr)
            return 1
        
        # Create runner
        runner = EvaluationRunner(
            dataset=dataset,
            model=model,
            metrics=metrics,
            output_dir=Path(args.output_dir),
            run_id=args.run_id,
            deterministic=not args.non_deterministic
        )
        
        # Run evaluation
        print(f"Running evaluation: {runner.run_id}")
        print(f"Dataset: {len(dataset)} test cases")
        print(f"Metrics: {[m.name for m in metrics]}")
        
        result = runner.run()
        
        # Print summary
        print("\n" + "=" * 60)
        print("Evaluation Summary")
        print("=" * 60)
        print(f"Run ID: {result['run_metadata']['run_id']}")
        print(f"Total Tests: {result['run_metadata']['total_tests']}")
        print(f"Execution Time: {result['run_metadata']['execution_time_seconds']}s")
        print("\nMetric Summaries:")
        for ms in result["metric_summaries"]:
            print(f"  {ms['metric_name']}:")
            print(f"    Mean Score: {ms['mean_score']}")
            print(f"    Pass Rate: {ms['pass_rate']:.1%}")
            print(f"    Passed: {ms['passed_count']}/{ms['total_count']}")
        
        # Regression check
        if args.check_regression:
            if not args.baseline:
                print("\nWarning: --baseline required for regression check", file=sys.stderr)
                return 1
            
            print("\n" + "=" * 60)
            print("Regression Check")
            print("=" * 60)
            
            regression_thresholds = {
                metric.name: args.regression_threshold
                for metric in metrics
            }
            
            try:
                regression_result = runner.check_regression(
                    baseline_run_id=args.baseline,
                    regression_thresholds=regression_thresholds,
                    fail_on_regression=args.fail_on_regression
                )
                
                if regression_result["has_regression"]:
                    print("WARNING: Regression detected!")
                    for check in regression_result["regression_checks"]:
                        if check["has_regression"]:
                            print(f"  {check['metric_name']}: {check['baseline_score']} -> {check['current_score']} "
                                  f"(delta: {check['delta']}, severity: {check['severity']})")
                    
                    if args.fail_on_regression:
                        print("\nERROR: Failing CI due to regression", file=sys.stderr)
                        return 1
                else:
                    print("OK: No regressions detected")
                
            except RegressionDetected as e:
                print(str(e), file=sys.stderr)
                return 1
            except FileNotFoundError as e:
                print(f"Error: {e}", file=sys.stderr)
                return 1
        
        print(f"\nOK: Evaluation complete")
        print(f"Results saved to: {args.output_dir}/{runner.run_id}.json")
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    main()

