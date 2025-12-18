# Core Abstractions Design

This document defines the core abstractions for the LLM Evaluation & Reliability Framework.

## Overview

The framework is built on five core abstractions:
1. **Dataset** - Provides test cases
2. **ModelAdapter** - Model-agnostic inference interface
3. **Metric** - Evaluation scoring
4. **Evaluator** - Orchestrates evaluation
5. **EvaluationResult** - Serializable results

## Design Principles

- ✅ **Deterministic by default**: Same inputs → same outputs
- ✅ **JSON-serializable**: All results can be serialized to JSON
- ✅ **Easy to extend**: Simple ABC interfaces
- ✅ **Minimal dependencies**: Standard Python + pydantic only
- ✅ **No overengineering**: Lean, focused abstractions

---

## 1. Dataset

**Purpose**: Provides test cases in a deterministic, iterable format.

```python
class Dataset(ABC):
    def __iter__(self) -> Iterator[Dict[str, Any]]
    def __len__(self) -> int
    def get_test_case(self, index: int) -> Dict[str, Any]
```

**Key Points**:
- Each test case must have at least a `prompt` field
- Optional fields: `expected`, `id`, and custom metadata
- Must be iterable and support indexing

**Implementations**:
- `JsonDataset`: Loads from JSON file
- `ListDataset`: Created from Python list

---

## 2. ModelAdapter

**Purpose**: Model-agnostic interface for generating responses.

```python
class ModelAdapter(ABC):
    def generate(self, prompt: str, **kwargs) -> str
    def get_config(self) -> Dict[str, Any]
```

**Key Points**:
- `generate()`: Takes prompt, returns response string
- `get_config()`: Returns configuration for reproducibility
- Should default to deterministic settings (temperature=0, fixed seed)

**Example Implementation**:
```python
class MyModelAdapter(ModelAdapter):
    def generate(self, prompt: str, **kwargs) -> str:
        temperature = kwargs.get("temperature", 0.0)  # Deterministic default
        # ... model inference
        return response
    
    def get_config(self) -> Dict[str, Any]:
        return {"adapter_type": "MyModel", "model": "gpt-4"}
```

---

## 3. Metric

**Purpose**: Compute scores comparing responses to expected outputs.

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

**Key Points**:
- Must return JSON-serializable values (bool, int, float, str, dict, list)
- Must be deterministic
- `name` property identifies the metric
- `context` provides additional test case metadata

**Example Implementation**:
```python
class ExactMatch(Metric):
    @property
    def name(self) -> str:
        return "ExactMatch"
    
    def compute(self, response: str, expected: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        if expected is None:
            return None
        return response.strip() == expected.strip()
```

---

## 4. Evaluator

**Purpose**: Orchestrates the evaluation process.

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

**Key Points**:
- Coordinates dataset iteration, model inference, and metric computation
- Must produce deterministic results
- Returns fully serializable `EvaluationResult`

**Default Implementation**: `DefaultEvaluator` provides a complete implementation.

---

## 5. EvaluationResult

**Purpose**: Complete evaluation result, fully serializable to JSON.

```python
class EvaluationResult(BaseModel):
    run_id: str
    adapter_config: Dict[str, Any]  # Model adapter configuration
    metrics: List[str]
    test_results: List[TestCaseResult]
    summary: Dict[str, Any] = {}
    
    def to_json(self, **kwargs) -> str
    def to_dict(self) -> Dict[str, Any]
```

**Key Points**:
- Pydantic model for validation and serialization
- Contains all information needed to reproduce evaluation
- `test_results`: Individual test case results
- `summary`: Aggregated statistics

**TestCaseResult**:
```python
class TestCaseResult(BaseModel):
    test_id: str
    prompt: str
    response: str
    expected: Optional[str] = None
    scores: Dict[str, Any] = {}
    metadata: Dict[str, Any] = {}
```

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
json_output = result.to_json(indent=2)
result_dict = result.to_dict()

# 7. Access results
for test_result in result.test_results:
    print(f"Test {test_result.test_id}: {test_result.scores}")

print(f"Summary: {result.summary}")
```

---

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
        temperature = kwargs.get("temperature", 0.0)  # Deterministic default
        # ... model inference
        return response
    
    def get_config(self) -> Dict[str, Any]:
        return {
            "adapter_type": "MyModelAdapter",
            # Don't expose secrets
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

---

## Deterministic Behavior

All components are designed to be deterministic:

1. **ModelAdapter**: Should default to `temperature=0` and fixed seed
2. **Metric**: Pure functions - same inputs produce same outputs
3. **Evaluator**: Processes dataset in fixed order
4. **Dataset**: Provides test cases in consistent order

This ensures that:
- Same dataset + same model + same metrics = same results
- Results are reproducible and suitable for regression testing

---

## JSON Serialization

All results are JSON-serializable:

- `EvaluationResult.to_json()` → JSON string
- `EvaluationResult.to_dict()` → Python dict
- Pydantic handles serialization automatically
- All metric scores must be JSON-serializable types

---

## File Structure

```
src/core/
├── abstractions.py      # ABC interfaces
├── implementations.py   # Default implementations
└── __init__.py         # Exports
```

**Key Files**:
- `abstractions.py`: Defines all ABC interfaces
- `implementations.py`: Provides `DefaultEvaluator`, `JsonDataset`, `ListDataset`

