"""Track evaluation results over time."""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime


class RegressionTracker:
    """Track and compare evaluation runs for regression detection."""
    
    def __init__(self, results_dir: Path):
        """
        Initialize regression tracker.
        
        Args:
            results_dir: Directory containing evaluation result JSON files
        """
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)
    
    def get_baseline(self, baseline_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Get baseline results.
        
        Args:
            baseline_name: Name of baseline run. If None, uses most recent.
            
        Returns:
            Baseline results dictionary or None
        """
        if baseline_name:
            baseline_file = self.results_dir / f"{baseline_name}.json"
            if baseline_file.exists():
                with open(baseline_file) as f:
                    return json.load(f)
            return None
        
        # Find most recent result file
        result_files = sorted(self.results_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        if result_files:
            with open(result_files[0]) as f:
                return json.load(f)
        return None
    
    def list_runs(self) -> List[str]:
        """List all available evaluation runs."""
        return [f.stem for f in self.results_dir.glob("*.json")]

