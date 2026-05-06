# Python Coding Standards

## Naming Conventions
- Variables and functions: `snake_case`
- Classes: `PascalCase`
- Constants: `UPPER_SNAKE_CASE`
- Private methods/attributes: prefix with `_`
- Avoid single-letter names except loop counters (`i`, `j`)

## Type Annotations
- All function parameters must have type annotations
- All return types must be declared
- Use `Optional[X]` or `X | None` for nullable types
- Use `list[X]`, `dict[K, V]` (not `List`, `Dict` from typing — Python 3.10+)

## Function & Class Design
- Functions must do one thing only
- Max function length: 30 lines
- Max class: 200 lines; split into smaller classes beyond that
- No more than 4 parameters per function; use a dataclass/Pydantic model if more needed
- No nested functions deeper than 2 levels

## Imports
- Standard library imports first, then third-party, then local
- No wildcard imports (`from module import *`)
- Unused imports must be removed

## Error Handling
- Never use bare `except:` — always catch specific exceptions
- Never swallow exceptions silently (`except Exception: pass`)
- Log errors before re-raising or handling
- Use custom exception classes for domain errors

## Docstrings
- All public functions and classes must have docstrings
- Use Google-style docstrings:
  ```python
  def fn(x: int) -> str:
      """Short description.

      Args:
          x: Description of x.

      Returns:
          Description of return value.
      """
  ```

## Testing
- Every function must have at least one unit test
- Test file mirrors source file: `auth.py` → `tests/test_auth.py`
- Test function names: `test_<function>_<scenario>`
- No test should depend on another test's state

## General
- Max line length: 100 characters
- No magic numbers — use named constants
- No commented-out code in production
- f-strings preferred over `.format()` or `%`
