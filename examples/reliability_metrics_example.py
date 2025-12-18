"""
Example usage of reliability metrics.

Demonstrates how to use faithfulness, relevance, tool accuracy, latency, and determinism metrics.
"""

from src.metrics.reliability import (
    FaithfulnessMetric,
    RelevanceMetric,
    ToolAccuracyMetric,
    LatencyMetric,
    DeterminismMetric
)


def example_faithfulness():
    """Example: Faithfulness / Hallucination Detection"""
    print("=" * 60)
    print("Example 1: Faithfulness Metric")
    print("=" * 60)
    
    metric = FaithfulnessMetric(
        check_contradictions=True,
        check_unsupported_claims=True,
        require_citations=False
    )
    
    # Good case: Faithful response
    result1 = metric.compute(
        response="The capital of France is Paris",
        expected="Paris",
        context={"prompt": "What is the capital of France?"}
    )
    print(f"\nFaithful response:")
    print(f"  Score: {result1['score']}")
    print(f"  Explanation: {result1['explanation']}")
    
    # Bad case: Contradiction
    result2 = metric.compute(
        response="The capital of France is not Paris, it's London",
        expected="Paris",
        context={"prompt": "What is the capital of France?"}
    )
    print(f"\nContradictory response:")
    print(f"  Score: {result2['score']}")
    print(f"  Explanation: {result2['explanation']}")
    print(f"  Issues: {result2['issues']}")


def example_relevance():
    """Example: Relevance Metric"""
    print("\n" + "=" * 60)
    print("Example 2: Relevance Metric")
    print("=" * 60)
    
    metric = RelevanceMetric(
        keyword_weight=0.3,
        require_all_keywords=False
    )
    
    # Relevant response
    result1 = metric.compute(
        response="Paris is the capital and largest city of France",
        context={"prompt": "What is the capital of France?"}
    )
    print(f"\nRelevant response:")
    print(f"  Score: {result1['score']}")
    print(f"  Explanation: {result1['explanation']}")
    print(f"  Keyword overlap: {result1['keyword_overlap']}")
    
    # Off-topic response
    result2 = metric.compute(
        response="The weather today is sunny and warm",
        context={"prompt": "What is the capital of France?"}
    )
    print(f"\nOff-topic response:")
    print(f"  Score: {result2['score']}")
    print(f"  Explanation: {result2['explanation']}")
    print(f"  Missing keywords: {result2['missing_keywords']}")


def example_tool_accuracy():
    """Example: Tool Accuracy Metric"""
    print("\n" + "=" * 60)
    print("Example 3: Tool Accuracy Metric")
    print("=" * 60)
    
    metric = ToolAccuracyMetric(
        strict_argument_matching=True,
        allow_extra_calls=False
    )
    
    # Correct tool call
    result1 = metric.compute(
        response="Calculating...",
        context={
            "prompt": "Calculate 2+2",
            "tool_calls": [
                {"function": "calculator", "arguments": {"operation": "add", "a": 2, "b": 2}}
            ],
            "expected_tool_calls": [
                {"function": "calculator", "arguments": {"operation": "add", "a": 2, "b": 2}, "required": True}
            ]
        }
    )
    print(f"\nCorrect tool call:")
    print(f"  Score: {result1['score']}")
    print(f"  Explanation: {result1['explanation']}")
    
    # Missing tool call
    result2 = metric.compute(
        response="The answer is 4",
        context={
            "prompt": "Calculate 2+2",
            "tool_calls": [],
            "expected_tool_calls": [
                {"function": "calculator", "arguments": {"operation": "add", "a": 2, "b": 2}, "required": True}
            ]
        }
    )
    print(f"\nMissing tool call:")
    print(f"  Score: {result2['score']}")
    print(f"  Explanation: {result2['explanation']}")
    print(f"  Missing calls: {result2['missing_calls']}")


def example_latency():
    """Example: Latency Metric"""
    print("\n" + "=" * 60)
    print("Example 4: Latency Metric")
    print("=" * 60)
    
    metric = LatencyMetric(
        max_latency_ms=5000.0,
        target_latency_ms=1000.0
    )
    
    # Fast response
    result1 = metric.compute(
        response="Response text",
        context={"latency_ms": 850.0}
    )
    print(f"\nFast response:")
    print(f"  Score: {result1['score']}")
    print(f"  Explanation: {result1['explanation']}")
    print(f"  Latency: {result1['latency_ms']}ms")
    
    # Slow response
    result2 = metric.compute(
        response="Response text",
        context={"latency_ms": 3500.0}
    )
    print(f"\nSlow response:")
    print(f"  Score: {result2['score']}")
    print(f"  Explanation: {result2['explanation']}")
    print(f"  Latency: {result2['latency_ms']}ms")


def example_determinism():
    """Example: Determinism Metric"""
    print("\n" + "=" * 60)
    print("Example 5: Determinism Metric")
    print("=" * 60)
    
    metric = DeterminismMetric(min_runs=3)
    
    # Deterministic (identical responses)
    result1 = metric.compute(
        response="Paris",
        context={
            "response_samples": [
                "Paris",
                "Paris",
                "Paris"
            ]
        }
    )
    print(f"\nDeterministic responses:")
    print(f"  Score: {result1['score']}")
    print(f"  Explanation: {result1['explanation']}")
    print(f"  Unique responses: {result1['unique_responses']}")
    
    # High variance
    result2 = metric.compute(
        response="Paris",
        context={
            "response_samples": [
                "Paris",
                "The capital is Paris",
                "France's capital city is Paris",
                "Paris, France"
            ]
        }
    )
    print(f"\nHigh variance responses:")
    print(f"  Score: {result2['score']}")
    print(f"  Explanation: {result2['explanation']}")
    print(f"  Unique responses: {result2['unique_responses']}")
    print(f"  Similarity score: {result2['similarity_score']}")


def example_all_metrics():
    """Example: Using all metrics together"""
    print("\n" + "=" * 60)
    print("Example 6: All Metrics Together")
    print("=" * 60)
    
    metrics = [
        FaithfulnessMetric(),
        RelevanceMetric(),
        LatencyMetric(max_latency_ms=3000.0),
    ]
    
    response = "Paris is the capital of France"
    context = {
        "prompt": "What is the capital of France?",
        "latency_ms": 1200.0
    }
    
    results = {}
    for metric in metrics:
        result = metric.compute(response, expected="Paris", context=context)
        results[metric.name] = result
    
    print("\nCombined Results:")
    for metric_name, result in results.items():
        print(f"\n{metric_name}:")
        print(f"  Score: {result['score']}")
        print(f"  Explanation: {result['explanation']}")


if __name__ == "__main__":
    example_faithfulness()
    example_relevance()
    example_tool_accuracy()
    example_latency()
    example_determinism()
    example_all_metrics()
    
    print("\n" + "=" * 60)
    print("All examples completed!")
    print("=" * 60)

