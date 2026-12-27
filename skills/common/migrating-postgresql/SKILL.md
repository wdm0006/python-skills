---
name: migrating-postgresql
description: Plan PostgreSQL schema migrations, safe backfills and query or index improvements. Use for locks, slow queries, concurrent writes and mixed application versions. For cloud resource replacement review the Terraform deployment guide.
---

# Change PostgreSQL without losing concurrent writes

Separate query tuning from a schema rollout. Establish the server version,
target database and schema, write rate, table size, existing constraints,
replicas, application deployment order and migration runner behavior.
For a review, leave the target untouched. Run examples in a disposable
database with representative synthetic rows. Even DDL that scans no rows
can queue behind a long transaction and block later requests.

## Diagnose the slow query

Capture a representative statement with parameter types, common and rare
values, ordering and limit. Redact data from plans. Inspect plain EXPLAIN
first. EXPLAIN ANALYZE executes the statement, including side effects. Use
it only on approved workloads with a time bound. A rollback cannot undo
external calls or sequence advances.

```sql
EXPLAIN (COSTS, VERBOSE)
SELECT id, created_at
FROM orders
WHERE account_id = 42 AND state = 'open'
ORDER BY created_at DESC, id DESC
LIMIT 25;
```

For frequent queries of this shape, compare a partial index on
`(account_id, created_at DESC, id DESC) WHERE state = 'open'` with existing
indexes. A generic plan with a parameterized state may not prove the
predicate. Inspect actual versus estimated rows, loops, buffer reads,
sort spills and latency across the same workload. A sequential scan may
win on a small table. Include storage, write overhead and replica impact.

For a concurrent index build, check that the runner can run the step
outside a transaction block. Inspect `pg_index.indisvalid` and the exact
index definition after interruption. A same-name object can be invalid.
Do not retry with IF NOT EXISTS and infer success from a zero exit code.

## Expand, populate and cut over

Example contract: rename a non-null `total_cents` to `amount_cents`.
Both columns are bigint, `id` is the primary key, and NULL means unfilled
only in the new column.

1. Add a nullable column with a bounded lock wait. Keep reads on the old
   column. Deploy transactional dual writes for inserts **and updates**.
   Inventory workers, bulk loads and rollback versions. Disable or upgrade
   future scheduled jobs and retries, then drain old writers. Otherwise
   maintain a reviewed database synchronization mechanism. Verify the
   next scheduled run before switching reads.
2. Once every writer keeps the columns equal, run one batch per short
   transaction. Use an indexed access path and check its plan late in the
   backfill too. For large tables use bounded ID ranges or an appropriate
   temporary partial index. Avoid unbounded retries.
3. Compare counts, nulls and values while writes continue. Set pause limits
   for lock waits, application latency, WAL volume and replica lag before
   starting. Record the last committed batch and any skipped work.

```sql
BEGIN;
SET LOCAL lock_timeout = '1s';
SET LOCAL statement_timeout = '5s';
WITH batch AS (
    SELECT id FROM orders
    WHERE amount_cents IS NULL
    ORDER BY id LIMIT 500
    FOR UPDATE SKIP LOCKED
)
UPDATE orders AS o SET amount_cents = o.total_cents
FROM batch WHERE o.id = batch.id AND o.amount_cents IS NULL;
COMMIT;
```

These are example timeouts. If a statement fails, roll back the transaction
and investigate before resuming. A zero-row batch can mean every remaining
row is locked. Revisit skipped ranges. A crash after commit can safely
repeat the predicate. This predicate alone cannot fix stale non-null values
left by an old writer.

```sql
SELECT count(*) FILTER (WHERE amount_cents IS NULL) AS missing,
       count(*) FILTER (WHERE amount_cents IS DISTINCT FROM total_cents) AS different
FROM orders;
```

Budget for the scan. A mismatch blocks cutover. Identify the authoritative
column and fix the writer before reconciling. For example, if an old worker
updates 500 to 600 after a row was copied, zero missing values can coexist
with a 100-cent error.

## Enforce and recover

For PostgreSQL versions supporting this path, stage a CHECK constraint for
non-null values with NOT VALID. It still applies to subsequent writes.
Validate in a separate transaction and confirm validation before considering
SET NOT NULL. Verify the locks and scan behavior for the deployed version.

Switch reads gradually. Compare results across old and new readers and
monitor errors. Keep both writes through the rollback window. Revert reads
first if the new path fails. Retire the old field only in a separately
authorized change after all dependents and rollback builds have migrated.
Record how to restore later writes before dropping any data.

[ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html) ·
[CREATE INDEX](https://www.postgresql.org/docs/current/sql-createindex.html) ·
[EXPLAIN](https://www.postgresql.org/docs/current/sql-explain.html)
