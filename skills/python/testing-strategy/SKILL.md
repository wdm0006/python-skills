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
- **[../project-setup/CI.md](../project-setup/CI.md)** - CI/CD test configuration

## Test Principles

| Principle | Meaning |
|-----------|---------|
| Independent | No shared state between tests |
| Deterministic | Same result every run |
| Fast | Unit tests < 100ms each |
| Focused | Test behavior, not implementation |

## Tests That Lie: Avoiding False-Green

A passing suite is worthless if it can't fail when the code is wrong. The most
expensive bugs ship under green CI. Audit for these anti-patterns — each is a way
"all tests pass" can mask broken behavior.

**Conditional assertions that vacuously pass.** If the setup silently fails, a
guarded assertion never runs and the test still passes.

```python
# BAD — if the Sphinx build fails, no index.html, so nothing is asserted.
def test_build_includes_css():
    if index_html.exists():            # build broke? test passes anyway.
        assert "theme.css" in index_html.read_text()

# GOOD — assert the precondition, then the behavior.
def test_build_includes_css():
    assert index_html.exists(), "build produced no index.html"
    assert "theme.css" in index_html.read_text()
```

**Over-permissive assertions.** An `or` that can't fail, or a substring match so
loose it accepts wrong output.

```python
assert result.returncode == 0 or "html_static_path" in result.stderr  # masks real failures
assert "ui" in todo.tags                                              # also matches "build"
```

**Presence assertions are blind to duplicates.** `assert X in output` proves that
*at least one* X exists. It cannot tell you that there are two, or which one a
consumer will honor. That is the exact shape of bugs in generated output — HTML
tags, config keys, emitted headers — where a framework's base template and your
override each emit one and they disagree. Extract every occurrence and compare
the whole list.

```python
# BAD — passes with one correct tag, and equally with two conflicting ones.
assert '<link rel="canonical"' in html

# GOOD — pins both the count and the values.
canonicals = re.findall(r'<link rel="canonical" href="([^"]*)"', html)
assert canonicals == ["https://example.com/guide/"]
```

When two emitters produce the "same" tag they often don't format it identically
(one self-closing, one not), so anchor the pattern on the attribute you care
about and stop before the tag close — otherwise the duplicate you're hunting
slips past your regex and the test looks clean. The same rule applies to anything
countable: assert `len(rows) == 2` and the row values, not `assert rows`.

**Mocking the thing under test.** If you patch `_run_command` and only assert the
argv tokens, the test locks in a command that may not exist — it stays green even
after the subcommands or flags it builds are renamed or removed upstream. Mock at
the boundary (the subprocess/HTTP call), then assert on the **parsed result**, not
on the arguments you passed in.

**Fakes that ignore the parameters being tested.** A fake client whose
`list_items` returns all canned rows in one call — ignoring `after` and
pagination — cannot exercise the pagination or incremental-sync logic those
parameters drive, so it stays unverified. Make fakes honor the parameters whose
handling is the point of the test.

**Smoke tests that import the wrong thing.** `python -c "import server"` can print
success by resolving an empty `server/` package that shadows the real `server.py`
— a broken wheel that still "imports." Assert a real symbol is reachable
(`from server import main; main`), not merely that an import name resolves.

**Observation-only smoke steps are not regression checks.** A harness can record
that an active session was replaced, or that an open view still shows an old
counter, then print `PASS` because the scenario completed without an exception.
Screenshots and logged values help diagnosis; they do not assert correctness.
When a known defect is fixed, promote its observation step into an assertion on
the promised behavior rather than keeping the old known-issue label:

```python
# BAD — records stale UI just as happily as updated UI.
observed = read_completion_count()
print(f"PASS: completion count observed as {observed}")

# GOOD — keep the view open across completion to exercise the refresh path.
before = read_completion_count()
complete_session_and_wait_for_ui()
assert read_completion_count() == before + 1
```

Exercise the actual trigger: reopening the view can hide a missing live refresh,
and a session-preservation check must deliver the scheduled event while the
session is active. Assert the relevant state survives that event. Keep diagnostic
observations labelled as observations, and reserve `PASS` for a checked contract.
Verify the updated check fails with the fix reverted; an unchanged green smoke
run cannot establish that the repaired behavior is protected.

**Forgotten mock → silent real network calls.** A test missing its `httpx_mock`
fixture hits the live API: slow, flaky, rate-limited, and silently exercising
nothing deterministic. Add `--disable-socket` (pytest-socket) so any unmocked
network call fails loudly instead of "passing."

**No-op CI gates.** Confirm the gate actually runs the tests:
- `go test ./...` / `pytest` with **zero test files** is a green no-op.
- Files excluded via `--ignore` or `pytest.mark.skip` "because flaky" often fail
  *deterministically* — exclusion hides real breakage, not flakiness.
- Marker filters (`-m "not integration"`) can deselect the only meaningful tests.
  Reproduce CI's exact marker expression locally before trusting green.

**Empty evaluator sets must not mean "all clear."** Auditors, policy engines,
and validation pipelines often compute a score from the enabled rules. A category
filter can accidentally disable every rule; if the scoring code maps
`results == []` to `score = 100`, an unsupported request becomes a silent perfect
pass. Treat an empty post-filter rule set as a configuration/error state, or keep
an aggregate rule enabled when it is the evaluator for every category.

```python
enabled = [rule for rule in rules if rule.supports(requested_categories)]
if not enabled:
    raise NoApplicableRulesError(requested_categories)
results = evaluate(enabled, subject)
```

Regression tests must assert more than the final score: request each supported
category (and representative combinations), assert that at least one rule ran,
and use a known failing subject so a no-op path cannot look clean.

```python
result = audit(known_noncompliant_subject, categories=["bias"])
assert result.rules_evaluated > 0
assert result.issues                 # proves filtering did not bypass evaluation
assert result.overall_score < 100
```

**Tests written around a bug.** Wrapping a call in `try/except RuinError` to make
it pass documents the bug as acceptable. Assert the *correct* behavior and let it
fail until the bug is fixed (use `xfail(strict=True)` to track it without red CI).

### Smoke observations are not regression assertions

A smoke harness can exercise a broken interaction, record its output, and print
`PASS` because no exception occurred. A screenshot or a logged status proves the
scenario ran; it does not prove the behavior is correct. Read the assertions
behind each PASS label before citing a smoke run as regression coverage.

```python
# BAD — records stale UI just as happily as correct UI.
observations["completion_text"] = status.inner_text()

# GOOD — checks the promised result in the same still-open view.
expect(status).to_have_text("1 completed today")
```

After fixing a previously observed defect, promote the observation to an
assertion of the intended behavior. For example, if a background reminder must
not replace an exercise during an active session, capture its identity, trigger
the reminder, wait for the handler to complete, and assert the identity is
unchanged. Reloading the view before checking completion would hide a failure to
refresh the already-open view.

Verify that restoring the old behavior fails that assertion. Keep exploratory
observations labelled as observations, and report them separately from checked
outcomes; a historical known-issue scenario does not become a regression guard
merely because the product fix merged.

## Prove the Test Can Fail: Mutate the Fix

Every regression test makes an implicit claim — *this would have caught the bug*.
The only way to check the claim is to put the bug back and watch the test go red.
Do it once, while the fix is still fresh in your head; it takes a minute and it is
the difference between a regression test and a decoration.

```bash
# 1. revert the fix (git stash, or hand-edit the guard back to its broken form)
# 2. run ONLY the new test — it must FAIL, and for the right reason
uv run pytest tests/test_paths.py::test_symlink_escape_rejected -q
# 3. restore the fix — it must pass
```

**Mutate each half of a compound guard separately.** A fix that validates an input
*and* re-checks the resolved result looks redundant until you revert each half on
its own.

```python
def _resolve_baseline(name: str) -> Path:
    if ".." in name or not NAME_RE.fullmatch(name):   # mutation A
        raise ValueError(name)
    path = (BASE_DIR / f"{name}.json").resolve()
    if not path.is_relative_to(BASE_DIR.resolve()):   # mutation B
        raise ValueError(name)
    return path
```

Reverting A is caught by a `../../etc/passwd` test. Reverting B is caught *only*
by a symlink placed inside the approved directory that points outside it — a test
most suites don't have. If reverting one half leaves the suite green, first
construct a reachable input on which that half changes the result. If one exists,
write the missing test; otherwise classify the mutation as equivalent rather than
claiming a coverage gap (see the section below).

**Test the original bug and a plausible wrong fix.** Restoring the old code
proves the suite detects that implementation; it does not prove the fix handles
nearby failure modes. Choose separate fixtures that distinguish each candidate
from the intended behavior.

For a function that assigns unique keys to repeated labels, restoring the
original label-as-key logic is caught by two identical labels. A plausible wrong
fix adds an occurrence counter but collides with a literal label that already
contains the generated suffix:

```python
# Original bug: repeated labels overwrite each other.
assert unique_keys(["Notes", "Notes"]) == ["Notes", "Notes (2)"]

# Wrong fix: a blind counter generates an already-used literal key.
assert unique_keys(["Notes", "Notes (2)", "Notes"]) == [
    "Notes", "Notes (2)", "Notes (3)",
]
```

The second fixture requires checking each generated candidate against all keys
already assigned, not merely counting occurrences of the base label. Keep the
first fixture too: each test explains a different regression. Mutate the original
implementation and the counter-only implementation separately, record which test
fails for each, then restore the correct code and re-run both. Choose mutations
that model realistic mistakes; arbitrary breakage is not evidence of useful
coverage.

**Know what "red" looks like for the mutation you chose.** A reintroduced bug does
not always surface as a clean assertion failure.

- Remove a retry/iteration cap and the suite **hangs** instead of failing. Run the
  mutated suite under an external timeout — `timeout 60 uv run pytest -q` with no
  output *is* the reproduction. Making the cap merely unreachable (`> 10**9`) is
  the honest mutation; the off-by-one (`>` → `>=`) fails loudly and is the cheaper
  one to re-run day to day.
- Drop an `await` or a `try` in async code and the runner may die with an unhandled
  rejection and a worker crash rather than a named test failure. Still red — read
  the output before concluding your test didn't fire.
- If the mutated run errors during *collection*, no test ran at all and you have
  learned nothing about the test.
- In a compiled language, a mutation can break the **build** instead of a test:
  neutering a guard with `if false {` can leave an import unused, and the run
  prints a compile error and zero `FAIL` lines, so `grep -c FAIL` reads `0` and
  looks like a survivor. Keep the dependency referenced (`if false && (cond) {`)
  and confirm the output names a failing test, not a compiler error.
- Confirm the mutation actually landed. On macOS, BSD `sed -i 's/a/b/' file`
  treats the next argument as a backup suffix and can fail or do nothing, so the
  "mutated" suite runs the unmutated code and passes. Use `perl -i -pe` (same on
  both OSes) and check `git diff --stat` shows the edit before reading any result.

**A hand-written fixture is itself a mutation — of reality.** When the same person
authors both a parser and every fixture it is tested against, both encode the same
assumption, and the suite is green against a guard that cannot fire in production.
A regex requiring single spaces between tokens matches hand-typed single-space
fixtures forever, while the live document renders those tokens across indented
lines. Capture at least one fixture from the real source, commit it, and point the
guard's test at that.

## A Surviving Mutation Is Not Always a Test Gap

Delete a branch, run the suite, stay green — the reflex is to write a test for it.
First ask whether the branch changes behavior at all. An *equivalent mutant* is code
whose removal is unobservable, and no test can (or should) pin it.

```python
def get_count(self, user, day):
    inner = self.counts.get(user)
    if inner is None:          # looks like a guard; is it?
        return 0
    return inner.get(day, 0)   # `self.counts.get(user, {}).get(day, 0)` is identical
```

Common shapes: an early return whose fall-through already yields the same value
(indexing an empty or missing mapping on a *read* returns the default); a
`len(x) < n or` short-circuit that a safer idiom (`str.endswith`) makes redundant;
a defensive init that only matters for one construction path.

An earlier gate can make a later guard redundant. For example, after filtering
scores to finite values, a dispersion calculation requires at least two samples:

```python
finite_scores = [score for score in scores if math.isfinite(score)]
if len(finite_scores) >= 2:
    spread = statistics.stdev(finite_scores)
    if finite_scores:  # redundant: the enclosing gate already guarantees this
        report_spread(spread)
```

Removing the inner check cannot change behavior on this path. Do not weaken the
sample-size gate or bypass it in a fixture just to make that mutation observable.
Instead, test the meaningful boundary: zero or one finite sample must not report
measured dispersion, while two finite samples must. A surviving mutation of the
inner check says nothing about coverage of that outer contract.

- **Classify before writing.** Remove the line, and if the suite stays green, try to
  construct an input where the results differ. Can't? It's inert — delete it or
  leave it, but don't write a test named as if it guards it. A test titled
  "missing user returns zero" that passes with the branch deleted claims coverage it
  doesn't have.
- **Some branches are live only via one path.** A lazily-initialised nested
  container may panic when its init is removed — but only on a bare, hand-built
  object. A fixture produced by the loader/factory is already normalised, so it
  can never exercise the init. Build the fixture the way the failing path would.
- **A short-circuit can be live for a reason a rewrite hides.** A raw slice
  `name[-11:]` needs its length guard to avoid an index error; `endswith` returns
  the same answer without one. Mutating just the guard (not the whole function)
  shows which kind you have, and the boundary input (exactly the suffix, or one
  character short) is the fixture that proves it.
- **Say so in the PR.** "Branch X is behaviorally inert (mutation leaves all N tests
  green; no input distinguishes it)" is a finding, not a failure. Report only
  mutations that model a plausible regression *and* turn a named test red.

## Mutate in Both Directions: A Guard Can Also Fire Too Often

A fix that adds a conditional — a warning on incomplete data, a validation check,
a flag that suppresses a claim — has *two* plausible wrong implementations, not
one: it never fires (the original bug), or it always fires (over-broad). The
regression test you naturally write covers only the first. Mutate both ways.

```python
# The fix: warn when a sub-fetch failed, so a partial total isn't read as complete.
if failed_sources:
    log.warning("counts UNDERCOUNT: no data from %s", ", ".join(failed_sources))

# Mutation 1 — the original bug. Delete the tracking so the list is always empty.
# Mutation 2 — over-broad. Drop the condition, or write `if not sources:`.
```

**The control test is the one that catches mutation 2, and it looks vacuous.** A
test asserting that a fully successful run emits *no* warning passes on the
pre-fix code by construction, so it reads like it proves nothing and gets cut in
review. It is the only test that fails when the warning becomes unconditional.
Keep it, and name the pairing explicitly in the PR body so a reviewer doesn't
delete half the coverage:

| mutation                              | test that goes red                 |
| ------------------------------------- | ---------------------------------- |
| tracking removed (never warns)        | `test_failed_source_warns`         |
| condition removed (always warns)      | `test_healthy_run_emits_no_warning`|

**Truthiness is how guards become over-broad.** The over-firing mutation is rarely
a deliberate edit — it is `if not x:` where the intent was "this value is absent".
`None` means *unmeasurable / the fetch failed*; `[]`, `0`, `0.0` and `""` are
legitimate healthy results that a truthiness check silently folds in with it.

```python
# BAD — fires on a resource that genuinely has no referrers, or a real count of 0.
if not referrers:
    warn_incomplete(name)

# GOOD — only the sentinel means "we don't know".
if referrers is None:
    warn_incomplete(name)
```

A useful tell that you got this wrong: existing fixtures that pass empty
collections start emitting the new warning. If adding a guard turns unrelated
tests red, read those failures as the over-broad mutation reporting itself rather
than as fixtures needing an update.

**Attribute each mutation to exactly one test.** When a fix has several parts,
revert them one at a time and record which test fails for each. "Deleting only
the `bool` short-circuit fails exactly one test" is a checked statement; "the
suite covers this" is not. A part whose removal leaves the suite green is a gap.

## Edge-Case Tests That Pass on the Unfixed Code

When a fix adds explicit guards for degenerate inputs (empty query, blank text,
zero-length sequence), the natural tests — "empty input returns 0" — often pass
on the **original buggy code too**, because some other layer already produced the
same answer: `list.count("")` is `0`, a character-based estimator returns `0.0`
for whitespace, `sum([])` is `0`. Such a test is green before and after, so it
looks like coverage for the guard and guards nothing about the bug.

```python
# Passes on the buggy matcher AND the fixed one — the old path did `tokens.count("")`.
def test_empty_keyword_has_zero_density():
    assert density("some text", "") == 0

# Only these fail on the original: they exercise the behavior the fix changed.
def test_phrase_requires_contiguous_tokens():
    assert density("artificial methods improve intelligence", "artificial intelligence") == 0
```

- **Run each new test against the pre-fix code** (revert the fix, or extract the
  base commit into a temp dir) and record which ones go red. Only those are the
  regression tests; the rest are documentation of edge behavior and should be
  named that way.
- **Mutate the explicit guards separately** from the core change. Deleting just
  the `if not tokens: return 0` guard is the only mutation the empty-input test
  can catch — and only if the core change no longer yields `0` there on its own.
- **The bug and the plausible wrong fix need different fixtures.** Reinstating
  first-token matching is caught by a text containing only the phrase's first
  word; an "all words present anywhere" rewrite is caught only by a text that
  contains both words *apart*. One fixture set rarely covers both.

## Pick Fixture Values That Separate the Bug From the Fix

A test survives mutation most often because its *data* cannot tell the two
implementations apart. Before writing the assertion, work out what the buggy
version would produce from your fixture. If it produces the same number, the
fixture is the problem — change it, not the assertion.

**Order-sensitive readings need a fixture whose ends differ.** A summary that
prints the latest value from an already-sorted frame reads `.iloc[0]` when the
sort is descending and `.iloc[-1]` when it is ascending; both are one character
apart and only one is right. A single-row or flat fixture makes them agree.

```python
# BAD — every row carries the same total, so first and last agree and the
# assertion holds against either reading.
rows = [{"day": "2024-01-01", "cumulative": 5}]

# GOOD — strictly increasing across three days: 2, then 5, then 9. Only the
# correct reading yields 9.
rows = [
    {"day": "2024-01-01", "cumulative": 2},
    {"day": "2024-01-02", "cumulative": 5},
    {"day": "2024-01-03", "cumulative": 9},
]
assert "Final cumulative stars: 9" in captured.messages
```

**For per-group derived columns, the two readings must disagree on every row.**
A gap/delta/rank column computed per group and the same column computed over the
globally sorted table often coincide for most rows; interleaving two groups is not
enough on its own — the values have to come out different. Two items per group,
timed so the within-group spacing and the global spacing diverge, is the smallest
fixture that pins it:

| group | dates                    | per-group gaps | global-sort gaps |
| ----- | ------------------------ | -------------- | ---------------- |
| A     | 2024-01-01, 2024-01-11   | 10.0           | 5.0, 5.0, 10.0   |
| B     | 2024-01-06, 2024-01-21   | 15.0           | (one blank)      |

Per group there are two blanks and gaps of 10.0 and 15.0; globally there is one
blank and no value matches. Assert the exact numbers *and* the blank count.

**A fixture that reproduces the bug's magic constant proves nothing.** When the
defect is a redundant fixed wait of 60 seconds and the legitimate code path also
falls back to 60 seconds when a header is missing, a fixture that omits the header
passes on both. Supply a value that makes the legitimate result distinct — a reset
header five seconds out — so the extra wait is visible.

**Random selection is not sampling without replacement.** A picker that avoids
only the previous item may legitimately return `A, B, A`. Requiring every item
in a routine to be distinct makes the test flaky and silently demands a stronger
product contract. Assert the promised invariant instead:

```python
# BAD — a valid later repeat fails this assertion.
assert len(set(picks)) == len(picks)

# GOOD — for a catalog with at least two eligible items, only neighbors must differ.
assert len(picks) == requested_count
assert all(item in eligible_items for item in picks)
assert all(left != right for left, right in zip(picks, picks[1:]))
```

Use controlled random choices that attempt to repeat the previous item so the
test deterministically exercises repeat avoidance; a lucky random run is not
coverage. Include a later repeat in the fixture to keep `A, B, A` legal. Test the
single-eligible-item case separately: repetition is unavoidable there, and the
picker must still return rather than retry forever. Confirm that removing the
repeat-avoidance logic makes the controlled multi-item test fail.

**Record the sequence, not the fact.** A no-op stub answers "did it sleep?" and
nothing else. Collect the arguments instead and assert the whole call sequence;
that is what catches one extra call in the middle.

```python
# BAD — passes whether the code sleeps once or twice.
monkeypatch.setattr("mypkg.client.time.sleep", lambda _s: None)

# GOOD — the sequence is the assertion.
sleeps: list[float] = []
monkeypatch.setattr("mypkg.client.time.sleep", sleeps.append)
...
assert sleeps == [reset_wait, 0.1]   # reset wait, then the post-success pause
```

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
## Asserting on Where Output Goes: Redirect in the Test Body

A test that checks logging or CLI output went to stderr (not stdout) often builds
a `StringIO`, patches `sys.stderr` in a **fixture**, then constructs a handler in
the test. That fails confusingly: pytest's capture manager reinstates its own
capture objects between the setup and call phases, so a handler built during the
test binds pytest's stream, the `StringIO` stays empty, and the "Captured stderr
call" section shows the record you were looking for. The same test passes under
`-s`, which makes it look flaky.

```python
import contextlib, io, logging

def test_records_go_to_stderr_not_stdout():
    err, out = io.StringIO(), io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
        configure_logging({"level": "INFO"})     # builds the handler *inside*
        logging.getLogger("app").info("hello")
    assert "hello" in err.getvalue()
    assert out.getvalue() == ""                  # protocol stream stays clean
```

- Redirect **inside the test body**, and build the handler there too; it behaves
  the same with and without `-s`.
- To assert on *what* was logged (not where), use `caplog` and the logger name.
- If the code under test calls `logging.basicConfig(force=True)`, restore the root
  logger's handlers and level in a fixture teardown or every later test inherits them.

## Ambient State: Tests That Only Pass on Your Machine

A test that reads state it never set — environment variables, a module-level
cache, the working directory, the clock — is testing the machine as much as the
code. These are the tests that pass locally and fail in CI, or pass or fail
depending on which test ran first. Pin every input the code reads.

**Pin every variable that feeds a lookup, not just the one you know about.**
Config-directory resolution is the classic trap: setting `HOME` looks sufficient,
but on Linux the XDG variables are set independently of `HOME`, so the lookup
ignores your temp dir and every test shares one real config directory. One test's
corrupt fixture then leaks into the next, and run order decides who fails.

```python
# BAD — HOME alone. macOS ignores XDG entirely, so this passes locally forever
# and only ever fails on Linux CI.
monkeypatch.setenv("HOME", str(tmp_path))

# GOOD — pin every input to the resolution.
monkeypatch.setenv("HOME", str(tmp_path))
monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
```

When a platform difference decides whether a variable is read, the incomplete
version of the test is not "mostly right" — it is untested on exactly the
platform that runs CI.

**Import-time configuration breaks collection, not tests.** A settings object
built at module scope (`settings = Settings()`) is evaluated on import, so a
missing variable fails *collection* — before any fixture runs, so no fixture can
fix it. Declare the variables where collection can see them (pytest config, or a
root `conftest.py`), mirroring the `env:` block CI uses. Better: build config in a
factory the test can call with overrides, so importing the module is inert.

**Module-level globals outlive the test that populated them.** A cache like
`_analyzers = None` keeps one test's mocks alive for every later test. Reset it
*before and after* — the trailing reset is what stops the last test in a file from
leaking into the next file.

```python
@pytest.fixture(autouse=True)
def reset_analyzer_cache():
    app._analyzers = None
    yield
    app._analyzers = None
```

Resetting a mock has the same trap: `reset_mock()` clears recorded calls but
**keeps** `return_value` and `side_effect`, so a stub set in one test still
answers in the next.

```python
m.reset_mock()                                       # calls cleared; stub still returns 42
m.reset_mock(return_value=True, side_effect=True)    # actually resets the stub
```

**The working directory is an input.** Code that shells out inherits the process
CWD. A test asserting "runs against the path I passed" is vacuous when the test's
own CWD is already a valid project — it passes whether or not the path is
threaded through at all. Move away first, so the fallback would actually fail.

```python
def test_runs_against_given_path(tmp_path, monkeypatch, project):
    monkeypatch.chdir(tmp_path)          # empty: a CWD fallback errors here
    assert not run_tool(project_path=str(project)).startswith("Error")
```

**Freeze the clock and keep it frozen.** Restoring the real clock mid-test — to
wait on something — silently hands wall-clock time back to any date logic that
runs afterward. A business-hours branch then follows whatever the runner's local
time happens to be, so the suite is green during the day and red at night. Drive
the pending work deterministically instead of sleeping inside a frozen-clock test.

**Pin the timezone, and test the days that are not 24 hours long.** Code that
groups by local calendar day, computes "midnight today", or adds `24 * 3600`
seconds is correct on most days and wrong on a DST transition (a 23- or 25-hour
day). A frozen clock does not help: the same instant lands on a different local
day depending on the runner's zone, so the test passes on a UTC CI box and on a
developer laptop for different reasons. Choose a zone with DST, a date on a
transition, and assert exact per-day values.

The process zone is read once at startup in many runtimes (Node, C-library
`localtime`), so changing the environment variable inside the test is too late.
Run the code under test in a child process with the zone set:

```python
def test_daily_totals_on_spring_forward_day():
    env = {**os.environ, "TZ": "America/New_York"}   # 2025-03-09 has 23 hours
    out = subprocess.run(
        ["node", "summarize.js", "fixtures/dst_week.json"],
        env=env, capture_output=True, text=True, check=True,
    ).stdout
    assert json.loads(out)["2025-03-09"] == 7        # exact, not "> 0"
```

In pure Python, prefer passing an explicit `ZoneInfo` into the function; where the
code uses the ambient zone, set `TZ` and call `time.tzset()` (POSIX only) in a
fixture and restore it afterward. Also write the midnight case: an event at
exactly 00:00 local belongs to the new day, and a future event must not leak into
today's total.

## Prove Async Completion Ordering

An immediately resolved mock can hide a missing `await`: the side effect finishes
before the test checks the response anyway. Call counts prove an operation was
started, not that it completed. Hold the operation pending, assert that success
is still pending, then release it and check the result.

Gate the **last operation that success promises**. If rescheduling clears an old
schedule and then creates a new one, gating only `clear` proves nothing about
whether `create` is awaited. Likewise, a completed storage write does not prove
that a subsequent notification was delivered.

```python
# Illustrative contract: handle_save() awaits publish() before returning success.
def test_success_waits_for_publish(monkeypatch):
    import asyncio
    from my_library import service

    async def scenario():
        entered = asyncio.Event()
        release = asyncio.Event()

        async def gated_publish(*args, **kwargs):
            entered.set()
            await release.wait()

        monkeypatch.setattr(service, "publish", gated_publish)
        task = asyncio.create_task(service.handle_save())
        try:
            # Bound the wait so a missing call fails instead of hanging.
            await asyncio.wait_for(entered.wait(), timeout=1)
            await asyncio.sleep(0)  # yield to runnable tasks; no wall-clock delay
            assert not task.done(), "success returned before publish completed"
            release.set()
            assert await asyncio.wait_for(task, timeout=1) == {"success": True}
        finally:
            release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    asyncio.run(scenario())
```

Keep the handler real and replace only its external boundary. If completion
means persisted state, let the gated fake apply the write **after** release,
rather than changing its in-memory store before waiting. Add a rejection case
at the same boundary: failed completion must not produce success, and the
exception must be handled according to the public error contract. Verify the
ordering test turns red when the final operation is scheduled without awaiting
it; reverting an await on an earlier operation tests a different claim.

## Checklist

```
Testing:
- [ ] Tests exist for public API
- [ ] Edge cases covered (empty, boundary, error)
- [ ] No external service dependencies (mock them)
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
