# LLM Evaluation & Reliability Framework

A deterministic, production-grade framework for evaluating LLM reliability using structured metrics, regression detection, and CI/CD enforcement.

## ⚠️ **SHOWCASE REPOSITORY**
**This is a demonstration of production-grade ML infrastructure design and implementation. For questions or collaboration, please reach out via [LinkedIn](https://www.linkedin.com/in/syed-sadiq-0952ab8a/).**

## Tech Stack

[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=pydantic&logoColor=white)](https://pydantic.dev/)
[![YAML](https://img.shields.io/badge/YAML-CB171E?style=for-the-badge&logo=yaml&logoColor=white)](https://yaml.org/)
[![JSON](https://img.shields.io/badge/JSON-000000?style=for-the-badge&logo=json&logoColor=white)](https://www.json.org/)
[![CLI](https://img.shields.io/badge/CLI-000000?style=for-the-badge&logo=gnu-bash&logoColor=white)](https://en.wikipedia.org/wiki/Command-line_interface)

## Problem

Evaluating LLM reliability at scale requires:
- **Deterministic execution** for reproducible results
- **Structured metrics** beyond simple text matching
- **Regression detection** to prevent performance degradation
- **CI/CD integration** for automated quality gates
- **Model-agnostic design** to support multiple backends

Existing tools focus on prompt testing or LLM-as-judge evaluation, which are brittle and non-deterministic. This framework provides a systematic approach to reliability evaluation.

Determinism is enforced through fixed configs, controlled execution order, and explicit seeding where applicable.

## What This Framework Solves

- **Deterministic evaluation**: Same inputs produce same outputs
- **Structured metrics**: Faithfulness, relevance, tool accuracy, latency, determinism
- **Regression tracking**: Compare runs over time, detect degradation
- **CI/CD integration**: Fail builds on reliability regressions
- **Model-agnostic**: Works with any LLM backend via adapter pattern
- **Config-driven**: YAML/JSON configuration, no code changes needed

## What This Framework Does NOT Solve

- **Prompt engineering**: Not a prompt optimization tool
- **Model training**: No model fine-tuning or training capabilities
- **Real-time monitoring**: Not a production monitoring system
- **LLM-as-judge**: Uses rule-based metrics, not LLM evaluation
- **UI/dashboards**: CLI and JSON output only
- **Cloud dependencies**: Runs locally, no cloud services required

## Core Concepts

### Dataset

Test cases with prompts, expected behavior, and metadata. Supports flexible validation strategies (exact match, semantic similarity, regex, custom).

```json
{
  "dataset": {
    "test_cases": [
      {
        "id": "test_001",
        "prompt": "What is 2+2?",
        "expected_behavior": {
          "type": "exact_match",
          "value": "4"
        }
      }
    ]
  }
}
```

### Model Adapter

Model-agnostic interface for generating responses. Implementations handle API calls, local models, or mocks.

```python
class ModelAdapter(ABC):
    def generate(self, prompt: str, **kwargs) -> str
    def get_config(self) -> Dict[str, Any]
```

### Metrics

Evaluation metrics that return numeric scores (0.0-1.0) with explanations. Built-in metrics include faithfulness, relevance, tool accuracy, latency, and determinism.

```python
class Metric(ABC):
    def compute(self, response: str, expected: Optional[str] = None, 
                context: Optional[Dict[str, Any]] = None) -> Any
```

### Evaluation Runner

Deterministic execution engine that orchestrates evaluation, computes metrics, and generates structured results.

```python
runner = EvaluationRunner(dataset, model, metrics)
result = runner.run()
regression = runner.check_regression(baseline_run_id)
```

## Example Usage

### Basic Evaluation

```bash
# Run evaluation
llm-eval run \
  --config configs/eval.yaml \
  --dataset datasets/test.json

# Compare runs
llm-eval compare \
  --baseline run_20240101 \
  --current run_20240102

# Generate report
llm-eval report --run run_20240101
```

### Python API

```python
from src.core import EvaluationRunner, ComprehensiveDataset
from src.backends import MockBackend
from src.metrics.reliability import FaithfulnessMetric, RelevanceMetric

# Load dataset
dataset = ComprehensiveDataset("datasets/example.json")

# Initialize model
model = MockBackend({"response": "Hello"})

# Configure metrics
metrics = [FaithfulnessMetric(), RelevanceMetric()]

# Run evaluation
runner = EvaluationRunner(dataset, model, metrics)
result = runner.run()

# Check regression
regression = runner.check_regression(
    baseline_run_id="run_20240101",
    fail_on_regression=True
)
```

### CI/CD Integration

```yaml
# GitHub Actions
- name: Evaluate LLM
  run: |
    llm-eval run \
      --config configs/eval.yaml \
      --dataset datasets/test.json \
      --baseline baseline_run \
      --check-regression \
      --fail-on-regression
```

## Why This Is Different from Prompt Testing Tools

| Aspect | Prompt Testing Tools | This Framework |
|--------|---------------------|----------------|
| **Focus** | Prompt optimization | Reliability evaluation |
| **Determinism** | Non-deterministic | Deterministic by default |
| **Metrics** | Text matching, LLM-as-judge | Structured, rule-based metrics |
| **Regression** | Manual comparison | Automated regression detection |
| **CI/CD** | Not designed for CI | Built for CI/CD integration |
| **Model Support** | Single provider | Model-agnostic via adapters |
| **Output** | Dashboards, reports | JSON + console summary |

Prompt testing tools help optimize prompts through iterative testing. This framework evaluates reliability through structured metrics and regression tracking, designed for production systems where consistency and reproducibility matter.

## Architecture

```
┌─────────────┐
│   Dataset   │  Test cases with expected behavior
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Runner    │  Deterministic execution
└──────┬──────┘
       │
       ├──► Model Adapter ──► LLM Backend
       │
       └──► Metrics ──► Scores + Explanations
       │
       ▼
┌─────────────┐
│   Results   │  JSON + Regression Detection
└─────────────┘
```

## Installation

```bash
pip install -e .
```

## Requirements

- Python 3.8+ (chosen for compatibility with common CI environments)
- pydantic >= 2.0.0
- pyyaml >= 6.0

## Project Structure

```
llm-eval-reliability-framework/
├── src/
│   ├── core/           # Core abstractions and runner
│   ├── metrics/        # Evaluation metrics
│   ├── backends/       # Model adapters
│   ├── config/         # Configuration management
│   └── cli/            # CLI interface
├── datasets/           # Evaluation datasets
├── configs/            # Configuration files
├── results/            # Evaluation results
└── docs/               # Documentation
```

## Documentation

**Main Documentation:**
- [Core Abstractions](docs/ABSTRACTIONS.md) - Framework interfaces
- [Dataset Format](docs/DATASET_FORMAT.md) - Dataset specification
- [Reliability Metrics](docs/RELIABILITY_METRICS.md) - Metric definitions
- [CLI Guide](docs/CLI_GUIDE.md) - Command reference
- [Evaluation Runner](docs/EVALUATION_RUNNER.md) - Runner documentation

**Quick References:**
- [Core Abstractions Summary](docs/CORE_ABSTRACTIONS.md)
- [Dataset Format Summary](docs/DATASET_FORMAT_SUMMARY.md)
- [Reliability Metrics Summary](docs/RELIABILITY_METRICS_SUMMARY.md)
- [Evaluation Runner Summary](docs/EVALUATION_RUNNER_SUMMARY.md)
- [CLI Quick Reference](docs/CLI_QUICK_REFERENCE.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

## Contact

This is a showcase repository demonstrating production-grade ML infrastructure design. For questions, feedback, or collaboration opportunities, please connect via [LinkedIn](https://www.linkedin.com/in/syed-sadiq-0952ab8a/).

## License

MIT License - see [LICENSE](LICENSE) file for details.
