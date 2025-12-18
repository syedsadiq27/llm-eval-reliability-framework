"""
Dataset loader for the comprehensive dataset format.

Supports loading datasets with expected_behavior, tool calls, metadata, etc.
"""

import json
import yaml
from pathlib import Path
from typing import Any, Dict, List, Iterator, Optional

from .abstractions import Dataset


class ComprehensiveDataset(Dataset):
    """
    Dataset loader for the comprehensive evaluation format.
    
    Supports:
    - Expected behavior validation (not just text matching)
    - Tool call expectations
    - Reference answers
    - Metadata
    - Regression tracking
    """
    
    def __init__(self, file_path: Path):
        """
        Initialize dataset from JSON or YAML file.
        
        Args:
            file_path: Path to dataset file
        """
        self.file_path = Path(file_path)
        
        with open(self.file_path) as f:
            if self.file_path.suffix in [".yaml", ".yml"]:
                data = yaml.safe_load(f)
            elif self.file_path.suffix == ".json":
                data = json.load(f)
            else:
                raise ValueError(f"Unsupported file format: {self.file_path.suffix}")
        
        # Extract dataset info
        dataset_info = data.get("dataset", data)
        self.version = dataset_info.get("version", "1.0")
        self.name = dataset_info.get("name", "Unnamed Dataset")
        self.description = dataset_info.get("description", "")
        self.created = dataset_info.get("created", "")
        self.tags = dataset_info.get("tags", [])
        
        # Extract test cases
        self._test_cases = dataset_info.get("test_cases", [])
        
        # Validate test cases
        self._validate_test_cases()
    
    def _validate_test_cases(self):
        """Validate test case structure."""
        seen_ids = set()
        
        for i, case in enumerate(self._test_cases):
            if not isinstance(case, dict):
                raise ValueError(f"Test case {i} must be a dictionary")
            
            # Check required fields
            if "id" not in case:
                raise ValueError(f"Test case {i} missing required 'id' field")
            if "prompt" not in case:
                raise ValueError(f"Test case {i} missing required 'prompt' field")
            if "expected_behavior" not in case:
                raise ValueError(f"Test case {i} missing required 'expected_behavior' field")
            
            # Check for duplicate IDs
            test_id = case["id"]
            if test_id in seen_ids:
                raise ValueError(f"Duplicate test case ID: {test_id}")
            seen_ids.add(test_id)
    
    def __iter__(self) -> Iterator[Dict[str, Any]]:
        """Iterate over test cases."""
        yield from self._test_cases
    
    def __len__(self) -> int:
        """Return number of test cases."""
        return len(self._test_cases)
    
    def get_test_case(self, index: int) -> Dict[str, Any]:
        """Get test case by index."""
        return self._test_cases[index]
    
    def get_test_case_by_id(self, test_id: str) -> Optional[Dict[str, Any]]:
        """Get test case by ID."""
        for case in self._test_cases:
            if case["id"] == test_id:
                return case
        return None
    
    def filter_by_metadata(self, **kwargs) -> List[Dict[str, Any]]:
        """
        Filter test cases by metadata fields.
        
        Args:
            **kwargs: Metadata field filters (e.g., category="math", difficulty="easy")
            
        Returns:
            List of matching test cases
        """
        results = []
        for case in self._test_cases:
            metadata = case.get("metadata", {})
            match = True
            for key, value in kwargs.items():
                if metadata.get(key) != value:
                    match = False
                    break
            if match:
                results.append(case)
        return results
    
    def filter_by_tags(self, tags: List[str]) -> List[Dict[str, Any]]:
        """
        Filter test cases by tags (any tag match).
        
        Args:
            tags: List of tags to match
            
        Returns:
            List of matching test cases
        """
        results = []
        for case in self._test_cases:
            case_tags = case.get("metadata", {}).get("tags", [])
            if any(tag in case_tags for tag in tags):
                results.append(case)
        return results
    
    def get_dataset_info(self) -> Dict[str, Any]:
        """Get dataset metadata."""
        return {
            "version": self.version,
            "name": self.name,
            "description": self.description,
            "created": self.created,
            "tags": self.tags,
            "num_test_cases": len(self._test_cases)
        }

