---
name: testing-python-libraries
description: Designs and implements pytest test suites for Python libraries with fixtures, parametrization, mocking, Hypothesis property-based testing, and CI configuration. Use when creating tests, improving coverage, setting up testing infrastructure, or implementing property-based testing.
---

# Python Library Testing

## Quick Start

```bash
uv run pytest                       # Run tests
uv run pytest --cov=my_library      # With coverage
uv run pytest -x                    # Stop on first failure
uv run pytest -k "test_encode"      # Run matching tests
```

## Pytest Configuration

```toml
# pyproject.toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra -q --cov=my_library --cov-fail-under=85"

[tool.coverage.run]
branch = true
source = ["src/my_library"]
```

### Test the installed package, not the source tree

pytest's default `prepend` import mode puts the first directory without an
`__init__.py` on `sys.path` — and with a layout that has a package directory
beside compiled or generated parts (a `python-source` layout for a native
extension, a repo-root package next to `tests/`), `import my_library` then
resolves to the **raw source tree** instead of the installed wheel. The result is
either a spurious `ModuleNotFoundError` (the compiled submodule only exists in the
wheel) or, worse, a green run against code that is not what ships.

Fix it in config so local runs, CI, and a teammate's checkout behave identically,
rather than patching one workflow:

```toml
[tool.pytest.ini_options]
addopts = "-ra -q --import-mode=importlib"
```

`importlib` mode stops pytest from adding test directories to `sys.path`; it
**does not guarantee that imports come from the installed wheel**. The current
working directory can still expose a source package, and an editable install can
redirect imports to another checkout through an import hook.

When verifying what ships, install the wheel non-editably into a fresh environment
and run from outside the source tree. Assert a real public symbol is reachable
and inspect the production module's location, not merely whether import succeeds:

```bash
python -m venv /tmp/wheel-check-env
/tmp/wheel-check-env/bin/python -m pip install /absolute/path/to/dist/my_library-1.0.0-py3-none-any.whl
cd /tmp
/tmp/wheel-check-env/bin/python -c 'import my_library; from my_library import encode; print(my_library.__file__); assert callable(encode)'
```

Confirm the printed path is inside that environment's installed package, not a
checkout. Apply the same location check when running a base-commit control with
an existing environment: exporting the base to a temporary directory does not
prove that an editable import hook actually selected it. A control that imports
the working branch cannot establish that a failure predates the change.

## Test Structure

```
tests/
├── conftest.py           # Shared fixtures
├── test_encoding.py
└── test_decoding.py
```

## Essential Patterns

**Basic test:**
```python
def test_encode_valid_input():
    result = encode(37.7749, -122.4194)
    assert isinstance(result, str)
    assert len(result) == 12
```

**Parametrization:**
```python
@pytest.mark.parametrize("lat,lon,expected", [
    (37.7749, -122.4194, "9q8yy"),
    (40.7128, -74.0060, "dr5ru"),
])
def test_known_values(lat, lon, expected):
    assert encode(lat, lon, precision=5) == expected
```

**Fixtures:**
```python
@pytest.fixture
def sample_data():
    return [(37.7749, -122.4194), (40.7128, -74.0060)]

def test_batch(sample_data):
    results = batch_encode(sample_data)
    assert len(results) == 2
```

**Mocking:**
```python
def test_api_call(mocker):
    mocker.patch("my_lib.client.fetch", return_value={"data": []})
    result = my_lib.get_data()
    assert result == []
```

**Exception testing:**
```python
def test_invalid_raises():
    with pytest.raises(ValueError, match="latitude"):
        encode(91.0, 0.0)
```

For detailed patterns, see:
- **[FIXTURES.md](FIXTURES.md)** - Advanced fixture patterns
- **[HYPOTHESIS.md](HYPOTHESIS.md)** - Property-based testing
- **[setting-up-python-libraries / CI.md](https://github.com/wdm0006/python-skills/blob/main/skills/python/project-setup/CI.md)** - CI/CD test configuration

## Test Principles

| Principle | Meaning |
|-----------|---------|
| Independent | No shared state between tests |
| Deterministic | Same result every run |
| Fast | Unit tests < 100ms each |
| Focused | Test behavior, not implementation |

## Checking that a test exercises production code

Trace the assertion back to a public call. Verify that the test runs the
intended install, observes an actual effect and fails when the behavior is
removed. A mock can confirm arguments while concealing a broken integration.

See [Checking that a test exercises production code](FALSE_GREENS.md) for examples and failure cases.

## Proving regression coverage

Run the new test on the broken and fixed implementations. For a guard, also
force the opposite decision and verify which test fails. Classify equivalent
mutations before adding assertions. Choose values that separate the bug from
the fix, including valid falsy values and threshold boundaries.

See [Proving regression coverage](MUTATIONS.md) for examples and failure cases.

## Changing expected values

Check whether old assertions capture intentional behavior, an output shape
or the defect itself. Derive expected values independently and use tolerances
small enough to distinguish the incorrect result.

See [Changing expected values](ASSERTIONS.md) for examples and failure cases.

## Isolating state and async work

Capture output at the layer where it is written. Fix environment variables,
time zone, clock and global caches before first use. Gate the final asynchronous
operation with an explicit signal so a missing await reliably fails.

See [Isolating state and async work](ISOLATION.md) for examples and failure cases.

See [integration checks](INTEGRATIONS.md) for databases, real clients and opt-in provider trials.

## Checklist

```
Testing:
- [ ] Tests exist for public API
- [ ] Edge cases covered (empty, boundary, error)
- [ ] Unit tests run offline. Run integration checks separately
- [ ] Each regression test verified red against the reverted fix
- [ ] A surviving mutation was classified (inert code vs. real gap) before any test was written
- [ ] New guards mutated both ways (never fires / always fires), each mutation
      attributed to one test; control test for the healthy case kept
- [ ] Absence checked with `is None`, not truthiness (`[]`/`0`/`""` are real values)
- [ ] Fixture values make the buggy and correct readings produce different results
- [ ] Existing assertions on changed output classified (shape-only / pins correct
      value / pins the bug), and every file embedding the old value updated
- [ ] Values from third-party computations asserted differentially, or measured
      and pinned with a tolerance sized to the bug's gap — never estimated
- [ ] No ambient state read unpinned (env vars, module globals, CWD, clock, timezone)
- [ ] Local-day logic tested on a DST-transition day under a pinned `TZ`
- [ ] Coverage > 85%
- [ ] Tests run in CI
```

## Learn More

This skill is based on the [Code Quality](https://mcginniscommawill.com/guides/python-library-development/#code-quality-the-foundation) section of the [Guide to Developing High-Quality Python Libraries](https://mcginniscommawill.com/guides/python-library-development/) by [Will McGinnis](https://mcginniscommawill.com/). See these posts for deeper coverage:

- [Testing with Pytest](https://mcginniscommawill.com/posts/2025-02-04-testing-pytest-intro/)
- [Testing Coverage](https://mcginniscommawill.com/posts/2025-02-09-testing-coverage/)
- [Testing with Tox](https://mcginniscommawill.com/posts/2025-02-13-testing-tox/)
- [Testing with Mocking](https://mcginniscommawill.com/posts/2025-02-16-testing-mocking/)
