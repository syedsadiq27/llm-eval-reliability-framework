# Core Abstractions

This document defines the core abstractions for the LLM Evaluation & Reliability Framework.

## Design Principles

- **Deterministic by default**: Same inputs produce same outputs
- **JSON-serializable**: All results can be serialized to JSON
- **Extensible**: Easy to add new metrics, models, and datasets
- **Minimal dependencies**: Standard Python + pydantic only

## Interfaces

### Dataset

Abstract interface for evaluation datasets.

```python
class Dataset(ABC):
    def __iter__(self) -> Iterator[Dict[str, Any]]
    def __len__(self) -> int
    def get_test_case(self, index: int) -> Dict[str, Any]
```

**Purpose**: Provides test cases in a deterministic, iterable format. Each test case must have at least a `prompt` field, optionally `expected`, `id`, and other metadata.

**Implementations**: `JsonDataset`, `ListDataset`

---

### ModelAdapter

Abstract interface for LLM model backends.

```python
class ModelAdapter(ABC):
    def generate(self, prompt: str, **kwargs) -> str
    def get_config(self) -> Dict[str, Any]
```

**Purpose**: Model-agnostic interface for generating responses. Implementations should default to deterministic behavior (temperature=0, fixed seed).

**Key Methods**:
- `generate()`: Generate response from prompt
- `get_config()`: Return configuration for reproducibility

---

### Metric

Abstract interface for evaluation metrics.

```python
class Metric(ABC):
    @property
    def name(self) -> str
    
    def compute(
        self,
        response: str,
        expected: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Any
```

**Purpose**: Compute scores comparing model responses to expected outputs. All metrics must be deterministic and return JSON-serializable values.

**Return Types**: Must be JSON-serializable (bool, int, float, str, dict, list)

---

### Evaluator

Abstract interface for evaluation orchestrator.

```python
class Evaluator(ABC):
    def evaluate(
        self,
        dataset: Dataset,
        model: ModelAdapter,
        metrics: List[Metric],
        **kwargs
    ) -> EvaluationResult
```

**Purpose**: Coordinates dataset iteration, model inference, and metric computation to produce deterministic, serializable results.

---

### EvaluationResult

Pydantic model for evaluation results.

```python
class EvaluationResult(BaseModel):
    run_id: str
    adapter_config: Dict[str, Any]  # Model adapter configuration
    metrics: List[str]
    test_results: List[TestCaseResult]
    summary: Dict[str, Any]
    
    def to_json(self) -> str
    def to_dict(self) -> Dict[str, Any]
```

**Purpose**: Complete evaluation result, fully serializable to JSON. Contains all information needed to reproduce and analyze an evaluation run.

---

## Example Usage Flow

```python
from src.core import (
    JsonDataset,
    DefaultEvaluator,
    EvaluationResult
)
from src.metrics import ExactMatch, RegexMatch
from src.backends import MockBackend

# 1. Load dataset
dataset = JsonDataset("datasets/example.json")

# 2. Initialize model adapter
model = MockBackend({"response": "Hello"})

# 3. Define metrics
metrics = [
    ExactMatch(),
    RegexMatch()
]

# 4. Create evaluator
evaluator = DefaultEvaluator()

# 5. Run evaluation
result: EvaluationResult = evaluator.evaluate(
    dataset=dataset,
    model=model,
    metrics=metrics,
    run_id="my_evaluation"
)

# 6. Serialize results
json_output = result.to_json()
result_dict = result.to_dict()

# 7. Access results
for test_result in result.test_results:
    print(f"Test {test_result.test_id}: {test_result.scores}")

print(f"Summary: {result.summary}")
```

## Extending the Framework

### Adding a New Metric

```python
from src.core import Metric

class MyCustomMetric(Metric):
    @property
    def name(self) -> str:
        return "MyCustomMetric"
    
    def compute(self, response: str, expected: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> float:
        # Your metric logic here
        # Must be deterministic and return JSON-serializable value
        return 0.95
```

### Adding a New Model Adapter

```python
from src.core import ModelAdapter

class MyModelAdapter(ModelAdapter):
    def __init__(self, api_key: str):
        self.api_key = api_key
    
    def generate(self, prompt: str, **kwargs) -> str:
        # Your model inference logic
        # Default to deterministic settings
        temperature = kwargs.get("temperature", 0.0)
        # ... generate response
        return response
    
    def get_config(self) -> Dict[str, Any]:
        return {
            "adapter_type": "MyModelAdapter",
            "api_key": "***"  # Don't expose secrets
        }
```

### Adding a New Dataset Type

```python
from src.core import Dataset

class CsvDataset(Dataset):
    def __init__(self, file_path: Path):
        # Load CSV file
        self._test_cases = ...
    
    def __iter__(self):
        yield from self._test_cases
    
    def __len__(self):
        return len(self._test_cases)
```

