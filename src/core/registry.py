"""Registry for metrics, backends, and components."""

from typing import Dict, Type, Any, Callable


class Registry:
    """Central registry for framework components."""
    
    _backends: Dict[str, Type] = {}
    _metrics: Dict[str, Type] = {}
    
    @classmethod
    def register_backend(cls, name: str, backend_class: Type):
        """Register a backend implementation."""
        cls._backends[name] = backend_class
    
    @classmethod
    def get_backend(cls, name: str) -> Type:
        """Get a registered backend class."""
        if name not in cls._backends:
            raise ValueError(f"Backend '{name}' not found. Available: {list(cls._backends.keys())}")
        return cls._backends[name]
    
    @classmethod
    def register_metric(cls, name: str, metric_class: Type):
        """Register a metric implementation."""
        cls._metrics[name] = metric_class
    
    @classmethod
    def get_metric(cls, name: str) -> Type:
        """Get a registered metric class."""
        if name not in cls._metrics:
            raise ValueError(f"Metric '{name}' not found. Available: {list(cls._metrics.keys())}")
        return cls._metrics[name]
    
    @classmethod
    def list_backends(cls) -> list:
        """List all registered backends."""
        return list(cls._backends.keys())
    
    @classmethod
    def list_metrics(cls) -> list:
        """List all registered metrics."""
        return list(cls._metrics.keys())

