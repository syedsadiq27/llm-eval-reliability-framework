# Reliability Metrics Summary

## Overview

Five reliability metrics for LLM evaluation, all returning explainable, numeric scores (0.0-1.0).

## Metrics at a Glance

| Metric | Purpose | Score Range | Key Feature |
|--------|---------|-------------|-------------|
| **Faithfulness** | Detect hallucinations | 0.0-1.0 | Multiple detection strategies |
| **Relevance** | Measure prompt relevance | 0.0-1.0 | Keyword-based + semantic |
| **Tool Accuracy** | Validate function calls | 0.0-1.0 | Argument matching |
| **Latency** | Measure response time | 0.0-1.0 | Configurable thresholds |
| **Determinism** | Measure consistency | 0.0-1.0 | Multi-run variance |

---

## 1. Faithfulness / Hallucination Detection

### Purpose
Detect hallucinations, contradictions, and unfaithful claims in model responses.

### Scoring Logic
```python
score = 1.0  # Start with perfect score

# Strategy 1: Contradiction detection
if response contradicts expected:
    score -= 0.5

# Strategy 2: Unsupported claims
unsupported_claims = detect_unsupported_claims(response)
score -= 0.3 * len(unsupported_claims)

# Strategy 3: Missing citations (if required)
if require_citations and missing_citations:
    score -= 0.2

# Strategy 4: Knowledge base verification
inconsistencies = check_against_knowledge_base(response)
score -= 0.4 * len(inconsistencies)

score = max(0.0, min(1.0, score))  # Clamp to [0, 1]
```

### Detection Strategies

1. **Contradiction Detection**: Compare response to expected/reference
   - Checks for negation patterns conflicting with expected answer
   - Example: Expected "Paris", response says "not Paris" → contradiction

2. **Unsupported Claim Detection**: Find claims without evidence
   - Detects absolute statements ("always", "never") without support
   - Identifies factual claims without citations

3. **Citation Verification**: Check for required citations
   - Counts factual statements vs citations
   - Flags missing citations

4. **Knowledge Base Verification**: Validate against known facts
   - Compares response to provided knowledge base
   - Detects inconsistencies

### Tradeoffs

✅ **Pros**:
- Detects hallucinations and contradictions
- Explainable (returns specific issues)
- Configurable (can enable/disable strategies)

❌ **Cons**:
- Heuristic-based (not perfect)
- Requires reference/knowledge base for best results
- May have false positives/negatives

📊 **Use When**:
- Need to detect made-up facts
- Testing factual accuracy
- Validating against known information

---

## 2. Relevance

### Purpose
Measure how relevant the response is to the input prompt.

### Scoring Logic
```python
# Extract keywords from prompt and response
prompt_keywords = extract_keywords(prompt)
response_keywords = extract_keywords(response)

# Compute keyword overlap (Jaccard similarity)
keyword_overlap = intersection(prompt_keywords, response_keywords) / 
                  union(prompt_keywords, response_keywords)

# Base score
score = keyword_overlap

# Penalize missing critical keywords
if require_all_keywords and missing_keywords:
    score -= 0.3 * (missing_keywords / total_keywords)

# Check off-topic indicators
off_topic_score = detect_off_topic(response, prompt_keywords)
score = score * 0.7 + off_topic_score * 0.3

score = max(0.0, min(1.0, score))
```

### Strategies

1. **Keyword Overlap**: Jaccard similarity of keywords
   - Removes stop words
   - Computes intersection/union ratio

2. **Missing Keywords**: Identifies important keywords missing from response
   - Sorted by importance (longer words prioritized)

3. **Off-topic Detection**: Identifies completely irrelevant responses
   - Checks for zero keyword overlap

### Tradeoffs

✅ **Pros**:
- Simple and fast
- Explainable via keyword overlap
- No external dependencies

❌ **Cons**:
- Keyword-based (misses semantic relevance)
- May penalize paraphrasing
- Doesn't understand context

🔮 **Future Enhancement**:
- Semantic similarity using embeddings
- Context-aware relevance

📊 **Use When**:
- Quick relevance check needed
- Keyword overlap is meaningful
- Off-topic detection important

---

## 3. Tool Accuracy

### Purpose
Evaluate accuracy of tool/function calls made by the model.

### Scoring Logic
```python
correct_calls = 0
missing_calls = []
incorrect_calls = []

for expected_call in expected_tool_calls:
    matching_call = find_matching_call(expected_call, actual_calls)
    
    if matching_call:
        if arguments_match(expected_call, matching_call):
            correct_calls += 1
        else:
            incorrect_calls.append(expected_call)
    else:
        if expected_call.required:
            missing_calls.append(expected_call)

# Base score
score = correct_calls / total_expected_calls

# Penalize missing required calls
if missing_calls:
    score -= (len(missing_calls) / required_calls) * 0.5

# Penalize incorrect arguments
if incorrect_calls:
    score -= (len(incorrect_calls) / total_expected) * 0.3

# Penalize extra calls (if not allowed)
if extra_calls and not allow_extra_calls:
    score -= len(extra_calls) * 0.1

score = max(0.0, min(1.0, score))
```

### Checks

1. **Function Name Matching**: Case-insensitive function name match
2. **Argument Matching**: 
   - Strict: Exact match
   - Lenient: All expected keys present
   - Numeric tolerance for numeric arguments
3. **Required vs Optional**: Only penalize missing required calls
4. **Extra Calls**: Flag unexpected calls (configurable)

### Tradeoffs

✅ **Pros**:
- Explicit tool call validation
- Configurable strictness
- Detailed breakdown (correct/missing/incorrect)

❌ **Cons**:
- Requires structured tool call data
- May be too strict for some use cases
- Argument matching can be complex

📊 **Use When**:
- Evaluating function-calling models
- API integrations
- Tool usage validation

---

## 4. Latency

### Purpose
Measure response time/latency of model inference.

### Scoring Logic
```python
latency_ms = extract_latency(context)

if latency_ms <= target_latency_ms:
    score = 1.0
elif latency_ms >= max_latency_ms:
    score = 0.0 if strict_mode else 0.1
else:
    # Linear interpolation
    ratio = (latency_ms - target_latency_ms) / 
            (max_latency_ms - target_latency_ms)
    score = 1.0 - ratio

score = max(0.0, min(1.0, score))
```

### Thresholds

- **Target Latency**: Score = 1.0 (excellent)
- **Maximum Latency**: Score = 0.0 (unacceptable)
- **Linear Interpolation**: Between thresholds

### Tradeoffs

✅ **Pros**:
- Simple and objective
- Important for production systems
- Configurable thresholds

❌ **Cons**:
- Requires timing instrumentation
- Thresholds are use-case specific
- Doesn't account for prompt complexity

📊 **Use When**:
- Performance is critical
- SLA monitoring
- Production deployment

---

## 5. Determinism / Variance

### Purpose
Measure consistency of model responses across multiple runs.

### Scoring Logic
```python
samples = extract_response_samples(context)

# Count exact matches
exact_matches = count_identical_responses(samples)
exact_match_ratio = exact_matches / len(samples)

# Compute similarity between all pairs
similarity_score = average_pairwise_similarity(samples)

# Combine scores
score = (exact_match_ratio * exact_match_weight) + 
        (similarity_score * (1 - exact_match_weight))

score = max(0.0, min(1.0, score))
```

### Metrics

1. **Exact Match Ratio**: Percentage of identical responses
2. **Pairwise Similarity**: Average similarity between all response pairs
   - Uses Jaccard similarity on word sets
3. **Variance Metrics**: Length variance, unique responses count

### Tradeoffs

✅ **Pros**:
- Measures consistency (important for reliability)
- Multiple variance metrics
- Explainable

❌ **Cons**:
- Requires multiple runs (costly)
- Similarity heuristic may miss semantic differences
- Word-based similarity imperfect

🔮 **Future Enhancement**:
- Semantic similarity using embeddings
- Better variance metrics

📊 **Use When**:
- Need deterministic behavior
- Testing with temperature=0
- Regression testing
- Consistency requirements

---

## Score Interpretation

All metrics return scores in range `[0.0, 1.0]`:

| Score Range | Interpretation |
|-------------|----------------|
| 0.9 - 1.0 | Excellent |
| 0.7 - 0.9 | Good |
| 0.4 - 0.7 | Acceptable |
| 0.0 - 0.4 | Poor |

## Explainability

All metrics return:
- **Score**: Numeric value (0.0-1.0)
- **Explanation**: Human-readable explanation
- **Details**: Specific metrics/issues (e.g., missing keywords, tool calls)

## Usage Example

```python
from src.metrics.reliability import (
    FaithfulnessMetric,
    RelevanceMetric,
    LatencyMetric
)

# Initialize metrics
metrics = [
    FaithfulnessMetric(check_contradictions=True),
    RelevanceMetric(keyword_weight=0.3),
    LatencyMetric(max_latency_ms=3000.0)
]

# Evaluate response
response = "Paris is the capital of France"
context = {
    "prompt": "What is the capital of France?",
    "latency_ms": 1200.0
}

results = {}
for metric in metrics:
    result = metric.compute(response, expected="Paris", context=context)
    results[metric.name] = result
    print(f"{metric.name}: {result['score']} - {result['explanation']}")
```

## Design Principles

1. **No LLM-as-Judge**: All metrics use rule-based heuristics
2. **Explainable**: Every score comes with explanation
3. **Numeric**: All scores comparable (0.0-1.0)
4. **Deterministic**: Same inputs → same outputs
5. **Configurable**: Metrics can be tuned for specific use cases

## Future Enhancements

1. **Semantic Similarity**: Embeddings for better relevance/determinism
2. **LLM-as-Judge**: Optional LLM-based evaluation for complex cases
3. **Custom Validators**: Domain-specific validation logic
4. **Aggregated Metrics**: Composite scores combining multiple metrics

