---
name: running-resumable-sync-jobs
description: Design resumable imports, batch workers and paginated sync jobs. Use for checkpoints, partial failure, bounded retries, dry runs and quota recovery.
---

# Running Resumable Sync Jobs

A sync job is a loop over N items against a service that will fail partway
through. Everything hard about these jobs is what happens on item K of N: what
the process reports, what it wrote down, and what the *next* run does with that.
Get the happy path right and you still ship a job that silently under-collects,
double-applies, or bills for work it never did.

## The exit code is the only thing automation reads

The most common failure: per-item errors are printed as warnings, the loop
`continue`s, and the run finishes by saving state, committing, printing
"Sync complete!" and returning success. A cron wrapper, a CI step, or a
supervisor sees exit 0 and reports a healthy job forever.

```python
# Bad — the warning goes to a log nobody reads; the process says "fine".
for user in users:
    try:
        mirror(user)
    except MirrorError as e:
        print(f"Warning: failed to mirror {user}: {e}")
        continue
save_state(); commit(); print("Sync complete!")
return 0

# Good — failures are counted and surfaced in the status the caller can act on.
failed = []
for user in users:
    try:
        mirror(user)
    except MirrorError as e:
        log.error("failed to mirror %s: %s", user, e)
        failed.append(user)
save_state()           # keep the work that succeeded
if failed:
    log.error("%d of %d targets failed: %s", len(failed), len(users), failed)
    return 1           # or 2, if you want "partial" distinguishable from "total"
return 0
```

Continuing past a failure is usually right — you want the other 99 items. What
is never right is continuing *and* claiming success. If partial success must be
acceptable to the caller, make it an explicit opt-in (`--allow-partial`), not the
default silence.

## Checkpoint what actually happened, not what you attempted

Resumable jobs record "item X is done" so the next run skips it. Two ways that
record goes wrong, and both are worse than no checkpoint at all:

**Attempted-but-unfinished recorded as done.** State is saved for everything
processed before the failure, so the next run skips those and the post-failure
items stay pending forever — and because the run exited 0, nothing ever says so.
This is the exit-code bug above compounding into permanent data loss.

**Finished-but-not-recorded.** A batch applies its units one at a time
(N commits, N rows, N API calls) and the helper returns only an error when unit
K fails — no count of the K−1 that landed. The caller leaves that item's state
untouched, so the next run recomputes the *whole* delta and re-applies the units
that already succeeded. Every retry over-applies.

```python
# Bad — the caller learns nothing about how far the batch got.
def apply_batch(units) -> None:
    for u in units:
        apply(u)            # raises on failure; K-1 side effects already landed

# Good — report progress alongside the failure so state can advance.
def apply_batch(units) -> int:
    """Returns the number of units successfully applied."""
    applied = 0
    for u in units:
        try:
            apply(u)
        except Exception:
            raise PartialBatch(applied) from None
        applied += 1
    return applied
```

Either report the partial count and check it in, or make the unit of work atomic
(one transaction, one commit) so "some of it happened" is not a reachable state.
Pick one deliberately; the default — raise and discard the count — is the bug.

## Checkpoint validation and persistence

Validate persisted types and ranges before resuming. Reject unusable state
explicitly and replace the file atomically with the intended permissions.
Test an interrupted write against a previously valid checkpoint.

See [Checkpoint validation and persistence](CHECKPOINTS.md) for examples and failure cases.

## Handling partial results

Decide which failures are fatal before entering the loop. Preserve missing observations separately from zero and propagate incomplete status to callers. See [Handling partial results](PARTIAL.md) for details.

## Fetching and incremental backfills

Set timeouts and a retry budget per unit of work. Keep cursors stable across
retries, include boundary records and deduplicate them. Give trailing windows
a separate backfill path. Test overlapping pages and partial failure.

See [Fetching and incremental backfills](FETCHING.md) for examples and failure cases.

## Dry-run must perform every in-memory mutation the real run does

Gate persistence and external side effects. Never gate the in-memory state
changes the preview loop reads, or the preview describes a different job than the
one that will run.

```python
# Bad — under --dry-run the counters are never cleared, so the preview computes
# incremental deltas and reports "nothing to do", while a real --rebuild would
# re-apply the entire history.
if rebuild and not dry_run:
    state.clear_all_progress()

# Good — clear in memory always; only the write is gated.
if rebuild:
    state.clear_all_progress()
...
if not dry_run:
    save_state(state)
    rewrite_history()
```

Also make destructive scope explicit in the preview. A `--rebuild` that recreates
history by removing every tracked file is correct only in a dedicated
single-purpose repo; run it where other content lives and it deletes that too.
Say what will be removed, not just what will be added.

## Sort anything you rebuild from a map before committing it

If the job's output is a **committed** file (a mirror, a stats snapshot, a
lockfile-like index), rebuilding a slice from a hash map is a bug in any language
with randomized iteration (Go maps, Python sets, many JSON libraries). The content
is right but the order changes every run, so each sync produces a large,
unreviewable diff and "did anything actually change?" becomes unanswerable.

```go
// Bad — map iteration order is random; the file is rewritten shuffled each sync.
for date, n := range byDate { out = append(out, Entry{date, n}) }

// Good — sort on a stable key. ISO `YYYY-MM-DD` strings sort chronologically
// as plain strings, so no time parsing is needed.
sort.Slice(out, func(i, j int) bool { return out[i].Date < out[j].Date })
```

Apply it at every code path that rebuilds the slice (merge, rebuild, import),
not just the one you noticed. Test it by running the merge on input whose natural
order differs from the expected one and asserting the exact output order — and
ideally that a second no-op sync produces a byte-identical file.

## Releasing reservations

Track the reservation owner. Compensate once if work never starts, and
reconcile uncertain outcomes before returning capacity to the pool.

See [Releasing reservations](QUOTAS.md) for examples and failure cases.

## Testing these paths

- **Assert the exit code**, not just stdout. A test that only checks for a
  warning string passes on the version that exits 0.
- **Record sleep durations, don't stub them away.** `monkeypatch.setattr(mod,
  "sleep", sleeps.append)` lets you assert the exact sequence
  (`assert sleeps == [reset_wait, 0.1]`), which is what catches a redundant extra
  wait. A no-op `lambda _s: None` cannot.
- **Make the error persistent** when testing a retry cap: serve a reusable
  error response and assert the request count for the stuck page. Also match on
  the response *body* if that is what your handler branches on — status alone may
  not select the branch you think.
- **A missing cap makes the suite hang, not fail.** Run the mutated suite under
  an external timeout; no output within N seconds *is* the reproduction.
- **Fail one sub-fetch while the primary one succeeds.** Undercounting only
  appears when part of an item's data lands and part doesn't. Serving a plain
  non-rate-limit `403`/`404` for just the secondary URL takes the fetcher's skip
  branch with no retry and no clock to patch — much lighter than driving the
  persistent-rate-limit path. Pair it with a control test asserting a fully
  successful run emits *no* incomplete-data warning: the two plausible wrong
  implementations are dropping the tracking and warning unconditionally, and
  neither test catches both.
- **Pin the timezone, and test both sides of UTC.** A cursor comparison that
  mixes zones fails in opposite directions east and west of UTC, and not at all
  on the UTC runner that CI uses. Set `TZ` (or construct the cursor with an
  explicit `tzinfo`) and assert the boundary unit is re-included at a negative
  offset, a positive one, and UTC. One zone proves nothing.
- **When the job writes through git, fail one source with a scoped hook, not a
  blanket one.** A catch-all `pre-commit` hook that always exits 1 also rejects
  the job's own bookkeeping commit (the metadata/state commit made after the
  per-item work), so the run dies at "failed to commit" and never reaches the
  per-item failure path you meant to reproduce. Use a `commit-msg` hook that
  greps the message for the one source's marker (`grep -q 'mirror from alice'
  "$1" && exit 1`) so only that item's commits fail and the bookkeeping commit
  goes through. Then assert: the other items completed, state and push still
  happened, and the exit code is non-zero.
- **Test the resume, not just the run.** Fail item K, then run again against the
  same state and assert the remaining items are attempted and the completed ones
  are not re-applied. A single-run test cannot see either checkpoint bug.

## Checklist

- [ ] Non-zero exit (or an explicit `--allow-partial`) when any item failed
- [ ] Failure count and the failing identifiers appear in the final summary
- [ ] Checkpoints record only completed work; partial batches report their count
- [ ] Checkpoint written via same-dir temp + fsync + rename, mode pinned, temp cleaned on failure
- [ ] Per-item tolerance branches *before* the shared, fatal-by-default handler
- [ ] Skip/dead branches verified reachable (grep the handler's other callers)
- [ ] Output written incrementally, or the cheap pass persisted before enrichment
- [ ] Failed fetches are `None`/absent in the artifact, never a coerced `0`
- [ ] Availability checked with `is None`; `[]` and `0` stay healthy values
- [ ] A reader of the exported file alone can tell "unavailable" from "zero"
- [ ] Summary-vs-detail contradiction raises instead of returning empty
- [ ] That cross-check is whitespace-tolerant and verified against real captured markup
- [ ] Every retry loop is bounded, counted per unit, and reset after a success
- [ ] The "who waits" contract is documented and no caller double-sleeps
- [ ] Cursor comparisons normalize both sides to one named zone, and are tested
      east and west of UTC — not just on the UTC runner
- [ ] Incremental cursor re-includes the boundary unit; merge is idempotent
- [ ] Older history is reachable from the primary path via an explicit backfill mode
- [ ] Dry-run mutates in-memory state identically; only writes are gated
- [ ] Committed output rebuilt from a map is sorted on a stable key; a no-op sync is byte-identical
- [ ] Reservations have a compensating, period-guarded, non-negative refund
- [ ] Tests assert exit codes, sleep sequences, request counts, and a resumed run

Related: **improving-python-code-quality** for making in-process errors visible
at the call site, and **testing-python-libraries** for proving a regression test
can actually fail.
