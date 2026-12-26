# Fetching and incremental backfills

## Harden the request itself when you fetch HTML

Fetching a public web page (no API) with a library's convenience call fails in
three quiet ways, all fixed in the request rather than the parser:

- **No timeout.** Many stdlib/convenience clients (`http.Get`, `urllib` without
  `timeout=`) wait forever on a stalled connection, so one dead page hangs a
  nightly job. Use an explicit client with a deadline, held in one package-level
  variable so tests can swap it.
- **Default client User-Agent.** Some sites answer the stock agent string of a
  language runtime with a 403 or a bot page that parses to "zero rows". Send a
  descriptive UA.
- **Locale-dependent text.** A parser keyed on English display text returns
  zero on a localized page — and zero is indistinguishable from "quiet period".
  Pin `Accept-Language` on the request. This narrows the failure; it does not
  replace keying on a machine-readable attribute (see above).

```go
var scrapeClient = &http.Client{Timeout: 30 * time.Second}

req, _ := http.NewRequest("GET", url, nil)
req.Header.Set("User-Agent", "my-sync-job page fetcher")
req.Header.Set("Accept-Language", "en-US,en;q=0.9")
resp, err := scrapeClient.Do(req)
```

Probe the live endpoint once with the stock client to confirm it really is
rejected before adding headers you cannot justify.

## Bound every retry, and count per unit of work

A `continue` on a "retry" signal, inside a pagination loop, with no counter,
re-requests the same page forever against a persistent 403 or 429. The job does
not crash — it hangs, which no timeout-free supervisor will ever notice.

```python
MAX_RETRIES = 5

retries = 0                       # per page, not per run
while True:
    r = get(url, params={"page": page})
    if is_rate_limited(r):
        if retries >= MAX_RETRIES:
            return items, False   # partial + incomplete flag; warn loudly
        wait_for_reset(r)
        retries += 1
        continue
    retries = 0                   # reset after any success
    ...
```

Counting **per unit of work** and resetting after a success is what lets a long
multi-page fetch ride out repeated rate limits while still bounding retries of a
single stuck page. A per-run counter kills legitimate long jobs; no counter hangs
forever.

**Write down whose job the waiting is.** If the shared handler already slept
until the reset timestamp before returning `"retry"`, a caller that adds its own
`sleep(60)` double-waits — a bug that is invisible in output and only shows up as
a job that takes twice as long as it should. Document the contract once ("the
wait already happened; re-request now") and hold every new caller to it.

## Incremental cursors: re-include the boundary

A job that stores `last_sync` as a timestamp but compares at day granularity
loses the boundary day permanently:

```python
# Bad — skips days <= since. Anything that happened later on the same calendar
# day as the last sync is never re-fetched, and that day's count freezes.
if day_date <= since:
    continue

# Good — truncate the cursor to the comparison's granularity and re-include the
# boundary. Merging is keyed by date, so re-processing that day is idempotent.
if day_date < since.date():
    continue
```

The general rule: an incremental cursor must be exclusive only at the exact
granularity it is stored at. If your merge step is keyed and idempotent — and it
should be — re-processing the boundary unit costs nothing and closes the hole.

Granularity is only half of it. The other half is **which zone each side of the
comparison is expressed in** — and getting that wrong produces a bug whose
direction depends on where the job runs.

The setup is ordinary: the cursor is stamped with a wall-clock `now()` in the
machine's local zone, while the remote keys its data by `YYYY-MM-DD` in UTC. The
obvious fix — truncate the cursor "to a day" — is a silent no-op, because it
truncates in whatever zone the cursor happens to carry:

```python
# Bad — midnight *local*. West of UTC that lands after the UTC-parsed boundary
# day, so the boundary day is still skipped — the exact hole you set out to close.
since_day = since.replace(hour=0, minute=0, second=0, microsecond=0)
day = datetime.strptime(row["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
if day < since_day:
    continue

# Good — convert the cursor into the zone the remote's days are defined in,
# *then* truncate. Both sides now denote the same instant.
since_day = since.astimezone(timezone.utc).replace(
    hour=0, minute=0, second=0, microsecond=0
)
```

For a cursor of `2024-01-15T14:00`, the bad version skips the boundary day at
UTC-5 but not at UTC or UTC+1. Comparing calendar *dates* instead
(`day.date() < since.date()`) has the same defect mirrored: east of UTC the local
date runs ahead of the UTC date, so a cursor of `2024-01-16T00:30+01:00` skips
UTC day `01-15` — which was the incomplete one.

So the sign of the offset decides which failure you get: west of UTC you
over-fetch (free, if the merge is idempotent), east of UTC you silently
under-collect. Both look identical from a UTC runner.

Two rules:

- **Normalize both sides to one explicitly named zone before comparing** — not to
  "whichever zone each value already carries." `astimezone()` on a *naive* cursor
  assumes local, which is right only if local `now()` is what stamped it.
- **Better, remove the zone from the comparison entirely**: store the cursor in
  the units you compare at — the remote's own `YYYY-MM-DD` string, or an
  explicitly-UTC instant — so no later reader has to guess what it meant.

## A trailing window needs a backfill entry point

An incremental sync that only ever fetches "the last N days" (or "since the
cursor") can never recover history older than that window: a first run, a
widened scope, a wiped checkpoint, or a source that was added late all stay
permanently incomplete. Worse, the full-history fetcher often already exists but
is wired to a *different* path (for example, importing a second account), so the
primary account has no way to reach it.

- Give the primary path an explicit, opt-in full-history mode (`--full-history`,
  `--since <date>`) that reuses the same fetcher, checkpointing and idempotent
  merge as the incremental path. Do not make it implicit on "cursor missing"
  alone if that could trigger an unexpected quota-heavy run.
- Confirm the routing by experiment rather than by reading names: run the real
  command against a stub of the remote and record which fetch function and which
  date range it requested.
- A destructive rebuild guard (see the dedicated-repository check) may reject
  the very scaffolding that scheduled operation adds, such as a workflow file
  tracked in the same repository. Decide the recovery story for scheduled
  runs explicitly; do not loosen the guard wholesale.
