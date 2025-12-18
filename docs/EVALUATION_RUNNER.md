# Evaluation Runner Documentation

## Overview

The `EvaluationRunner` provides a deterministic, production-ready evaluation execution system with:
- Controlled execution loop
- Structured result output
- Regression detection
- CI failure support

## Execution Flow

```
1. Initialize Runner
   ├── Load dataset
   ├── Initialize model adapter
   ├── Configure metrics
   └── Set output directory

2. Execute Evaluation Loop
   ├── For each test case in dataset:
   │   ├── Generate response (deterministic)
   │   ├── Compute all metrics
   │   └── Collect results
   ├── Compute metric summaries
   └── Build result structure

3. Save Results
   └── Write JSON to output directory

4. Regression Check (optional)
   ├── Load baseline results
   ├── Compare metric summaries
   ├── Detect regressions
   └── Fail CI if configured
```

## Result Schema

### Complete Result Structure

```json
{
  "run_metadata": {
    "run_id": "run_20240101_120000",
    "timestamp": "2024-01-01T12:00:00",
    "dataset_name": "Example Dataset",
    "dataset_version": "1.0",
    "model_config": {...},
    "metrics": ["Faithfulness", "Relevance"],
    "total_tests": 10,
    "execution_time_seconds": 5.23
  },
  "test_results": [
    {
      "test_id": "test_001",
      "prompt": "What is 2+2?",
      "response": "4",
      "expected": "4",
      "scores": {
        "Faithfulness": {
          "score": 1.0,
          "explanation": "...",
          "issues": []
        },
        "Relevance": {
          "score": 0.95,
          "explanation": "...",
          "keyword_overlap": 0.8
        }
      },
      "metadata": {...}
    }
  ],
  "metric_summaries": [
    {
      "metric_name": "Faithfulness",
      "mean_score": 0.95,
      "min_score": 0.7,
      "max_score": 1.0,
      "median_score": 1.0,
      "passed_count": 9,
      "failed_count": 1,
      "total_count": 10,
      "pass_rate": 0.9
    }
  ],
  "summary": {...},
  "deterministic": true
}
```

## Example Output JSON

See `examples/example_result.json` for a complete example.

## Regression Detection

### How Regressions Are Detected

1. **Load Baseline**: Load baseline run results from JSON file
2. **Compare Metrics**: Compare mean scores for each metric
3. **Calculate Delta**: `delta = current_score - baseline_score`
4. **Check Threshold**: If `delta < -threshold`, regression detected
5. **Severity Classification**:
   - **Critical**: `abs(delta) > threshold * 2`
   - **Warning**: `abs(delta) > threshold` but not critical
   - **None**: No regression

### Regression Check Result

```json
{
  "baseline_run": "run_20240101_120000",
  "current_run": "run_20240102_120000",
  "regression_checks": [
    {
      "metric_name": "Faithfulness",
      "baseline_score": 0.95,
      "current_score": 0.88,
      "delta": -0.07,
      "threshold": 0.05,
      "severity": "critical",
      "has_regression": true
    }
  ],
  "has_regression": true,
  "has_critical_regression": true
}
```

### CI Failure

When `fail_on_regression=True` and critical regression detected:
- Raises `RegressionDetected` exception
- Exit code: 1
- Prints detailed regression report

## Usage

### Basic Evaluation

```python
from src.core import EvaluationRunner, ComprehensiveDataset
from src.backends import MockBackend
from src.metrics.reliability import FaithfulnessMetric, RelevanceMetric

# Load dataset
dataset = ComprehensiveDataset("datasets/example.json")

# Initialize model
model = MockBackend({"response": "Hello"})

# Configure metrics
metrics = [
    FaithfulnessMetric(),
    RelevanceMetric()
]

# Create runner
runner = EvaluationRunner(
    dataset=dataset,
    model=model,
    metrics=metrics,
    output_dir=Path("results")
)

# Run evaluation
result = runner.run()
```

### With Regression Check

```python
# Run evaluation
result = runner.run()

# Check regression
regression_result = runner.check_regression(
    baseline_run_id="run_20240101_120000",
    regression_thresholds={"Faithfulness": 0.05},
    fail_on_regression=True  # Fail CI on regression
)
```

### CLI Usage

```bash
# Run evaluation
llm-eval-runner run \
  --config configs/eval.yaml \
  --dataset datasets/test.json \
  --output-dir results

# With regression check
llm-eval-runner run \
  --config configs/eval.yaml \
  --dataset datasets/test.json \
  --baseline run_20240101_120000 \
  --check-regression

# CI mode (fails on regression)
llm-eval-runner run \
  --config configs/eval.yaml \
  --dataset datasets/test.json \
  --baseline run_20240101_120000 \
  --check-regression \
  --fail-on-regression
```

## Deterministic Execution

The runner ensures deterministic behavior by:

1. **Fixed Order**: Processes test cases in dataset order
2. **Seed Control**: Sets random seed if model supports it
3. **Temperature**: Defaults to 0.0 for deterministic generation
4. **No Parallelism**: Sequential execution (no race conditions)

## CLI-Friendly Features

- **Exit Codes**: 0 = success, 1 = failure
- **Progress Output**: Prints summary during execution
- **Structured Output**: JSON results for parsing
- **Error Messages**: Clear error messages with context
- **Regression Reports**: Human-readable regression summaries

## Integration with CI/CD

### GitHub Actions Example

```yaml
name: LLM Evaluation

on: [push, pull_request]

jobs:
  evaluate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.8'
      - run: pip install -e .
      - run: |
          llm-eval-runner run \
            --config configs/eval.yaml \
            --dataset datasets/test.json \
            --baseline run_20240101_120000 \
            --check-regression \
            --fail-on-regression
```

### GitLab CI Example

```yaml
evaluate:
  script:
    - pip install -e .
    - llm-eval-runner run \
        --config configs/eval.yaml \
        --dataset datasets/test.json \
        --baseline run_20240101_120000 \
        --check-regression \
        --fail-on-regression
```

## Best Practices

1. **Use Stable Run IDs**: Use meaningful run IDs (e.g., commit hash, date)
2. **Set Baselines**: Establish baseline runs for regression tracking
3. **Configure Thresholds**: Set appropriate regression thresholds per metric
4. **Monitor Trends**: Track metric trends over time
5. **Fail Fast**: Use `fail_on_regression=True` in CI/CD

