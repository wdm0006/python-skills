# Proving regression coverage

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
