"""
Minimal CLI for LLM Evaluation Framework.

Commands:
- run: Execute evaluation
- compare: Compare evaluation runs
- report: Generate evaluation report
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from ..config import load_config, validate_config
from ..core import (
    ComprehensiveDataset,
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
            metric_config = config.get("metric_configs", {}).get(metric_name, {})
            metrics.append(metric_class(**metric_config))
        else:
            try:
                metric_class = Registry.get_metric(metric_name)
                metrics.append(metric_class())
            except ValueError:
                print(f"Warning: Unknown metric '{metric_name}'", file=sys.stderr)
    
    return metrics


def create_model_from_config(config: dict):
    """Create model adapter from config."""
    backend_config = config.get("model", config.get("backend", {}))
    backend_name = backend_config.get("name", "mock")
    backend_params = {k: v for k, v in backend_config.items() if k != "name"}
    
    try:
        backend_class = Registry.get_backend(backend_name)
    except ValueError:
        from ..backends import MockBackend
        backend_class = MockBackend
    
    return backend_class(backend_params)


def load_dataset(dataset_path: Path) -> ComprehensiveDataset:
    """Load dataset from file."""
    if dataset_path.suffix in [".yaml", ".yml", ".json"]:
        return ComprehensiveDataset(dataset_path)
    else:
        raise ValueError(f"Unsupported dataset format: {dataset_path.suffix}")


def cmd_run(args):
    """
    Run evaluation.
    
    Reads:
    - Config file (--config)
    - Dataset file (--dataset)
    
    Writes:
    - Results JSON (--output-dir/{run_id}.json)
    """
    try:
        # Load config
        config = load_config(args.config)
        validate_config(config)
        
        # Load dataset
        dataset_path = Path(args.dataset)
        if not dataset_path.exists():
            print(f"Error: Dataset not found: {dataset_path}", file=sys.stderr)
            return 1
        
        dataset = load_dataset(dataset_path)
        
        # Create model and metrics
        model = create_model_from_config(config)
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
        
        # Print console summary
        print("\n" + "=" * 60)
        print("Evaluation Summary")
        print("=" * 60)
        print(f"Run ID: {result['run_metadata']['run_id']}")
        print(f"Total Tests: {result['run_metadata']['total_tests']}")
        print(f"Execution Time: {result['run_metadata']['execution_time_seconds']}s")
        print("\nMetric Summaries:")
        for ms in result["metric_summaries"]:
            print(f"  {ms['metric_name']}:")
            print(f"    Mean: {ms['mean_score']:.3f}")
            print(f"    Pass Rate: {ms['pass_rate']:.1%} ({ms['passed_count']}/{ms['total_count']})")
        
        # Regression check if requested
        if args.check_regression and args.baseline:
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
                                  f"(delta: {check['delta']:.3f}, severity: {check['severity']})")
                    
                    if args.fail_on_regression:
                        print("\nERROR: Failing due to regression", file=sys.stderr)
                        return 1
                else:
                    print("OK: No regressions detected")
                    
            except RegressionDetected as e:
                print(str(e), file=sys.stderr)
                return 1
            except FileNotFoundError as e:
                print(f"Error: {e}", file=sys.stderr)
                return 1
        
        # Output JSON if requested
        if args.json_output:
            with open(args.json_output, "w") as f:
                json.dump(result, f, indent=2)
            print(f"\nJSON output saved to: {args.json_output}")
        
        print(f"\nResults saved to: {args.output_dir}/{runner.run_id}.json")
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


def cmd_compare(args):
    """
    Compare two evaluation runs.
    
    Reads:
    - Baseline results JSON (--baseline)
    - Current results JSON (--current)
    
    Writes:
    - Comparison JSON (--output, optional)
    """
    try:
        results_dir = Path(args.results_dir)
        
        baseline_file = results_dir / f"{args.baseline}.json"
        current_file = results_dir / f"{args.current}.json"
        
        if not baseline_file.exists():
            print(f"Error: Baseline not found: {baseline_file}", file=sys.stderr)
            return 1
        if not current_file.exists():
            print(f"Error: Current run not found: {current_file}", file=sys.stderr)
            return 1
        
        with open(baseline_file) as f:
            baseline = json.load(f)
        with open(current_file) as f:
            current = json.load(f)
        
        # Compare metric summaries
        comparison = {
            "baseline_run": args.baseline,
            "current_run": args.current,
            "metric_comparisons": []
        }
        
        baseline_summaries = {ms["metric_name"]: ms for ms in baseline.get("metric_summaries", [])}
        current_summaries = {ms["metric_name"]: ms for ms in current.get("metric_summaries", [])}
        
        all_metrics = set(baseline_summaries.keys()) | set(current_summaries.keys())
        
        for metric_name in sorted(all_metrics):
            baseline_ms = baseline_summaries.get(metric_name)
            current_ms = current_summaries.get(metric_name)
            
            if not baseline_ms or not current_ms:
                continue
            
            baseline_score = baseline_ms["mean_score"]
            current_score = current_ms["mean_score"]
            delta = current_score - baseline_score
            
            comparison["metric_comparisons"].append({
                "metric_name": metric_name,
                "baseline_score": baseline_score,
                "current_score": current_score,
                "delta": round(delta, 3),
                "baseline_pass_rate": baseline_ms["pass_rate"],
                "current_pass_rate": current_ms["pass_rate"]
            })
        
        # Print console summary
        print("=" * 60)
        print("Comparison Summary")
        print("=" * 60)
        print(f"Baseline: {args.baseline}")
        print(f"Current: {args.current}")
        print("\nMetric Comparisons:")
        for comp in comparison["metric_comparisons"]:
            delta_str = f"{comp['delta']:+.3f}"
            print(f"  {comp['metric_name']}:")
            print(f"    Score: {comp['baseline_score']:.3f} -> {comp['current_score']:.3f} ({delta_str})")
            print(f"    Pass Rate: {comp['baseline_pass_rate']:.1%} -> {comp['current_pass_rate']:.1%}")
        
        # Save JSON if requested
        if args.output:
            with open(args.output, "w") as f:
                json.dump(comparison, f, indent=2)
            print(f"\nComparison saved to: {args.output}")
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


def cmd_report(args):
    """
    Generate evaluation report.
    
    Reads:
    - Results JSON (--run)
    
    Writes:
    - Report JSON (--output, optional)
    """
    try:
        results_dir = Path(args.results_dir)
        run_file = results_dir / f"{args.run}.json"
        
        if not run_file.exists():
            print(f"Error: Run not found: {run_file}", file=sys.stderr)
            return 1
        
        with open(run_file) as f:
            result = json.load(f)
        
        # Generate report
        report = {
            "run_id": result["run_metadata"]["run_id"],
            "timestamp": result["run_metadata"]["timestamp"],
            "dataset_name": result["run_metadata"]["dataset_name"],
            "total_tests": result["run_metadata"]["total_tests"],
            "execution_time": result["run_metadata"]["execution_time_seconds"],
            "metrics": [],
            "test_summary": {
                "total": result["run_metadata"]["total_tests"],
                "passed": 0,
                "failed": 0
            }
        }
        
        # Process metric summaries
        for ms in result.get("metric_summaries", []):
            report["metrics"].append({
                "name": ms["metric_name"],
                "mean_score": ms["mean_score"],
                "pass_rate": ms["pass_rate"],
                "passed": ms["passed_count"],
                "failed": ms["failed_count"]
            })
            
            # Count overall pass/fail (using first metric)
            if not report["test_summary"]["total"]:
                report["test_summary"]["passed"] = ms["passed_count"]
                report["test_summary"]["failed"] = ms["failed_count"]
        
        # Print console summary
        print("=" * 60)
        print("Evaluation Report")
        print("=" * 60)
        print(f"Run ID: {report['run_id']}")
        print(f"Dataset: {report['dataset_name']}")
        print(f"Total Tests: {report['total_tests']}")
        print(f"Execution Time: {report['execution_time']}s")
        print("\nMetrics:")
        for metric in report["metrics"]:
            print(f"  {metric['name']}:")
            print(f"    Mean Score: {metric['mean_score']:.3f}")
            print(f"    Pass Rate: {metric['pass_rate']:.1%}")
            print(f"    Passed: {metric['passed']}/{metric['passed'] + metric['failed']}")
        
        # Save JSON if requested
        if args.output:
            with open(args.output, "w") as f:
                json.dump(report, f, indent=2)
            print(f"\nReport saved to: {args.output}")
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="LLM Evaluation Framework CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run evaluation
  llm-eval run --config config.yaml --dataset data.json
  
  # Run with regression check
  llm-eval run --config config.yaml --dataset data.json \\
               --baseline run_20240101 --check-regression
  
  # Compare runs
  llm-eval compare --baseline run_20240101 --current run_20240102
  
  # Generate report
  llm-eval report --run run_20240101
        """
    )
    
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Run command
    run_parser = subparsers.add_parser("run", help="Run evaluation")
    run_parser.add_argument("--config", required=True, help="Config file path")
    run_parser.add_argument("--dataset", required=True, help="Dataset file path")
    run_parser.add_argument("--output-dir", default="results", help="Output directory")
    run_parser.add_argument("--run-id", help="Run ID (defaults to timestamp)")
    run_parser.add_argument("--baseline", help="Baseline run ID for regression check")
    run_parser.add_argument("--check-regression", action="store_true", help="Check for regressions")
    run_parser.add_argument("--fail-on-regression", action="store_true", help="Fail on regression")
    run_parser.add_argument("--regression-threshold", type=float, default=0.05, help="Regression threshold")
    run_parser.add_argument("--non-deterministic", action="store_true", help="Allow non-deterministic execution")
    run_parser.add_argument("--json-output", help="Save JSON output to file")
    
    # Compare command
    compare_parser = subparsers.add_parser("compare", help="Compare evaluation runs")
    compare_parser.add_argument("--baseline", required=True, help="Baseline run ID")
    compare_parser.add_argument("--current", required=True, help="Current run ID")
    compare_parser.add_argument("--results-dir", default="results", help="Results directory")
    compare_parser.add_argument("--output", help="Save comparison JSON to file")
    
    # Report command
    report_parser = subparsers.add_parser("report", help="Generate evaluation report")
    report_parser.add_argument("--run", required=True, help="Run ID")
    report_parser.add_argument("--results-dir", default="results", help="Results directory")
    report_parser.add_argument("--output", help="Save report JSON to file")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # Execute command
    if args.command == "run":
        return cmd_run(args)
    elif args.command == "compare":
        return cmd_compare(args)
    elif args.command == "report":
        return cmd_report(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())

