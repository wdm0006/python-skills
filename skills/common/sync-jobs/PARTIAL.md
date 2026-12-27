# Handling partial results

## Per-item tolerance must be decided *before* the shared error handler

Jobs accumulate a shared `handle_api_error(response)` helper. These are almost
always **fatal by default**: unknown status → log and exit. That is the right
default for a single-target command and the wrong one for a loop over 900 items,
where one deleted account should skip one item.

The trap is that the skip branch looks present but is dead:

```python
# Bad — handle_api_error raises SystemExit on any non-200, so the skip below
# is unreachable. One 404 aborts the run after 800 successful calls and
# writes no output at all.
r = get(f"/users/{login}")
if r.status_code != 200:
    signal = handle_api_error(r)
    if signal == "retry":
        continue
    log.warning("Skipping user %s due to error", login)   # never runs
    skipped += 1
    continue
```

Branch on the cases you tolerate *before* delegating:

```python
if r.status_code != 200:
    if is_rate_limited(r):
        handle_api_error(r)      # shared wait/retry policy
        continue
    log.warning("Skipping %s: HTTP %s", login, r.status_code)
    skipped += 1
    continue
```

Then report `skipped` in the summary. Two more rules that fall out of this:

- **Grep for other callers** when you change a shared handler's contract. A
  helper that is fatal-by-default with one tolerant caller is a helper whose
  other callers are all one bad row away from discarding a full run.
- **Write output incrementally, or before enrichment.** A job that fetches a
  list, enriches every element, then writes one file at the end loses everything
  to a failure in the last element. Persist the cheap list first.

## Distinguish "zero" from "couldn't fetch"

Aggregators fold a failed fetch into the output as a plausible number. This is
the quietest bug in the whole category, because the artifact looks complete.

```python
# Bad — a rate-limited or transient clones fetch is written out as a confident 0
# and flows into the printed total.
row = {"views": views["count"], "clones": clones.get("count", 0) if clones else 0}

# Good — unknown stays unknown, and the run says how much it lost.
if clones is None:
    incomplete.append((repo, "clones"))
    row["clones"] = None          # or omit the row entirely
```

Related: a run that treats only *some* failures as decisive is inconsistent by
construction. If a `None` from fetcher A increments `skipped` and `continue`s,
but a `None` from fetchers B and C is silently coerced to 0 and dropped from the
aggregate, the trailing "skipped: M" line under-reports and the totals are wrong
in a direction no reader can detect.

**Compare against the sentinel, never truthiness.** Every healthy value in this
position is falsy: a referrer list is `[]` for a target that genuinely has none,
a counter is `{"count": 0}` for a quiet period. So `if not clones:` fires the
incomplete-data warning on complete data — and it quietly repurposes every
empty-result fixture already in your suite, which keeps passing while now
exercising the failure branch. The distinction you are drawing is *unmeasured*
vs. *measured zero*, and only `is None` draws it.

```python fragment
if not referrers:            # Bad — a target with no referrers is not a failure
if referrers is None:        # Good
```

**Put the signal in the artifact, not only on the console.** The common half-fix
names the failed targets in a warning printed after the totals and leaves the
coerced `0` in the exported file. That serves the operator watching the run and
nobody else: a downstream dashboard, a spreadsheet, or a diff against yesterday's
export sees a confident zero with no way to tell it from a quiet period, and the
row still counts as *analyzed* in the run's own summary. If you must keep the
coerced value for schema compatibility, ship the companion signal alongside it —
a `clones_available` column, an `incomplete` block in a manifest, a non-zero exit
— and be explicit in the PR that the file alone remains ambiguous. A warning on
stderr is not a channel; it is a courtesy.

**Cross-check totals against detail when the source gives you both.** If a page
publishes "1,759 contributions in 2024" and your parser extracts zero rows, that
is a parse failure, not an empty year. A positive summary with an empty detail
set must raise; zero-or-absent summary with an empty detail set is a valid empty
result.

**Make sure the guard can fire on real markup.** A cross-check regex written
against a hand-typed fixture is routinely inert in production: real HTML wraps
and indents, so `1,759\n      contributions\n        in 2024` never matches a
single-line `([\d,]+) contributions? in 2024`. A guard that never matches
degrades to "no summary found", which the rule above treats as a *valid* empty
result — the failure it exists to catch passes silently.

- Match with `\s+` between words (or normalize whitespace first), never literal
  spaces.
- Measure it once: capture the real page, run the guard on it, and keep that
  capture as a fixture.
- Don't replace the synthetic fixtures that exercise the guard with real
  captures until the guard is whitespace-tolerant — the synthetic ones may be
  its only coverage.
- Better still, key the parse on an authoritative attribute (a `data-date`,
  an ID) rather than display text, so locale and wrapping can't matter.
