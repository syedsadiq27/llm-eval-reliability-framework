# CLI Quick Reference

## Commands

### 1. `run` - Execute Evaluation

**What it does:**
- Runs evaluation on dataset
- Computes metrics
- Generates results
- Optionally checks regressions

**Reads:**
- `--config`: Config file (YAML/JSON)
- `--dataset`: Dataset file (JSON/YAML)

**Writes:**
- `{output_dir}/{run_id}.json`: Results JSON
- `--json-output`: Optional JSON output

**Examples:**
```bash
# Basic
llm-eval run --config config.yaml --dataset data.json

# With regression check
llm-eval run --config config.yaml --dataset data.json \
             --baseline run_20240101 --check-regression

# CI mode
llm-eval run --config config.yaml --dataset data.json \
             --baseline run_20240101 --check-regression --fail-on-regression
```

---

### 2. `compare` - Compare Runs

**What it does:**
- Compares two evaluation runs
- Calculates metric deltas
- Shows changes

**Reads:**
- `{results_dir}/{baseline}.json`: Baseline results
- `{results_dir}/{current}.json`: Current results

**Writes:**
- `--output`: Optional comparison JSON

**Examples:**
```bash
# Compare runs
llm-eval compare --baseline run_20240101 --current run_20240102

# Save comparison
llm-eval compare --baseline run_20240101 --current run_20240102 \
                 --output comparison.json
```

---

### 3. `report` - Generate Report

**What it does:**
- Generates summary report
- Extracts key metrics
- Shows statistics

**Reads:**
- `{results_dir}/{run}.json`: Results JSON

**Writes:**
- `--output`: Optional report JSON

**Examples:**
```bash
# Generate report
llm-eval report --run run_20240101

# Save report
llm-eval report --run run_20240101 --output report.json
```

---

## File Flow

```
run:
  config.yaml ──┐
                 ├──> results/run_20240101.json
  data.json ────┘

compare:
  results/run_20240101.json ──┐
                                ├──> comparison.json (optional)
  results/run_20240102.json ───┘

report:
  results/run_20240101.json ──> report.json (optional)
```

---

## Output

All commands output:
- **Console**: Human-readable summary
- **JSON**: Structured data (when `--output` or `--json-output` specified)

