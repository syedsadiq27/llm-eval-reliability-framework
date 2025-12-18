"""Core evaluation framework components."""

# Abstractions (interfaces)
from .abstractions import (
    Dataset,
    ModelAdapter,
    Metric,
    Evaluator,
    EvaluationResult,
    TestCaseResult
)

# Implementations
from .implementations import (
    JsonDataset,
    ListDataset,
    DefaultEvaluator
)
from .dataset_loader import ComprehensiveDataset
from .runner import EvaluationRunner, RegressionDetected

# Legacy compatibility (will be deprecated)
from .backend import Backend
from .registry import Registry

__all__ = [
    # Abstractions
    "Dataset",
    "ModelAdapter",
    "Metric",
    "Evaluator",
    "EvaluationResult",
    "TestCaseResult",
    # Implementations
    "JsonDataset",
    "ListDataset",
    "DefaultEvaluator",
    "ComprehensiveDataset",
    # Runner
    "EvaluationRunner",
    "RegressionDetected",
    # Legacy
    "Backend",
    "Registry",
]
