"""
Core abstractions for LLM evaluation framework.

Defines the fundamental interfaces and data structures for deterministic,
serializable LLM evaluation.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Iterator
from pydantic import BaseModel


# ============================================================================
# Dataset Abstraction
# ============================================================================

class Dataset(ABC):
    """
    Abstract interface for evaluation datasets.
    
    Datasets provide test cases in a deterministic, iterable format.
    Each test case contains a prompt and optional metadata for evaluation.
    """
    
    @abstractmethod
    def __iter__(self) -> Iterator[Dict[str, Any]]:
        """
        Iterate over test cases.
        
        Yields:
            Dictionary with at least 'prompt' key, optionally 'expected', 'id', etc.
        """
        pass
    
    @abstractmethod
    def __len__(self) -> int:
        """Return the number of test cases."""
        pass
    
    def get_test_case(self, index: int) -> Dict[str, Any]:
        """
        Get a specific test case by index.
        
        Args:
            index: Zero-based index of test case
            
        Returns:
            Test case dictionary
        """
        for i, case in enumerate(self):
            if i == index:
                return case
        raise IndexError(f"Test case index {index} out of range")


# ============================================================================
# ModelAdapter Abstraction
# ============================================================================

class ModelAdapter(ABC):
    """
    Abstract interface for LLM model backends.
    
    Provides a model-agnostic way to generate responses from prompts.
    Implementations should ensure deterministic behavior when possible
    (e.g., via temperature=0, fixed seed).
    """
    
    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """
        Generate a response from the model.
        
        Args:
            prompt: Input prompt string
            **kwargs: Model-specific parameters (temperature, max_tokens, etc.)
            
        Returns:
            Generated response string
            
        Note:
            For deterministic evaluation, implementations should default
            to deterministic settings (temperature=0, seed fixed).
        """
        pass
    
    @abstractmethod
    def get_config(self) -> Dict[str, Any]:
        """
        Return configuration for reproducibility.
        
        Returns:
            Dictionary containing all configuration needed to recreate
            this adapter's behavior (model name, params, etc.)
        """
        pass


# ============================================================================
# Metric Abstraction
# ============================================================================

class Metric(ABC):
    """
    Abstract interface for evaluation metrics.
    
    Metrics compute scores comparing model responses to expected outputs
    or evaluating responses independently. All metrics should be deterministic.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the metric name."""
        pass
    
    @abstractmethod
    def compute(
        self,
        response: str,
        expected: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Any:
        """
        Compute metric score.
        
        Args:
            response: Model-generated response string
            expected: Expected/ground truth response (optional)
            context: Additional test case context/metadata
            
        Returns:
            Metric score (must be JSON-serializable: bool, int, float, str, dict, list)
            
        Note:
            This method must be deterministic - same inputs must produce same outputs.
        """
        pass
    
    def __call__(
        self,
        response: str,
        expected: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Any:
        """Allow metric to be called directly."""
        return self.compute(response, expected, context)


# ============================================================================
# EvaluationResult Data Model
# ============================================================================

class TestCaseResult(BaseModel):
    """Result for a single test case."""
    
    test_id: str
    prompt: str
    response: str
    expected: Optional[str] = None
    scores: Dict[str, Any] = {}
    metadata: Dict[str, Any] = {}
    
    class Config:
        json_schema_extra = {
            "description": "Result for a single test case"
        }


class EvaluationResult(BaseModel):
    """
    Complete evaluation result, serializable to JSON.
    
    Contains all information needed to reproduce and analyze an evaluation run.
    """
    
    run_id: str
    adapter_config: Dict[str, Any]  # Model adapter configuration (renamed from model_config due to Pydantic v2)
    metrics: List[str]
    test_results: List[TestCaseResult]
    summary: Dict[str, Any] = {}
    
    def to_json(self, **kwargs) -> str:
        """Serialize to JSON string."""
        return self.model_dump_json(**kwargs)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return self.model_dump()


# ============================================================================
# Evaluator Abstraction
# ============================================================================

class Evaluator(ABC):
    """
    Abstract interface for evaluation orchestrator.
    
    Coordinates dataset iteration, model inference, and metric computation
    to produce deterministic, serializable evaluation results.
    """
    
    @abstractmethod
    def evaluate(
        self,
        dataset: Dataset,
        model: ModelAdapter,
        metrics: List[Metric],
        **kwargs
    ) -> EvaluationResult:
        """
        Run evaluation on a dataset.
        
        Args:
            dataset: Dataset to evaluate
            model: Model adapter for generating responses
            metrics: List of metrics to compute
            **kwargs: Additional evaluation parameters
            
        Returns:
            EvaluationResult containing all test case results and summary
            
        Note:
            Evaluation must be deterministic - same inputs produce same outputs.
            Results should be fully serializable to JSON.
        """
        pass

