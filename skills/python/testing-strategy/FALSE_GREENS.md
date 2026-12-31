# Checking that a test exercises production code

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

### A guard that only fires on hand-written input

Parsers for scraped pages, vendor payloads and log lines often carry a sanity
guard: "the page parsed but yielded zero records, so raise instead of returning
an empty success." The guard's tests are usually built from a tidy, one-line
fixture the author typed. Real input differs in layout, not content: tags wrap
across lines, values are indented, attributes reorder, numbers gain thousands
separators. A single-line pattern such as `r"([\d,]+) items? in 2024"` matches
the fixture and never matches the live document, where the same text is split
over three indented lines. The guard is inert in production and its test is
green, so the suite reports coverage that does not exist.

```python
# BAD — a hand-typed fixture shaped to fit the regex.
html = "<h2>1,759 items in 2024</h2>"

# GOOD — the shape a real response has: wrapped, indented, spaced.
html = """<h2 class="f4">
      1,759
      items
        in 2024
    </h2>"""
assert parse_total(html, year=2024) == 1759
```

Check this once per guard:

- Capture one real response, trim it to the relevant element (keep its
  whitespace and attribute order) and commit it as a fixture. Re-capture when
  the source changes; do not retype it.
- Make the real-shaped case the guard's test, then loosen the pattern
  (`\s+` between words, `re.S` where needed) and confirm that reverting only the
  pattern fails that case.
- Do not replace the synthetic fixtures with real ones in one sweep before the
  pattern is fixed: they may be the only thing exercising the guard's branch.
  Keep them until a real-shaped case covers the same branch.
- If a real capture is impossible offline, measure the live shape once, by
  hand and with authorization, and record the finding in the issue or PR.
