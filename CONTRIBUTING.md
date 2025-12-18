# Contributing

This is a minimal, production-focused framework. Contributions should align with the core principles:

- **Deterministic**: Same inputs → same outputs
- **Config-driven**: Behavior controlled via config files
- **Model-agnostic**: Works with any LLM backend
- **No external dependencies**: Beyond standard Python + pydantic

## Development Setup

```bash
pip install -e .
```

## Code Style

- Follow PEP 8
- Use type hints
- Document public APIs
- Keep functions focused and testable

## Adding New Components

### Adding a Metric

1. Create metric class inheriting from `Metric` ABC
2. Implement `name` property and `compute()` method
3. Return JSON-serializable scores with explanations
4. Add to `src/metrics/__init__.py`

### Adding a Backend

1. Create adapter class inheriting from `ModelAdapter` ABC
2. Implement `generate()` and `get_config()` methods
3. Default to deterministic behavior (temperature=0)
4. Register in `src/core/registry.py` if needed

### Adding a Dataset Type

1. Create dataset class inheriting from `Dataset` ABC
2. Implement `__iter__()`, `__len__()`, and `get_test_case()`
3. Add to `src/core/implementations.py`

## Testing

Run tests (when implemented):

```bash
pytest tests/
```

## Documentation

- Update relevant docs in `docs/`
- Keep README focused and concise
- Add examples for new features

