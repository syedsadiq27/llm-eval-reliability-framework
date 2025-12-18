# Dataset Format Summary

## Quick Reference

### Minimal Example
```json
{
  "dataset": {
    "version": "1.0",
    "name": "My Dataset",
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

## Key Fields Explained

### Required Fields

| Field | Type | Purpose |
|-------|------|---------|
| `id` | string | **Unique, stable identifier** - Critical for regression tracking |
| `prompt` | string | Input to the LLM |
| `expected_behavior` | object | **How to validate** the response (not just what to expect) |

### Optional Fields

| Field | Type | Purpose |
|-------|------|---------|
| `reference_answers` | array | Example answers for comparison (not validation) |
| `expected_tool_calls` | array | Expected function/tool calls |
| `tool_call_validation` | object | How strictly to validate tool calls |
| `metadata` | object | Tags, category, difficulty for filtering |
| `regression` | object | Baseline scores and history for tracking |

## Expected Behavior Types

### 1. Exact Match
```json
{
  "type": "exact_match",
  "value": "expected text"
}
```
**Use when**: Precise text matching is required.

### 2. Contains
```json
{
  "type": "contains",
  "value": "substring",
  "case_sensitive": false
}
```
**Use when**: Response must contain specific text.

### 3. Semantic Similarity
```json
{
  "type": "semantic_similarity",
  "min_score": 0.8,
  "key_concepts": ["concept1", "concept2"]
}
```
**Use when**: Meaning matters more than exact words.

### 4. Regex
```json
{
  "type": "regex",
  "pattern": "^pattern$"
}
```
**Use when**: Format/pattern validation is needed.

### 5. Numeric Range
```json
{
  "type": "numeric_range",
  "min": 0,
  "max": 100,
  "tolerance": 0.01
}
```
**Use when**: Validating numeric outputs.

### 6. Multiple Validations
```json
{
  "type": "any_of",
  "validations": [
    {"type": "exact_match", "value": "Paris"},
    {"type": "contains", "value": "Paris"}
  ]
}
```
**Use when**: Multiple acceptable validation strategies.

## Why This Format Avoids Brittle Tests

### ❌ Problem: Exact Text Matching

**Brittle approach:**
```json
{
  "prompt": "What is 2+2?",
  "expected": "4"
}
```
**Fails if model says**: "The answer is 4", "Four", "4.0"

### ✅ Solution: Flexible Validation

**Robust approach:**
```json
{
  "prompt": "What is 2+2?",
  "expected_behavior": {
    "type": "any_of",
    "validations": [
      {"type": "exact_match", "value": "4"},
      {"type": "contains", "value": "4"},
      {"type": "numeric_range", "min": 4, "max": 4}
    ]
  },
  "reference_answers": ["4", "The answer is 4", "Four"]
}
```
**Accepts**: Multiple valid response formats

### Key Anti-Brittleness Features

1. **Behavior-Focused**: Tests what the response means, not exact text
2. **Multiple Strategies**: Supports exact, semantic, regex, custom validators
3. **Reference vs Validation**: Separates "what we expect" from "how we validate"
4. **Stable IDs**: Enables regression tracking without test drift
5. **Rich Metadata**: Enables filtering without separate test files
6. **Tool-Aware**: Explicitly tests function calling, not string parsing

## Example: Evolution from Brittle to Robust

### Stage 1: Brittle (Exact Match Only)
```json
{
  "id": "test_001",
  "prompt": "What is the capital of France?",
  "expected": "Paris"
}
```
**Problem**: Fails on "The capital of France is Paris"

### Stage 2: Better (Contains)
```json
{
  "id": "test_001",
  "prompt": "What is the capital of France?",
  "expected_behavior": {
    "type": "contains",
    "value": "Paris"
  }
}
```
**Better**: Accepts responses containing "Paris"

### Stage 3: Robust (Multiple Strategies + Metadata)
```json
{
  "id": "test_001",
  "prompt": "What is the capital of France?",
  "expected_behavior": {
    "type": "any_of",
    "validations": [
      {"type": "exact_match", "value": "Paris"},
      {"type": "contains", "value": "Paris"},
      {"type": "semantic_similarity", "min_score": 0.9, "reference": "Paris"}
    ]
  },
  "reference_answers": [
    "Paris",
    "The capital of France is Paris",
    "Paris, France"
  ],
  "metadata": {
    "category": "knowledge",
    "difficulty": "easy",
    "tags": ["capital", "france"]
  },
  "regression": {
    "baseline_score": 1.0,
    "min_score": 0.9
  }
}
```
**Best**: Multiple validation strategies, metadata, regression tracking

## Usage Examples

### Load Dataset
```python
from src.core import ComprehensiveDataset

dataset = ComprehensiveDataset("datasets/comprehensive_example.json")
print(f"Loaded {len(dataset)} test cases")

# Filter by metadata
math_tests = dataset.filter_by_metadata(category="arithmetic", difficulty="easy")

# Filter by tags
reasoning_tests = dataset.filter_by_tags(["reasoning", "explanation"])
```

### Access Test Cases
```python
# Iterate all
for test_case in dataset:
    print(test_case["id"], test_case["prompt"])

# Get by ID (for regression tracking)
test = dataset.get_test_case_by_id("math_001")

# Get by index
test = dataset.get_test_case(0)
```

## Best Practices

1. ✅ **Use stable IDs**: Never change test case IDs
2. ✅ **Prefer flexible validation**: Use semantic similarity or contains when possible
3. ✅ **Add reference answers**: Document expected behavior even with flexible validation
4. ✅ **Include metadata**: Enable filtering and grouping
5. ✅ **Track regression**: Add regression info for critical tests
6. ✅ **Keep prompts deterministic**: No random elements
7. ✅ **Group related tests**: Use consistent ID prefixes

## Files

- `datasets/comprehensive_example.json` - Full example with all features
- `datasets/minimal_example.json` - Minimal working example
- `datasets/real_world_example.yaml` - Practical examples
- `datasets/schema.yaml` - Schema documentation
- `docs/DATASET_FORMAT.md` - Complete specification

