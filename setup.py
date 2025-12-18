"""Setup configuration."""

from setuptools import setup, find_packages

setup(
    name="llm-eval-reliability-framework",
    version="0.1.0",
    description="LLM Evaluation & Reliability Framework - Showcase Repository",
    author="Syed Sadiq",
    author_email="",
    url="https://github.com/yourusername/llm-eval-reliability-framework",
    packages=find_packages(),
    install_requires=[
        "pyyaml>=6.0",
        "pydantic>=2.0.0",
    ],
    entry_points={
        "console_scripts": [
            "llm-eval=src.cli.eval_cli:main",
            "llm-eval-runner=src.cli.runner_cli:main",  # Legacy
        ],
    },
    python_requires=">=3.8",
)

