# Reliability Metrics Documentation

## Overview

This document describes the reliability metrics implemented for LLM evaluation. All metrics are:
- **Explainable**: Return detailed explanations with scores
- **Numeric**: Return comparable scores (0.0-1.0)
- **No LLM-as-judge**: Use rule-based heuristics (LLM-as-judge optional later)

## Metrics

### 1. Faithfulness / Hallucination Detection

**Purpose**: Detect hallucinations, contradictions, and unfaithful claims.

**Scoring**:
- `1.0`: Fully faithful, no hallucinations
- `0.0`: Contains clear hallucinations
- `0.5`: Ambiguous or partially faithful

**Detection Strategies**:
1. **Contradiction Detection**: Compare response to expected/reference
2. **Unsupported Claim Detection**: Find claims without evidence
3. **Citation Verification**: Check for required citations
4. **Knowledge Base Verification**: Validate against known facts

**Example**:
```python
from src.metrics.reliability import FaithfulnessMetric

metric = FaithfulnessMetric(
    check_contradictions=True,
    check_unsupported_claims=True,
    require_citations=False
)

result = metric.compute(
    response="The capital of France is Paris",
    expected="Paris",
    context={"prompt": "What is the capital of France?"}
)
# Returns: {
#   "score": 1.0,
#   "explanation": "Response is fully faithful...",
#   "issues": [],
#   "num_issues": 0
# }
```

**Tradeoffs**:
- ✅ Pros: Detects hallucinations, explainable, configurable
- ❌ Cons: Heuristic-based (not perfect), requires reference/knowledge base
- 📊 Use when: Need to detect made-up facts, contradictions

---

### 2. Relevance

**Purpose**: Measure how relevant the response is to the prompt.

**Scoring**:
- `1.0`: Highly relevant, directly addresses prompt
- `0.0`: Completely irrelevant or off-topic
- `0.5`: Partially relevant

**Strategies**:
1. **Keyword Overlap**: Jaccard similarity of keywords
2. **Topic Coherence**: Semantic similarity (future: embeddings)
3. **Off-topic Detection**: Identify irrelevant responses

**Example**:
```python
from src.metrics.reliability import RelevanceMetric

metric = RelevanceMetric(
    keyword_weight=0.3,
    require_all_keywords=False
)

result = metric.compute(
    response="Paris is the capital of France",
    context={"prompt": "What is the capital of France?"}
)
# Returns: {
#   "score": 0.95,
#   "explanation": "Response is highly relevant...",
#   "keyword_overlap": 0.8,
#   "missing_keywords": []
# }
```

**Tradeoffs**:
- ✅ Pros: Simple, fast, explainable via keyword overlap
- ❌ Cons: Keyword-based (misses semantic relevance), may penalize paraphrasing
- 📊 Use when: Quick relevance check, keyword overlap meaningful
- 🔮 Future: Enhanced with semantic similarity (embeddings)

---

### 3. Tool Accuracy

**Purpose**: Evaluate accuracy of tool/function calls.

**Scoring**:
- `1.0`: All expected tools called correctly
- `0.0`: No expected tools called or all incorrect
- `0.5`: Partial tool usage

**Checks**:
1. Correct function names
2. Correct arguments
3. Required vs optional calls
4. Extra/unexpected calls

**Example**:
```python
from src.metrics.reliability import ToolAccuracyMetric

metric = ToolAccuracyMetric(
    strict_argument_matching=True,
    allow_extra_calls=False
)

result = metric.compute(
    response="...",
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
# Returns: {
#   "score": 1.0,
#   "explanation": "All 1 expected tool calls made correctly.",
#   "correct_calls": 1,
#   "expected_calls": 1,
#   "actual_calls": 1
# }
```

**Tradeoffs**:
- ✅ Pros: Explicit validation, configurable strictness
- ❌ Cons: Requires structured tool call data, may be too strict
- 📊 Use when: Evaluating function-calling models, API integrations

---

### 4. Latency

**Purpose**: Measure response time/latency.

**Scoring**:
- `1.0`: Latency within target threshold
- `0.0`: Latency exceeds maximum threshold
- Linear interpolation between thresholds

**Example**:
```python
from src.metrics.reliability import LatencyMetric

metric = LatencyMetric(
    max_latency_ms=5000.0,
    target_latency_ms=1000.0
)

result = metric.compute(
    response="...",
    context={"latency_ms": 850.0}
)
# Returns: {
#   "score": 1.0,
#   "explanation": "Latency 850ms is excellent...",
#   "latency_ms": 850.0,
#   "target_ms": 1000.0,
#   "max_ms": 5000.0
# }
```

**Tradeoffs**:
- ✅ Pros: Simple, objective, important for production
- ❌ Cons: Requires timing instrumentation, thresholds are use-case specific
- 📊 Use when: Performance critical, SLA monitoring

---

### 5. Determinism / Variance

**Purpose**: Measure consistency across multiple runs.

**Scoring**:
- `1.0`: Identical responses (fully deterministic)
- `0.0`: Completely different responses (high variance)
- Based on response similarity

**Example**:
```python
from src.metrics.reliability import DeterminismMetric

metric = DeterminismMetric(min_runs=3)

result = metric.compute(
    response="Paris",
    context={
        "response_samples": [
            "Paris",
            "Paris",
            "Paris"
        ]
    }
)
# Returns: {
#   "score": 1.0,
#   "explanation": "Fully deterministic: 3 identical responses",
#   "num_samples": 3,
#   "unique_responses": 1,
#   "exact_match_ratio": 1.0
# }
```

**Tradeoffs**:
- ✅ Pros: Measures consistency, important for reliability
- ❌ Cons: Requires multiple runs (costly), similarity heuristic may miss semantic differences
- 📊 Use when: Need deterministic behavior, testing with temperature=0

---

## Usage Patterns

### Single Metric
```python
from src.metrics.reliability import FaithfulnessMetric

metric = FaithfulnessMetric()
result = metric.compute(response, expected, context)
print(f"Score: {result['score']}")
print(f"Explanation: {result['explanation']}")
```

### Multiple Metrics
```python
from src.metrics.reliability import (
    FaithfulnessMetric,
    RelevanceMetric,
    LatencyMetric
)

metrics = [
    FaithfulnessMetric(),
    RelevanceMetric(),
    LatencyMetric(max_latency_ms=3000.0)
]

results = {}
for metric in metrics:
    result = metric.compute(response, expected, context)
    results[metric.name] = result
```

### With Evaluator
```python
from src.core import DefaultEvaluator, JsonDataset
from src.metrics.reliability import FaithfulnessMetric, RelevanceMetric

evaluator = DefaultEvaluator()
dataset = JsonDataset("datasets/example.json")

result = evaluator.evaluate(
    dataset=dataset,
    model=model,
    metrics=[
        FaithfulnessMetric(),
        RelevanceMetric()
    ]
)
```

## Score Interpretation

All metrics return scores in range `[0.0, 1.0]`:

- **0.9-1.0**: Excellent
- **0.7-0.9**: Good
- **0.4-0.7**: Acceptable
- **0.0-0.4**: Poor

## Explainability

All metrics return explanations:
- **What**: What was measured
- **Why**: Why this score was assigned
- **Details**: Specific issues or metrics (e.g., missing keywords, tool calls)

## Future Enhancements

1. **Semantic Similarity**: Use embeddings for better relevance/determinism
2. **LLM-as-Judge**: Optional LLM-based evaluation for complex cases
3. **Custom Validators**: Domain-specific validation logic
4. **Aggregated Metrics**: Composite scores combining multiple metrics

## Comparison Table

| Metric | Score Range | Explainable | Requires Context | Use Case |
|--------|-------------|-------------|------------------|----------|
| Faithfulness | 0.0-1.0 | ✅ Yes | Expected/Reference | Hallucination detection |
| Relevance | 0.0-1.0 | ✅ Yes | Prompt | Off-topic detection |
| Tool Accuracy | 0.0-1.0 | ✅ Yes | Tool calls | Function calling |
| Latency | 0.0-1.0 | ✅ Yes | Timing | Performance |
| Determinism | 0.0-1.0 | ✅ Yes | Multiple runs | Consistency |

