import json
from unittest.mock import MagicMock

import pytest

from mcp_pyright.mcp import (
    _get_severity_name,
    _get_symbol_kind,
    check_types,
    find_references,
    format_code,
    get_completions,
    get_definition,
    get_document_symbols,
    get_hover,
)


class TestCheckTypes:
    """Tests for check_types function."""

    def test_check_types_with_code(self, mock_subprocess, sample_python_code) -> None:
        """Test type checking with code string."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(
            {
                "generalDiagnostics": [],
                "summary": {"typeCheckingTime": 0.1},
            }
        )
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        result = check_types(code=sample_python_code)

        assert "diagnostics" in result
        assert "file" in result
        assert "typeCheckingTime" in result
        mock_subprocess.assert_called_once()

    def test_check_types_with_file(self, mock_subprocess, tmp_path) -> None:
        """Test type checking with file path."""
        test_file = tmp_path / "test.py"
        test_file.write_text("x: int = 1")

        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(
            {
                "generalDiagnostics": [],
                "summary": {"typeCheckingTime": 0.05},
            }
        )
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        result = check_types(file_path=str(test_file))

        assert "diagnostics" in result
        assert "file" in result
        mock_subprocess.assert_called_once()

    def test_check_types_missing_input(self) -> None:
        """Test that ValueError is raised when neither code nor file_path provided."""
        with pytest.raises(ValueError, match="Either code or file_path"):
            check_types()

    def test_check_types_file_not_found(self) -> None:
        """Test that FileNotFoundError is raised for non-existent file."""
        with pytest.raises(FileNotFoundError):
            check_types(file_path="/nonexistent/file.py")

    def test_check_types_with_errors(
        self, mock_subprocess, invalid_python_code
    ) -> None:
        """Test type checking with type errors."""
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = json.dumps(
            {
                "generalDiagnostics": [
                    {
                        "range": {
                            "start": {"line": 2, "character": 11},
                            "end": {"line": 2, "character": 12},
                        },
                        "severity": 1,
                        "code": "reportGeneralTypeIssues",
                        "message": "Operator '+' not supported for 'int' and 'str'",
                    }
                ],
                "summary": {"typeCheckingTime": 0.1},
            }
        )
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        result = check_types(code=invalid_python_code)

        assert len(result["diagnostics"]) == 1
        assert result["diagnostics"][0]["severity"] == "error"

    def test_check_types_strict_mode(self, mock_subprocess, sample_python_code) -> None:
        """Test type checking in strict mode."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(
            {
                "generalDiagnostics": [],
                "summary": {"typeCheckingTime": 0.1},
            }
        )
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        check_types(code=sample_python_code, type_checker_mode="strict")

        call_args = mock_subprocess.call_args[0][0]
        assert "--strict" in call_args


class TestGetHover:
    """Tests for get_hover function."""

    def test_get_hover_basic(self, mock_subprocess) -> None:
        """Test getting hover information."""
        code = "x: int = 1"
        mock_result = MagicMock()
        mock_result.stdout = json.dumps(
            {
                "hover": [
                    {
                        "contents": "```python\nint\n```",
                        "range": {"start": {"line": 0, "character": 0}},
                        "kind": "python",
                    }
                ]
            }
        )
        mock_subprocess.return_value = mock_result

        result = get_hover(code, 0)

        assert "contents" in result

    def test_get_hover_empty(self, mock_subprocess) -> None:
        """Test getting hover with no symbol."""
        code = "x = 1"
        mock_result = MagicMock()
        mock_result.stdout = json.dumps({"hover": []})
        mock_subprocess.return_value = mock_result

        result = get_hover(code, 0)

        assert result["contents"] == ""


class TestGetCompletions:
    """Tests for get_completions function."""

    def test_get_completions_basic(self, mock_subprocess) -> None:
        """Test getting completions."""
        code = "prin"
        mock_result = MagicMock()
        mock_result.stdout = json.dumps(
            {
                "completionItems": [
                    {
                        "label": "print",
                        "detail": "def print(*objects, sep=' ', end='\\n', file=sys.stdout, flush=False)",
                        "documentation": {
                            "value": "Print objects to the text stream file."
                        },
                        "insertText": "print($0)",
                    }
                ]
            }
        )
        mock_subprocess.return_value = mock_result

        result = get_completions(code, 4)

        assert "items" in result
        assert len(result["items"]) > 0

    def test_get_completions_limit(self, mock_subprocess) -> None:
        """Test that completions are limited to 50 items."""
        many_items = [
            {
                "label": f"item{i}",
                "detail": f"detail{i}",
                "documentation": {"value": ""},
                "insertText": "",
            }
            for i in range(100)
        ]
        mock_result = MagicMock()
        mock_result.stdout = json.dumps({"completionItems": many_items})
        mock_subprocess.return_value = mock_result

        result = get_completions("test", 0)

        assert len(result["items"]) == 50


class TestGetDefinition:
    """Tests for get_definition function."""

    def test_get_definition_basic(self, mock_subprocess) -> None:
        """Test getting definition location."""
        code = "def foo(): pass\nfoo()"
        mock_result = MagicMock()
        mock_result.stdout = json.dumps(
            {
                "definition": {
                    "filePath": "/tmp/test.py",
                    "range": {
                        "start": {"line": 0, "character": 0},
                        "end": {"line": 0, "character": 10},
                    },
                }
            }
        )
        mock_subprocess.return_value = mock_result

        result = get_definition(code, 15)

        assert "filePath" in result


class TestFindReferences:
    """Tests for find_references function."""

    def test_find_references_basic(self, mock_subprocess) -> None:
        """Test finding references."""
        code = "x = 1\nx"
        mock_result = MagicMock()
        mock_result.stdout = json.dumps(
            {
                "references": [
                    {
                        "filePath": "/tmp/test.py",
                        "range": {
                            "start": {"line": 0, "character": 0},
                            "end": {"line": 0, "character": 1},
                        },
                    },
                    {
                        "filePath": "/tmp/test.py",
                        "range": {
                            "start": {"line": 1, "character": 0},
                            "end": {"line": 1, "character": 1},
                        },
                    },
                ]
            }
        )
        mock_subprocess.return_value = mock_result

        result = find_references(code, 5)

        assert "references" in result
        assert len(result["references"]) == 2


class TestGetDocumentSymbols:
    """Tests for get_document_symbols function."""

    def test_get_document_symbols_basic(
        self, mock_subprocess, sample_python_code
    ) -> None:
        """Test getting document symbols."""
        mock_result = MagicMock()
        mock_result.stdout = json.dumps(
            {
                "item": {
                    "children": [
                        {
                            "name": "greet",
                            "kind": 9,
                            "range": {
                                "start": {"line": 1, "character": 0},
                                "end": {"line": 3, "character": 1},
                            },
                            "containerName": "",
                        },
                        {
                            "name": "Calculator",
                            "kind": 5,
                            "range": {
                                "start": {"line": 5, "character": 0},
                                "end": {"line": 8, "character": 1},
                            },
                            "containerName": "",
                        },
                    ]
                }
            }
        )
        mock_subprocess.return_value = mock_result

        result = get_document_symbols(sample_python_code)

        assert "symbols" in result
        assert len(result["symbols"]) == 2

    def test_get_document_symbols_kinds(
        self, mock_subprocess, sample_python_code
    ) -> None:
        """Test that symbol kinds are correctly converted."""
        mock_result = MagicMock()
        mock_result.stdout = json.dumps(
            {
                "item": {
                    "children": [
                        {"name": "func", "kind": 9, "range": {}, "containerName": ""},
                        {"name": "cls", "kind": 5, "range": {}, "containerName": ""},
                        {"name": "var", "kind": 13, "range": {}, "containerName": ""},
                    ]
                }
            }
        )
        mock_subprocess.return_value = mock_result

        result = get_document_symbols(sample_python_code)

        assert result["symbols"][0]["kind"] == "function"
        assert result["symbols"][1]["kind"] == "class"
        assert result["symbols"][2]["kind"] == "variable"


class TestFormatCode:
    """Tests for format_code function."""

    def test_format_code_basic(self, mock_subprocess) -> None:
        """Test formatting code."""
        code = "x=1\ny=2"
        mock_result = MagicMock()
        mock_result.stdout = json.dumps({"fileContents": "x = 1\ny = 2\n"})
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        result = format_code(code)

        assert "formattedCode" in result
        assert result["formattedCode"] == "x = 1\ny = 2\n"


class TestHelperFunctions:
    """Tests for helper functions."""

    def test_get_severity_name(self) -> None:
        """Test severity name conversion."""
        assert _get_severity_name(0) == "error"
        assert _get_severity_name(1) == "error"
        assert _get_severity_name(2) == "warning"
        assert _get_severity_name(3) == "information"
        assert _get_severity_name(4) == "hint"
        assert _get_severity_name(999) == "error"

    def test_get_symbol_kind(self) -> None:
        """Test symbol kind conversion."""
        assert _get_symbol_kind(1) == "file"
        assert _get_symbol_kind(2) == "module"
        assert _get_symbol_kind(3) == "namespace"
        assert _get_symbol_kind(4) == "package"
        assert _get_symbol_kind(5) == "class"
        assert _get_symbol_kind(6) == "interface"
        assert _get_symbol_kind(7) == "enum"
        assert _get_symbol_kind(8) == "enumMember"
        assert _get_symbol_kind(9) == "function"
        assert _get_symbol_kind(10) == "method"
        assert _get_symbol_kind(11) == "property"
        assert _get_symbol_kind(12) == "field"
        assert _get_symbol_kind(13) == "variable"
        assert _get_symbol_kind(14) == "parameter"
        assert _get_symbol_kind(15) == "typeParameter"
        assert _get_symbol_kind(16) == "constant"
        assert _get_symbol_kind(999) == "variable"


class TestParseOutput:
    """Tests for _parse_pyright_output function."""

    def test_parse_valid_json(self) -> None:
        """Test parsing valid JSON."""
        from mcp_pyright.mcp import _parse_pyright_output

        result = _parse_pyright_output('{"key": "value"}')
        assert result == {"key": "value"}

    def test_parse_invalid_json(self) -> None:
        """Test parsing invalid JSON."""
        from mcp_pyright.mcp import _parse_pyright_output

        result = _parse_pyright_output("not valid json")
        assert "error" in result
        assert "raw" in result


class TestErrorPaths:
    """Tests for error handling paths."""

    def test_check_types_pyright_not_found(self, mock_subprocess) -> None:
        """Test error when pyright not found."""
        mock_result = MagicMock()
        mock_result.returncode = 2
        mock_result.stderr = "pyright not found"
        mock_subprocess.return_value = mock_result

        with pytest.raises(RuntimeError, match="Pyright not found"):
            check_types(code="x = 1")

    def test_check_types_parse_error(self, mock_subprocess) -> None:
        """Test handling JSON parse error."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "not valid json"
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        result = check_types(code="x = 1")
        assert "error" in result

    def test_get_hover_json_error(self, mock_subprocess) -> None:
        """Test hover with JSON parse error."""
        from mcp_pyright.mcp import get_hover

        mock_result = MagicMock()
        mock_result.stdout = "not json"
        mock_subprocess.return_value = mock_result

        result = get_hover("x = 1", 0)
        assert result["contents"] == ""

    def test_get_completions_json_error(self, mock_subprocess) -> None:
        """Test completions with JSON parse error."""
        from mcp_pyright.mcp import get_completions

        mock_result = MagicMock()
        mock_result.stdout = "not json"
        mock_subprocess.return_value = mock_result

        result = get_completions("x = 1", 0)
        assert result["items"] == []

    def test_get_definition_json_error(self, mock_subprocess) -> None:
        """Test definition with JSON parse error."""
        from mcp_pyright.mcp import get_definition

        mock_result = MagicMock()
        mock_result.stdout = "not json"
        mock_subprocess.return_value = mock_result

        result = get_definition("x = 1", 0)
        assert result["file"] == ""

    def test_find_references_json_error(self, mock_subprocess) -> None:
        """Test references with JSON parse error."""
        from mcp_pyright.mcp import find_references

        mock_result = MagicMock()
        mock_result.stdout = "not json"
        mock_subprocess.return_value = mock_result

        result = find_references("x = 1", 0)
        assert result["references"] == []

    def test_get_document_symbols_json_error(self, mock_subprocess) -> None:
        """Test document symbols with JSON parse error."""
        from mcp_pyright.mcp import get_document_symbols

        mock_result = MagicMock()
        mock_result.stdout = "not json"
        mock_subprocess.return_value = mock_result

        result = get_document_symbols("x = 1")
        assert result["symbols"] == []

    def test_format_code_fallback(self, mock_subprocess) -> None:
        """Test format code fallback when no output."""
        from mcp_pyright.mcp import format_code

        mock_result = MagicMock()
        mock_result.stdout = ""
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        code = "x=1"
        result = format_code(code)
        assert result["formattedCode"] == code

    def test_format_code_json_error(self, mock_subprocess) -> None:
        """Test format code with JSON parse error."""
        from mcp_pyright.mcp import format_code

        mock_result = MagicMock()
        mock_result.stdout = "not json"
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        code = "x=1"
        result = format_code(code)
        assert result["formattedCode"] == code


class TestLatestDiagnostics:
    """Tests for latest_diagnostics resource."""

    def test_latest_diagnostics_empty(self) -> None:
        """Test latest diagnostics with no prior run."""
        from mcp_pyright import mcp as mcp_module

        mcp_module._last_diagnostics = {}
        from mcp_pyright.mcp import latest_diagnostics

        result = latest_diagnostics()
        # Empty dict after reset
        assert "diagnostics" in result or result == {}

    def test_latest_diagnostics_with_data(self) -> None:
        """Test latest diagnostics with prior data."""
        from mcp_pyright import mcp as mcp_module

        mcp_module._last_diagnostics = {"diagnostics": [], "file": "test.py"}
        from mcp_pyright.mcp import latest_diagnostics

        result = latest_diagnostics()
        assert result["diagnostics"] == []
