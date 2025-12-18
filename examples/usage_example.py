"""
Example usage of the LLM Evaluation Framework.

Demonstrates the complete evaluation flow using core abstractions.
"""

from pathlib import Path
from src.core import (
    JsonDataset,
    ListDataset,
    DefaultEvaluator,
    EvaluationResult
)
from src.metrics import ExactMatch, RegexMatch
from src.backends import MockBackend


def example_basic_evaluation():
    """Basic evaluation example."""
    print("=" * 60)
    print("Example 1: Basic Evaluation")
    print("=" * 60)
    
    # 1. Create dataset from list
    dataset = ListDataset([
        {"id": "test_1", "prompt": "What is 2+2?", "expected": "4"},
        {"id": "test_2", "prompt": "Say hello", "expected": "hello"},
    ])
    
    # 2. Initialize model adapter
    model = MockBackend({"response": "4"})  # Mock always returns "4"
    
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
        run_id="example_run_1"
    )
    
    # 6. Display results
    print(f"\nRun ID: {result.run_id}")
    print(f"Adapter Config: {result.adapter_config}")
    print(f"Metrics: {result.metrics}")
    print(f"\nTest Results:")
    for test_result in result.test_results:
        print(f"  {test_result.test_id}:")
        print(f"    Prompt: {test_result.prompt}")
        print(f"    Expected: {test_result.expected}")
        print(f"    Response: {test_result.response}")
        print(f"    Scores: {test_result.scores}")
    
    print(f"\nSummary: {result.summary}")
    
    # 7. Serialize to JSON
    json_output = result.to_json(indent=2)
    print(f"\nJSON Output (first 200 chars):\n{json_output[:200]}...")
    
    return result


def example_json_dataset():
    """Example using JSON dataset file."""
    print("\n" + "=" * 60)
    print("Example 2: JSON Dataset")
    print("=" * 60)
    
    # Load from JSON file
    dataset_path = Path("datasets/example.json")
    if dataset_path.exists():
        dataset = JsonDataset(dataset_path)
        
        model = MockBackend({"response": "Hello"})
        metrics = [ExactMatch(), RegexMatch()]
        evaluator = DefaultEvaluator()
        
        result = evaluator.evaluate(
            dataset=dataset,
            model=model,
            metrics=metrics,
            run_id="example_run_2"
        )
        
        print(f"\nLoaded {len(dataset)} test cases")
        print(f"Summary: {result.summary}")
    else:
        print(f"Dataset file not found: {dataset_path}")


def example_custom_metric():
    """Example showing how to extend with custom metrics."""
    print("\n" + "=" * 60)
    print("Example 3: Custom Metric")
    print("=" * 60)
    
    from src.core import Metric
    from typing import Optional, Dict, Any
    
    class LengthMetric(Metric):
        """Custom metric: response length."""
        
        @property
        def name(self) -> str:
            return "Length"
        
        def compute(
            self,
            response: str,
            expected: Optional[str] = None,
            context: Optional[Dict[str, Any]] = None
        ) -> int:
            """Return length of response."""
            return len(response)
    
    dataset = ListDataset([
        {"id": "test_1", "prompt": "Say hello"},
    ])
    
    model = MockBackend({"response": "Hello, world!"})
    metrics = [LengthMetric()]
    evaluator = DefaultEvaluator()
    
    result = evaluator.evaluate(
        dataset=dataset,
        model=model,
        metrics=metrics,
        run_id="example_run_3"
    )
    
    print(f"\nTest Results:")
    for test_result in result.test_results:
        print(f"  {test_result.test_id}: {test_result.scores}")


def example_deterministic_behavior():
    """Demonstrate deterministic evaluation."""
    print("\n" + "=" * 60)
    print("Example 4: Deterministic Behavior")
    print("=" * 60)
    
    dataset = ListDataset([
        {"id": "test_1", "prompt": "What is 2+2?", "expected": "4"},
    ])
    
    model = MockBackend({"response": "4"})
    metrics = [ExactMatch()]
    evaluator = DefaultEvaluator()
    
    # Run evaluation twice
    result1 = evaluator.evaluate(dataset, model, metrics, run_id="deterministic_1")
    result2 = evaluator.evaluate(dataset, model, metrics, run_id="deterministic_2")
    
    # Results should be identical (except run_id)
    assert result1.test_results[0].response == result2.test_results[0].response
    assert result1.test_results[0].scores == result2.test_results[0].scores
    
    print("\n✓ Deterministic: Same inputs produce same outputs")
    print(f"  Response 1: {result1.test_results[0].response}")
    print(f"  Response 2: {result2.test_results[0].response}")
    print(f"  Scores match: {result1.test_results[0].scores == result2.test_results[0].scores}")


if __name__ == "__main__":
    # Run examples
    example_basic_evaluation()
    example_json_dataset()
    example_custom_metric()
    example_deterministic_behavior()
    
    print("\n" + "=" * 60)
    print("All examples completed!")
    print("=" * 60)

