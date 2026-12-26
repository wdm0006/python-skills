# Changing expected values

## Changing Behavior an Existing Test Already Asserts

Before you change any output, read what the suite already claims about it. Three
situations look identical from a green run:

1. **Shape assertions only** — `isinstance(x, float)`, `>= 0`, `"minutes" in
   result`. The behavior is *unspecified*: the test passed before your fix and
   will pass after it, and would have passed on almost any output. Treat this as
   no coverage, not as coverage you must preserve.
2. **The correct value is pinned.** Your "fix" is the regression. Stop.
3. **The buggy value is pinned.** A confident exact-match assertion on wrong
   output makes the defect read as tested-and-intended.

Green is not evidence of intent, and the test cannot tell you which of 2 and 3 you
are in — only the docs, the docstring, or the issue history can. Both shapes occur
in the same file: a renderer that deliberately drops list markers has a test
pinning the marker-free output, and the accidental defect two functions over where
heading text fuses onto the next block has an equally confident pinned test. If
the intent is written down nowhere, writing it down is part of the fix.

**Grep for every assertion that pins the old value — not just the one the issue
named.** A ticket cites the obvious single-case test; the same wrong output is
usually also embedded inside a multi-line `expected` string in some
`test_mixed_content`-style case, where it does not look like the thing you are
changing.

```bash
# search for a distinctive slice of the OLD output, not for the test's name
rg -l 'HeadingBody text' tests/
```

**Prefer a differential assertion over a magic constant.** When the number comes
from a third-party computation you do not control — a readability scorer, a
tokenizer, a formatter — an exact float pins your test to that library's version.
If the dependency is declared unpinned (`"textstat"`, no specifier), a patch
release moves the value and the test goes red with no change in your code. Assert
the *relationship the fix establishes* instead:

```python
# BAD — version-brittle, and it only says "some number came out".
assert readability(MARKDOWN)["flesch"] == 42.80

# GOOD — the property the fix creates: markup must not affect the score.
assert readability(MARKDOWN)["flesch"] == readability(PLAIN_EQUIVALENT)["flesch"]
assert strip_markup(MARKDOWN) == PLAIN_EQUIVALENT      # exact, no library constant
assert len(strip_markup(MARKDOWN).split()) == 27
```

The differential form needs no constant from the dependency at all, and it still
goes red the moment the stripper regresses.

**If you do pin a number, measure it — never estimate.** Derived metrics are not
intuitive, and a tolerance tight enough to be meaningful is tight enough that a
plausible guess fails on the first CI run. Compute it, then paste the result:

```bash
uv run python -c "from mypkg import readability; \
  print(readability(open('tests/data/doc.md').read()))"
```

Size the tolerance against the bug's own gap rather than your confidence: if the
buggy and fixed paths differ by ~29 points, `pytest.approx(42.80, abs=1.0)` is
both a real value assertion and tolerant of a dependency bump.

### Tiny nonzero results need relative tolerance

A fixed absolute tolerance can hide total underflow: an expected `1e-200` and
an incorrect `0.0` differ by less than `1e-6`. Even `pytest.approx`'s default
absolute tolerance accepts zero at that scale. Disable the absolute allowance
when a nonzero result must retain its magnitude:

```python
@pytest.mark.parametrize("magnitude", [1e-200, 1e200])
def test_power_norm_preserves_single_value(magnitude):
    # For a one-element vector, the norm is |x| at either exponent.
    for exponent in (3, 4):
        result = power_norm([magnitude], exponent)
        assert math.isfinite(result)
        assert result == pytest.approx(magnitude, rel=1e-12, abs=0.0)
```

These fixtures distinguish two failures in an unscaled power sum: tiny terms
underflow to zero, while large terms overflow even though the final norm is
representable. Keep a separate exact-zero case; relative error is undefined
when the expected value is zero. Use an absolute allowance only when it reflects
an intentional error budget near zero.

To verify this regression test, temporarily restore the unscaled accumulation
and confirm a named test fails. Also check that replacing the result with zero
fails the tiny-value assertion; a passing assertion there means the tolerance
has erased the behavior the test claims to protect.

**To quote the "before" number in the test's comment, load the old module
directly** — you do not need to check out the old tree:

```bash
git show main:mypkg/parser.py > /tmp/old_parser.py
```

```python
spec = importlib.util.spec_from_file_location("old_parser", "/tmp/old_parser.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
print(readability(old.strip_markup(MARKDOWN)))   # what the buggy path used to yield
```
