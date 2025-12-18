# CLI Guide

## Overview

Minimal CLI for running LLM evaluations with three commands: `run`, `compare`, and `report`.

## Commands

### 1. `run` - Execute Evaluation

Runs an evaluation on a dataset using configured model and metrics.

**What it does:**
- Loads config and dataset
- Executes evaluation loop
- Computes metrics for each test case
- Generates structured results
- Optionally checks for regressions

**Reads:**
- Config file (`--config`)
- Dataset file (`--dataset`)

**Writes:**
- Results JSON (`{output_dir}/{run_id}.json`)
- Optional JSON output (`--json-output`)

**Example:**
```bash
# Basic evaluation
llm-eval run --config configs/eval.yaml --dataset datasets/test.json

# With regression check
llm-eval run \
  --config configs/eval.yaml \
  --dataset datasets/test.json \
  --baseline run_20240101_120000 \
  --check-regression

# CI mode (fails on regression)
llm-eval run \
  --config configs/eval.yaml \
  --dataset datasets/test.json \
  --baseline run_20240101_120000 \
  --check-regression \
  --fail-on-regression

# Save JSON output
llm-eval run \
  --config configs/eval.yaml \
  --dataset datasets/test.json \
  --json-output results/summary.json
```

**Output:**
- Console summary with metric statistics
- JSON file with complete results

---

### 2. `compare` - Compare Evaluation Runs

Compares two evaluation runs to detect changes.

**What it does:**
- Loads baseline and current run results
- Compares metric summaries
- Calculates deltas
- Generates comparison report

**Reads:**
- Baseline results JSON (`{results_dir}/{baseline}.json`)
- Current results JSON (`{results_dir}/{current}.json`)

**Writes:**
- Optional comparison JSON (`--output`)

**Example:**
```bash
# Compare two runs
llm-eval compare \
  --baseline run_20240101_120000 \
  --current run_20240102_120000

# Save comparison JSON
llm-eval compare \
  --baseline run_20240101_120000 \
  --current run_20240102_120000 \
  --output comparison.json
```

**Output:**
- Console summary with metric comparisons
- Optional JSON file with comparison data

---

### 3. `report` - Generate Evaluation Report

Generates a summary report for a single evaluation run.

**What it does:**
- Loads evaluation results
- Extracts key metrics
- Generates summary statistics
- Formats report

**Reads:**
- Results JSON (`{results_dir}/{run}.json`)

**Writes:**
- Optional report JSON (`--output`)

**Example:**
```bash
# Generate report
llm-eval report --run run_20240101_120000

# Save report JSON
llm-eval report \
  --run run_20240101_120000 \
  --output report.json
```

**Output:**
- Console summary with key metrics
- Optional JSON file with report data

---

## Command Reference

### Common Options

- `--verbose, -v`: Verbose output (show stack traces on errors)

### `run` Options

| Option | Required | Default | Description |
|--------|----------|---------|-------------|
| `--config` | Yes | - | Path to config file |
| `--dataset` | Yes | - | Path to dataset file |
| `--output-dir` | No | `results` | Output directory for results |
| `--run-id` | No | Auto-generated | Run ID |
| `--baseline` | No | - | Baseline run ID for regression check |
| `--check-regression` | No | False | Check for regressions |
| `--fail-on-regression` | No | False | Fail on regression (CI mode) |
| `--regression-threshold` | No | `0.05` | Regression threshold |
| `--non-deterministic` | No | False | Allow non-deterministic execution |
| `--json-output` | No | - | Save JSON output to file |

### `compare` Options

| Option | Required | Default | Description |
|--------|----------|---------|-------------|
| `--baseline` | Yes | - | Baseline run ID |
| `--current` | Yes | - | Current run ID |
| `--results-dir` | No | `results` | Results directory |
| `--output` | No | - | Save comparison JSON to file |

### `report` Options

| Option | Required | Default | Description |
|--------|----------|---------|-------------|
| `--run` | Yes | - | Run ID |
| `--results-dir` | No | `results` | Results directory |
| `--output` | No | - | Save report JSON to file |

---

## File Structure

```
project/
├── configs/
│   └── eval.yaml          # Config file (read by run)
├── datasets/
│   └── test.json          # Dataset file (read by run)
├── results/
│   ├── run_20240101.json  # Results JSON (written by run)
│   ├── run_20240102.json  # Results JSON (read by compare/report)
│   └── comparison.json    # Comparison JSON (written by compare)
└── report.json            # Report JSON (written by report)
```

---

## Exit Codes

- `0`: Success
- `1`: Error or failure (regression detected in CI mode)

---

## Examples

### Basic Workflow

```bash
# 1. Run evaluation
llm-eval run \
  --config configs/eval.yaml \
  --dataset datasets/test.json \
  --run-id baseline_run

# 2. Make changes, run again
llm-eval run \
  --config configs/eval.yaml \
  --dataset datasets/test.json \
  --run-id current_run

# 3. Compare runs
llm-eval compare \
  --baseline baseline_run \
  --current current_run

# 4. Generate report
llm-eval report --run current_run
```

### CI/CD Integration

```bash
# In CI pipeline
llm-eval run \
  --config configs/eval.yaml \
  --dataset datasets/test.json \
  --baseline baseline_run \
  --check-regression \
  --fail-on-regression
```

### Batch Processing

```bash
# Run multiple evaluations
for dataset in datasets/*.json; do
  llm-eval run \
    --config configs/eval.yaml \
    --dataset "$dataset" \
    --run-id "run_$(basename $dataset .json)"
done

# Compare all to baseline
for run in results/run_*.json; do
  run_id=$(basename $run .json)
  llm-eval compare \
    --baseline baseline_run \
    --current "$run_id" \
    --output "comparisons/${run_id}.json"
done
```

---

## Output Formats

### Console Summary

All commands print a human-readable summary to stdout:

```
============================================================
Evaluation Summary
============================================================
Run ID: run_20240101_120000
Total Tests: 10
Execution Time: 5.23s

Metric Summaries:
  Faithfulness:
    Mean: 0.950
    Pass Rate: 90.0% (9/10)
  Relevance:
    Mean: 0.920
    Pass Rate: 100.0% (10/10)
```

### JSON Output

All commands can output structured JSON:

- **run**: Complete evaluation results
- **compare**: Comparison data with deltas
- **report**: Summary report with key metrics

JSON files are always indented (2 spaces) for readability.

