# Database migration and rollback

Use this alongside [deployment](DEPLOYMENT.md) for rolling releases. Plan for
old and new application versions, workers and queued tasks sharing a schema.

## Example — replacing a required column

| Phase | Change | Proof before advancing |
|---|---|---|
| Expand | Add the replacement as nullable. Keep the old column. | Old code can still insert and read rows. |
| Transition | Deploy writers that set both values in one transaction. Read the new value with an explicit null fallback. | Old and new readers agree, including empty and zero values. |
| Backfill | After old writers drain, update missing rows in bounded primary-key batches. Guard each update against concurrent changes. | Repeating a batch is safe. Measure missing rows and mismatches separately. |
| Switch | Validate constraints and move readers to the new value. Keep old writes during the rollback window. | Web requests, workers and retries succeed against the migrated schema. |
| Contract | Retire old writes and remove the obsolete column in a later release. | No supported binary or queued job references the old field. A restore has been rehearsed. |

## Rehearse on a disposable database

Use the production database engine and a representative synthetic dataset.
Confirm the target identity before touching it. Record the starting revision,
review the generated SQL for long locks and table rewrites, and measure
timeouts on large tables. Test both a clean install and an upgrade from
the deployed revision.

```bash
uv run alembic current
uv run alembic heads
uv run alembic upgrade head
uv run alembic current
```

Run migrations once per deployment with a dedicated identity. Stop the
rollout on a failed migration or an unexpected revision. Verify schema and
data before resuming a partially completed operation.

## Recovery

Before contract, prefer reverting the application while retaining the additive
schema. Verify the previous binary on the current database before routing
traffic. After a destructive change, a downgrade may recreate a column
without recovering its data. Choose a forward repair or an approved restore
with a reconciliation plan for writes since the restore point. Record the
owner, stop conditions, backup identity and recovery time before deployment.
