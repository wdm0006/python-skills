# Deadlines and local calendar boundaries

## A stored deadline must be a usable `Date`, not just a number

Snooze/pause features persist an epoch-millisecond deadline and compare it to
`Date.now()`. Storage hands back whatever was written, so validate on read:

```js
const MAX_DATE_MS = 8.64e15;           // largest time a JS Date can represent
function readDeadline(raw) {
  return Number.isSafeInteger(raw) && Math.abs(raw) <= MAX_DATE_MS ? raw : null;
}
const paused = (d) => d !== null && d > Date.now();   // strict: expiry instant is "not paused"
```

A finite but oversized value (`1e20`) passes `Number.isFinite`, then
`new Date(raw)` is `Invalid Date` and the popup renders "Paused until Invalid Date"
forever. `null`/`NaN`/strings must read as "not paused", never as a deadline. Test
the exact-expiry boundary (`deadline === now` is expired) and an over-range value.

## Calendar summaries need calendar-boundary tests

A local activity calendar groups by local day, not by elapsed 24-hour buckets.
Test the actual popup summarizer rather than a second implementation of its date
math. Launch it in a Node child process with an explicit timezone so the test does
not inherit the developer's or CI runner's zone:

```js
const result = spawnSync(process.execPath, ['tests/calendar-probe.cjs'], {
  env: { ...process.env, TZ: 'America/New_York' },
  encoding: 'utf8',
});
expect(result.status).toBe(0);
expect(JSON.parse(result.stdout)).toEqual(expectedDailyTotals);
```

Import `spawnSync` from `node:child_process`. The probe loads the production
summarizer and emits its result as JSON; keep assertions in the parent so a probe
failure cannot look like an empty successful summary. Fix the summarizer's notion
of "now" inside that process as well; setting `TZ` does not freeze time.

Use distinct values for records just before midnight, exactly at midnight,
within today, and later than the fixed current instant. Assert the entire daily
result: a matching grand total can hide a record assigned to the wrong day.
Test midnight inclusion and future exclusion separately so an implementation
that drops both cannot pass. Include a spring-forward date such as 2025-03-09
in that zone, whose local day is 23 hours; a UTC-only fixture cannot expose
subtracting a fixed 24 hours to find the previous local midnight.

## Schedule projections need every tick, including the repeated hour

A schedule test that checks only count, first, and last can miss an altered
interior tick. Assert the complete ordered epoch-millisecond array returned by
the production projector, with independently written expected instants. Reuse
the explicit-timezone child-process pattern above and freeze its current time.

For a cadence intended to include both occurrences of the fall-back hour, a
fixture in `America/New_York` can span these instants:

```js
const expectedTicks = [
  '2025-11-02T00:00:00-04:00',
  '2025-11-02T01:00:00-04:00',
  '2025-11-02T01:00:00-05:00', // same wall-clock label, a distinct instant
  '2025-11-02T02:00:00-05:00',
].map((iso) => Date.parse(iso));
expect(actualTicks).toEqual(expectedTicks); // actualTicks comes from production
```

Choose the expected ticks according to the scheduler's intended cadence; this
fixture encodes an elapsed-hour cadence, not a universal rule for wall-clock
recurrences. Comparing formatted `01:00` labels would hide which occurrence was
scheduled. Assert exact local-midnight ownership in daily projections too: a
tick at midnight belongs to the new local day, even when its UTC date differs.
A spring-forward-only fixture does not exercise the repeated-hour case.
