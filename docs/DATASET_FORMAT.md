# Dataset Format Specification

## Overview

The LLM evaluation dataset format is designed to support comprehensive evaluation scenarios while remaining human-editable, versionable, and deterministic.

## Design Principles

1. **Behavior-focused**: Tests expected behavior, not just exact text matches
2. **Flexible validation**: Multiple validation strategies (exact, semantic, regex, custom)
3. **Tool-aware**: Supports function/tool call expectations
4. **Regression-ready**: Built-in support for tracking performance over time
5. **Metadata-rich**: Enables filtering and grouping of test cases

## Dataset Structure

```yaml
dataset:
  version: string          # Dataset format version
  name: string            # Human-readable name
  description: string     # What this dataset evaluates
  created: string         # ISO date (YYYY-MM-DD)
  tags: [string]          # Dataset-level tags
  
  test_cases:
    - id: string          # Unique identifier (required)
      prompt: string      # Input prompt (required)
      
      # Expected behavior (one of the following structures)
      expected_behavior: {...}
      
      # Optional fields
      reference_answers: [string]
      expected_tool_calls: [...]
      tool_call_validation: {...}
      metadata: {...}
      regression: {...}
```

## Field Descriptions

### Top-Level Fields

#### `version` (string, required)
- Format version (e.g., "1.0")
- Enables schema evolution and migration

#### `name` (string, required)
- Human-readable dataset name
- Used for identification and documentation

#### `description` (string, optional)
- Description of what the dataset evaluates
- Helps maintainers understand purpose

#### `created` (string, optional)
- ISO date when dataset was created (YYYY-MM-DD)
- Useful for tracking dataset age

#### `tags` (array of strings, optional)
- Dataset-level tags for categorization
- Enables filtering across datasets

### Test Case Fields

#### `id` (string, required)
- **Unique identifier** for the test case
- **Critical for regression tracking** - must be stable across runs
- Format: alphanumeric with underscores (e.g., "math_001", "reasoning_002")
- **Why stable IDs matter**: Enables comparison of same test across time

#### `prompt` (string, required)
- Input prompt to the LLM
- Can be multi-line
- Should be deterministic (no random elements)

#### `expected_behavior` (object, required)
- Defines how to validate the response
- **This is the key to avoiding brittle tests** - flexible validation strategies

**Supported Types:**

1. **`exact_match`**
   ```yaml
   type: "exact_match"
   value: "expected text"
   ```

2. **`contains`**
   ```yaml
   type: "contains"
   value: "substring"
   case_sensitive: false  # optional, default false
   ```

3. **`contains_all`**
   ```yaml
   type: "contains_all"
   values: ["substring1", "substring2"]
   ```

4. **`regex`**
   ```yaml
   type: "regex"
   pattern: "^pattern$"
   flags: "i"  # optional regex flags
   ```

5. **`numeric_range`**
   ```yaml
   type: "numeric_range"
   min: 0
   max: 100
   tolerance: 0.01  # optional
   ```

6. **`semantic_similarity`**
   ```yaml
   type: "semantic_similarity"
   min_score: 0.8
   reference: "reference text"  # or use reference_answers
   key_concepts: ["concept1", "concept2"]  # optional
   ```

7. **`custom`**
   ```yaml
   type: "custom"
   validator: "validator_function_name"
   params: {...}  # validator-specific parameters
   ```

8. **`any_of`** (multiple validations, any can pass)
   ```yaml
   type: "any_of"
   validations:
     - type: "exact_match"
       value: "Paris"
     - type: "contains"
       value: "Paris"
   ```

9. **`all_of`** (multiple validations, all must pass)
   ```yaml
   type: "all_of"
   validations: [...]
   ```

#### `reference_answers` (array of strings, optional)
- **Reference answers for comparison, NOT validation**
- Used for:
  - Human review
  - Semantic similarity scoring
  - Documentation of expected behavior
- Multiple references show acceptable variations
- **Why separate from validation**: Allows flexible validation while documenting expectations

#### `expected_tool_calls` (array of objects, optional)
- Expected function/tool calls the model should make
- Structure:
  ```yaml
  - function: "function_name"
    arguments: {...}  # Expected arguments
    required: true   # Must be called (default: true)
  ```
- Supports testing function-calling capabilities
- **Why optional**: Not all prompts require tool calls

#### `tool_call_validation` (object, optional)
- Configuration for validating tool calls
- Fields:
  - `strict` (boolean): All required calls must be present
  - `allow_extra` (boolean): Allow calls beyond expected ones
- Default: `strict: true, allow_extra: false`

#### `metadata` (object, optional)
- **Rich metadata for filtering and grouping**
- Common fields:
  - `category`: High-level category (e.g., "arithmetic", "reasoning")
  - `difficulty`: "easy", "medium", "hard"
  - `domain`: Domain area (e.g., "math", "science", "code")
  - `tags`: Array of tags for filtering
  - `author`: Who created the test
  - `created`: Creation date
  - `updated`: Last update date
- **Why important**: Enables running subsets of tests, grouping by difficulty, etc.

#### `regression` (object, optional)
- **Regression tracking information**
- Fields:
  - `baseline_run`: Run ID of baseline evaluation
  - `baseline_score`: Score from baseline run
  - `min_score`: Minimum acceptable score (fails if below)
  - `history`: Array of past run results
- **Why separate**: Enables tracking performance degradation over time

## Why This Format Avoids Brittle Tests

### 1. **Behavior-Focused Validation**

**Problem with exact matching:**
```yaml
# Brittle - fails if model says "The answer is 4" instead of "4"
expected: "4"
```

**Solution:**
```yaml
# Flexible - accepts multiple valid responses
expected_behavior:
  type: "semantic_similarity"
  min_score: 0.8
  key_concepts: ["4", "four"]
```

### 2. **Multiple Validation Strategies**

Instead of one rigid check, supports:
- Exact match (when precision matters)
- Semantic similarity (when meaning matters)
- Regex (when format matters)
- Custom validators (when domain-specific logic needed)

### 3. **Reference Answers vs Validation**

Separates "what we expect" (reference_answers) from "how we validate" (expected_behavior):
- Reference answers: Documentation, human review, semantic scoring
- Expected behavior: Automated validation logic
- Allows flexible validation while documenting intent

### 4. **Stable Identifiers**

- Test IDs remain constant across time
- Enables regression comparison
- Prevents test drift from ID changes

### 5. **Metadata for Context**

- Rich metadata enables:
  - Running subsets of tests
  - Grouping by difficulty/domain
  - Filtering by tags
- Prevents needing separate test files for different scenarios

### 6. **Tool Call Validation**

- Explicitly tests function-calling behavior
- Separates "what to call" from "what to return"
- Avoids brittle string parsing of tool calls

### 7. **Regression Tracking**

- Built-in support for tracking performance over time
- Prevents accidental degradation
- Enables performance monitoring

## Example: Evolution of a Test Case

### Version 1 (Brittle)
```json
{
  "id": "test_001",
  "prompt": "What is 2+2?",
  "expected": "4"
}
```
**Problem**: Fails if model says "The answer is 4" or "Four"

### Version 2 (Flexible)
```json
{
  "id": "test_001",
  "prompt": "What is 2+2?",
  "expected_behavior": {
    "type": "contains",
    "value": "4"
  },
  "reference_answers": ["4", "The answer is 4", "Four"]
}
```
**Better**: Accepts any response containing "4"

### Version 3 (Robust)
```json
{
  "id": "test_001",
  "prompt": "What is 2+2?",
  "expected_behavior": {
    "type": "any_of",
    "validations": [
      {"type": "exact_match", "value": "4"},
      {"type": "contains", "value": "4"},
      {"type": "numeric_range", "min": 4, "max": 4}
    ]
  },
  "reference_answers": ["4", "The answer is 4", "Four"],
  "metadata": {
    "category": "arithmetic",
    "difficulty": "easy"
  },
  "regression": {
    "baseline_score": 1.0,
    "min_score": 0.9
  }
}
```
**Best**: Multiple validation strategies, metadata, regression tracking

## Best Practices

1. **Use stable IDs**: Never change test case IDs once created
2. **Prefer flexible validation**: Use semantic similarity or contains over exact match when possible
3. **Document with reference answers**: Even if using flexible validation
4. **Add metadata**: Enables filtering and grouping
5. **Track regression**: Add regression info for critical tests
6. **Version your datasets**: Use version field for schema evolution
7. **Keep prompts deterministic**: No random elements in prompts
8. **Group related tests**: Use consistent ID prefixes (e.g., "math_001", "math_002")

## Migration Path

If you have existing datasets with simple `expected` fields:

1. Convert `expected` → `expected_behavior` with `type: "exact_match"`
2. Move `expected` value to `reference_answers`
3. Add metadata
4. Add regression tracking for important tests

This maintains backward compatibility while enabling new features.

