from unittest.mock import patch

import pytest


@pytest.fixture
def sample_python_code() -> str:
    """Sample Python code for testing."""
    return """
def greet(name: str) -> str:
    return f"Hello, {name}!"

class Calculator:
    def add(self, a: int, b: int) -> int:
        return a + b
"""


@pytest.fixture
def invalid_python_code() -> str:
    """Invalid Python code for testing."""
    return """
def foo(x: int, y: str) -> int:
    return x + y
"""


@pytest.fixture
def mock_subprocess() -> patch:
    """Mock subprocess.run for testing."""
    with patch("subprocess.run") as mock:
        yield mock
