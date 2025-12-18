# Evaluation Runner Summary

## Overview

Deterministic evaluation runner for LLM evaluation framework with regression detection and CI integration.

## Execution Flow

```
┌─────────────────────────────────────┐
│ 1. Initialize Runner                 │
│    - Load dataset                    │
│    - Initialize model adapter        │
│    - Configure metrics               │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 2. Execute Evaluation Loop         │
│    For each test case:              │
│    ├── Generate response            │
│    ├── Compute metrics              │
│    └── Collect results              │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 3. Compute Summaries                │
│    - Metric statistics              │
│    - Pass/fail rates                │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 4. Save Results                     │
│    - Write JSON file                 │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 5. Regression Check (optional)      │
│    - Compare with baseline          │
│    - Detect regressions             │
│    - Fail CI if configured          │
└─────────────────────────────────────┘
```

## Result Schema

### Structure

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
      "prompt": "...",
      "response": "...",
      "expected": "...",
      "scores": {...},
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

## Example Output

See `examples/example_result.json` for complete example.

## Regression Detection

### Algorithm

1. **Load Baseline**: Read baseline run JSON
2. **Compare Metrics**: For each metric:
   - Extract mean scores
   - Calculate delta: `current - baseline`
   - Check threshold: `delta < -threshold`
3. **Severity Classification**:
   - **Critical**: `abs(delta) > threshold * 2`
   - **Warning**: `abs(delta) > threshold`
   - **None**: No regression
4. **CI Failure**: If critical regression and `fail_on_regression=True`, raise exception

### Example Regression Result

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

## Usage

### Python API

```python
from src.core import EvaluationRunner, ComprehensiveDataset
from src.backends import MockBackend
from src.metrics.reliability import FaithfulnessMetric

dataset = ComprehensiveDataset("datasets/example.json")
model = MockBackend({"response": "Hello"})
metrics = [FaithfulnessMetric()]

runner = EvaluationRunner(
    dataset=dataset,
    model=model,
    metrics=metrics,
    output_dir=Path("results")
)

# Run evaluation
result = runner.run()

# Check regression
regression_result = runner.check_regression(
    baseline_run_id="run_20240101_120000",
    regression_thresholds={"Faithfulness": 0.05},
    fail_on_regression=True
)
```

### CLI

```bash
# Basic evaluation
llm-eval-runner run \
  --config configs/eval.yaml \
  --dataset datasets/test.json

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

## CI/CD Integration

### GitHub Actions

```yaml
name: LLM Evaluation

on: [push, pull_request]

jobs:
  evaluate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
      - run: pip install -e .
      - run: |
          llm-eval-runner run \
            --config configs/eval.yaml \
            --dataset datasets/test.json \
            --baseline run_20240101_120000 \
            --check-regression \
            --fail-on-regression
```

### Exit Codes

- `0`: Success, no regressions
- `1`: Failure (error or regression detected)

## Deterministic Execution

Ensured by:
1. **Fixed Order**: Process test cases in dataset order
2. **Seed Control**: Set random seed if model supports it
3. **Temperature**: Default to 0.0 for deterministic generation
4. **Sequential**: No parallelism (no race conditions)

## CLI-Friendly Features

- ✅ Exit codes (0 = success, 1 = failure)
- ✅ Progress output during execution
- ✅ Structured JSON results
- ✅ Clear error messages
- ✅ Human-readable regression reports
- ✅ Configurable thresholds

