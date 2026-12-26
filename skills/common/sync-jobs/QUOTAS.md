# Releasing reservations

## Compensate reserved resources when the work never happens

Jobs that consume quota, credits, or seats reserve *before* doing the work — the
right order, since the alternative is unbounded free work. The reservation itself
should be a single conditional update, which is race-free and needs no lock:

```sql
UPDATE subscriptions SET usage = usage + 1
 WHERE id = :id AND usage < :limit      -- rowcount == 0 → over quota → 429
```

What is usually missing is the compensating path. Every one of these charges the
customer for nothing: the enqueue after the reservation raises; the job
dead-letters after its retries; the job record expires and the worker returns
without even dead-lettering. On a small plan, one blip is a double-digit
percentage of the month.

```sql
UPDATE subscriptions SET usage = usage - 1
 WHERE id = :id AND usage > 0           -- never goes negative
```

Three details that make refunds safe:

- **Record which period you reserved against** and skip the refund if the
  subscription has since rolled over — otherwise a late refund decrements a
  freshly-zeroed counter and grants free work.
- **Take bare identities, not a request-scoped auth object**, so the background
  worker can call the same function the request path does.
- **Refund on every terminal non-completion**, including the paths that look like
  nothing happened: the worker's missing-record branch should dead-letter rather
  than bare-return, so it is a failure you can see and act on.
