# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] - 2024-01-01

### Added
- Core abstractions: Dataset, ModelAdapter, Metric, Evaluator, EvaluationResult
- Deterministic evaluation runner with regression detection
- Reliability metrics: Faithfulness, Relevance, Tool Accuracy, Latency, Determinism
- Comprehensive dataset format with flexible validation strategies
- CLI interface with `run`, `compare`, and `report` commands
- Model-agnostic backend adapter pattern
- CI/CD integration support with regression failure detection
- Complete documentation suite

### Features
- Deterministic execution (fixed configs, controlled order, explicit seeding)
- JSON-serializable results
- Config-driven evaluation
- Regression tracking and comparison
- Extensible metric and backend system

