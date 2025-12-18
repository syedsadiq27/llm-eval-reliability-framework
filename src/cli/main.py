"""CLI entry point."""

import argparse
import json
from pathlib import Path
from typing import Optional

from ..config import load_config, validate_config
from ..core import Evaluator, Registry
from ..regression import RegressionTracker, ResultComparator


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="LLM Evaluation & Reliability Framework")
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Evaluate command
    eval_parser = subparsers.add_parser("evaluate", help="Run evaluation")
    eval_parser.add_argument("--config", required=True, help="Path to config file")
    eval_parser.add_argument("--dataset", required=True, help="Path to dataset JSON file")
    eval_parser.add_argument("--output-dir", default="results", help="Output directory for results")
    eval_parser.add_argument("--run-name", help="Name for this evaluation run")
    
    # Compare command
    compare_parser = subparsers.add_parser("compare", help="Compare evaluation runs")
    compare_parser.add_argument("--baseline", help="Baseline run name (default: most recent)")
    compare_parser.add_argument("--current", required=True, help="Current run name")
    compare_parser.add_argument("--results-dir", default="results", help="Results directory")
    
    args = parser.parse_args()
    
    if args.command == "evaluate":
        run_evaluation(args)
    elif args.command == "compare":
        run_comparison(args)
    else:
        parser.print_help()


def run_evaluation(args):
    """Run evaluation from CLI."""
    # Load config
    config = load_config(args.config)
    validate_config(config)
    
    # Load dataset
    with open(args.dataset) as f:
        dataset = json.load(f)
    
    # Initialize backend
    backend_config = config["backend"]
    backend_name = backend_config.pop("name")
    backend_class = Registry.get_backend(backend_name)
    backend = backend_class(backend_config)
    
    # Initialize evaluator
    evaluator = Evaluator(
        backend=backend,
        metrics=config["metrics"],
        output_dir=Path(args.output_dir)
    )
    
    # Run evaluation
    results = evaluator.evaluate(dataset, run_name=args.run_name)
    
    print(f"Evaluation complete: {results['run_name']}")
    print(f"Results saved to: {args.output_dir}/{results['run_name']}.json")


def run_comparison(args):
    """Compare evaluation runs from CLI."""
    tracker = RegressionTracker(Path(args.results_dir))
    
    baseline = tracker.get_baseline(args.baseline)
    if not baseline:
        print("No baseline found")
        return
    
    current_file = Path(args.results_dir) / f"{args.current}.json"
    if not current_file.exists():
        print(f"Current run not found: {args.current}")
        return
    
    with open(current_file) as f:
        current = json.load(f)
    
    comparison = ResultComparator.compare(baseline, current)
    
    print(json.dumps(comparison, indent=2))


if __name__ == "__main__":
    main()

