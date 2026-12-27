# MyPy Configuration Reference

## Strict Configuration

```toml
[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
disallow_untyped_decorators = true
no_implicit_optional = true
warn_redundant_casts = true
warn_unused_ignores = true
warn_no_return = true
warn_unreachable = true
strict_equality = true

[[tool.mypy.overrides]]
module = "tests.*"
disallow_untyped_defs = false

[[tool.mypy.overrides]]
module = "third_party.*"
ignore_missing_imports = true
```

## Gradual Adoption

Use the same import roots, extras, Python target and configuration file as CI.
Start with one typed module. Use per-module overrides for gradual adoption.
Each uncommented setting below applies immediately. Enable the phases separately.
Check the installed wheel from a clean consumer project if a typed library
works locally but downstream users see Any.

```toml
# Phase 1: Basic
[tool.mypy]
python_version = "3.10"
warn_return_any = true

# Phase 2: Require types on new code
disallow_untyped_defs = true
disallow_incomplete_defs = true

# Phase 3: Full strict
strict = true
```

## Common Fixes

```python
# Error: Missing return type
def process(x):  # Add: -> ReturnType
    ...

# Error: Incompatible types
x: str = 123  # Fix: x: int = 123

# Error: Missing type for argument
def func(data):  # Add: data: dict[str, Any]
    ...

# Silence specific line
x = untyped_call()  # type: ignore[no-untyped-call]
```

## Type Stubs

For libraries without type hints:

```bash
# Install stubs
uv add --dev types-requests types-PyYAML

```

When stubs are unavailable, isolate the untyped dependency. An ignored import
can leak Any into callers. Validate values before returning them from a typed
wrapper. Prefer a small local stub for a stable API.

```toml
[[tool.mypy.overrides]]
module = "untyped_library.*"
ignore_missing_imports = true
```
