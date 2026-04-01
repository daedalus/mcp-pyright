# SPEC.md — mcp-pyright

## Purpose

MCP server that exposes Pyright language server functionality, providing Python type checking, code analysis, and IDE features through the Model Context Protocol.

## Scope

### In Scope
- Type checking Python files using pyright
- Get diagnostics (errors, warnings, info) for Python code
- Get hover information (type hints, docstrings)
- Get code completions
- Get definition locations
- Get symbol information (document symbols)
- Format Python files
- Find references to symbols

### Not Scope
- Editing/modifying Python files (read-only analysis)
- Language client features (notifications to editor)
- Multiple workspace support (single workspace)

## Public API / Interface

### Tools

#### `check_types`
Check types in a Python file or string of code.

```python
def check_types(
    code: str | None = None,
    file_path: str | None = None,
    python_path: str | None = None,
    type_checker_mode: str = "basic"
) -> dict
```

**Parameters:**
- `code`: Python code as string (mutually exclusive with file_path)
- `file_path`: Path to Python file (mutually exclusive with code)
- `python_path`: Optional path to Python interpreter
- `type_checker_mode`: One of "basic", "strict", "overload" (default: "basic")

**Returns:**
- Dictionary with diagnostics (errors, warnings, info), file analyzed, and type checking time

**Error behavior:**
- If neither code nor file_path provided, raises ValueError
- If file_path doesn't exist, raises FileNotFoundError

#### `get_hover`
Get hover information at a specific position.

```python
def get_hover(
    code: str,
    position: int,
    python_path: str | None = None
) -> dict
```

**Parameters:**
- `code`: Python code as string
- `position`: Character position (0-indexed) in the code
- `python_path`: Optional path to Python interpreter

**Returns:**
- Dictionary with contents (markdown), range, and kind

#### `get_completions`
Get code completions at a specific position.

```python
def get_completions(
    code: str,
    position: int,
    python_path: str | None = None
) -> dict
```

**Parameters:**
- `code`: Python code as string
- `position`: Character position (0-indexed) in the code
- `python_path`: Optional path to Python interpreter

**Returns:**
- Dictionary with completion items (label, detail, documentation, insertText)

#### `get_definition`
Get definition location at a specific position.

```python
def get_definition(
    code: str,
    position: int,
    python_path: str | None = None
) -> dict
```

**Parameters:**
- `code`: Python code as string
- `position`: Character position (0-indexed) in the code
- `python_path`: Optional path to Python interpreter

**Returns:**
- Dictionary with definition location (file path, range)

#### `find_references`
Find all references to a symbol at a specific position.

```python
def find_references(
    code: str,
    position: int,
    python_path: str | None = None
) -> dict
```

**Parameters:**
- `code`: Python code as string
- `position`: Character position (0-indexed) in the code
- `python_path`: Optional path to Python interpreter

**Returns:**
- Dictionary with reference locations

#### `get_document_symbols`
Get all symbols in a Python document.

```python
def get_document_symbols(
    code: str,
    python_path: str | None = None
) -> dict
```

**Parameters:**
- `code`: Python code as string
- `python_path`: Optional path to Python interpreter

**Returns:**
- Dictionary with symbol information (name, kind, range, containerName)

#### `format_code`
Format Python code.

```python
def format_code(
    code: str,
    python_path: str | None = None
) -> dict
```

**Parameters:**
- `code`: Python code as string
- `python_path`: Optional path to Python interpreter

**Returns:**
- Dictionary with formatted code

### Resources

#### `diagnostics://latest`
Get the latest type checking diagnostics.

```python
def latest_diagnostics() -> dict
```

## Data Formats

### Diagnostic Format
```json
{
  "file": "path/to/file.py",
  "diagnostics": [
    {
      "range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 10}},
      "severity": "error",
      "code": "reportGeneralTypeIssues",
      "message": "Argument missing for parameter 'x'"
    }
  ],
  "typeCheckingTime": 0.123
}
```

### Completion Item Format
```json
{
  "label": "print",
  "detail": "def print(*objects, sep=' ', end='\\n', file=sys.stdout, flush=False)",
  "documentation": "Print objects to the text stream file.",
  "insertText": "print($0)"
}
```

## Edge Cases

1. **Empty code**: Return empty diagnostics with no error
2. **Invalid Python syntax**: Return syntax error diagnostics
3. **Position out of bounds**: Clamp to valid range
4. **No pyright installed**: Raise RuntimeError with installation instructions
5. **Very large files**: May timeout or return partial results
6. **Position in string/comment**: Return nearest valid symbol

## Performance & Constraints

- Type checking should complete within 30 seconds for files under 10,000 lines
- Use pyright's incremental analysis when possible
- Cache pyright server process to avoid startup overhead
- Memory usage should stay under 500MB for typical workloads
