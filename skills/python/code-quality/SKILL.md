---
name: improving-python-code-quality
description: Review Python code for behavior regressions, refactor without changing the public contract, or diagnose Ruff, mypy and type hints. Use for concrete code changes and static analysis. For a whole-library audit use reviewing-python-libraries.
---

# Review Python code by following one caller

Start with a caller and a claim. “This refactor drops failed records from
the result” is actionable if you can show the input, output and affected
caller. Separate behavior defects from style preferences.

## Establish the baseline

1. Read the diff, public signatures, tests and supported Python versions.
   For a review, leave the checkout unchanged. For an edit, keep unrelated
   formatting and dependency changes outside the patch.
2. Find the commands and working directory used in CI. Record the Python,
   Ruff and mypy versions, configured paths and installed extras. Capture
   pre-existing failures. Avoid enabling new global rules during a bug fix.
3. Trace one input through validation, conversion and return. Include the
   error path. Check whether a caller relies on argument identity, laziness,
   exception type, ordering or the distinction between absent and empty.

For a configured src-layout project the following checks are read-only
with respect to source files. Adapt paths and runner to the project.

```bash
ruff check src tests
ruff format --check src tests
python -m mypy src
python -m pytest -q
```

Report individual results. A missing tool, empty test selection or skipped
package leaves the corresponding question open.

## Work through the risky boundary

A cleanup replaces an explicit default with `out = out or []`. Tests
that compare only the returned list pass. A caller supplying an empty
buffer silently loses the write.

```python
def append_label(label: str, out: list[str] | None = None) -> list[str]:
    if out is None:
        out = []
    out.append(label)
    return out


buffer: list[str] = []
assert append_label("paid", buffer) is buffer
assert buffer == ["paid"]
assert append_label("new") == ["new"]
assert append_label("again") == ["again"]
```

Require identity only when the API promises mutation. For a pure function,
test that the original stays unchanged. Use the same reasoning for midnight
(`0`), disabled options (`False`) and intentionally empty strings. If a key
can be absent or explicitly null, a bare `dict.get` can collapse two states.

| Symptom | Next check |
|---|---|
| Clean lint despite a duplicated private function | Check file discovery, rule selection and the [Ruff exemption example](RUFF_CONFIG.md). |
| A typed call returns arbitrary values | Trace the first Any, missing stub or ignored import in [mypy configuration](MYPY_CONFIG.md). |
| An annotation forces a concrete collection or loses the return type | Compare [protocols, generics and overloads](TYPE_PATTERNS.md) against actual caller operations. |
| A timeout becomes a plausible empty result, or order changes across runs | Inspect [partial failures and determinism](FAILURES.md). |

## Deliver the smallest verifiable change

- Rank findings by user impact. Include location, trigger, actual result,
  expected behavior and the smallest correction. Identify assumptions.
- For an edit, reproduce the defect on the old behavior and check the fix
  with the same input. Verify a neighboring valid case. Preserve exception
  context when translating errors and avoid swallowing unexpected failures.
- Run relevant project checks again. Inspect the diff for accidental public
  exports, imports with side effects and changed defaults. If results differ
  between local and CI, reconcile configuration before changing application code.
- If no defect reproduces, say what was covered and which boundaries remain
  unverified. Do not prescribe a rewrite just to satisfy a preference.

## Learn More

This skill is based on the [Code Quality](https://mcginniscommawill.com/guides/python-library-development/#code-quality-the-foundation) section of the [Guide to Developing High-Quality Python Libraries](https://mcginniscommawill.com/guides/python-library-development/) by [Will McGinnis](https://mcginniscommawill.com/). See these posts for deeper coverage:

- [Linting & Formatting with Ruff](https://mcginniscommawill.com/posts/2025-01-30-linting-formatting-ruff/)
- [Understanding McCabe Complexity](https://mcginniscommawill.com/posts/2025-04-24-understanding-mccabe-complexity/)
- [Adding Type Hints](https://mcginniscommawill.com/posts/2025-04-03-pygeohash-type-hints/)
