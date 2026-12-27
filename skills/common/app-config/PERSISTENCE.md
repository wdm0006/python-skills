# Persisting settings

## Never persist a partial settings object

Writing back a spread of whatever you just read is fine until the read returns
nothing:

```javascript
// Bad — if `settings` was absent, this persists an object missing every other key
await storage.set({ settings: { ...settings, lastIndex: i } });
```

A *missing* config self-heals: `settings ?? DEFAULTS` catches it. A *partial*
one does not — it is truthy, so the reader keeps it and throws on the first
nested key, and the corruption is sticky across restarts. Read-modify-write
rules:

1. **Re-read** immediately before writing to avoid persisting an old snapshot.
   This narrows the stale-read window; it does not prevent concurrent lost updates.
2. **Merge over the full defaults**, spelling out nested keys, so the persisted
   object is always complete.
3. **Await the write** — a worker or page that is torn down mid-write loses it.

If multiple callers update the same stored object, a fresh read still permits
A-read → B-write → A-write: A overwrites B's change. Awaiting the write proves
completion, not isolation. Use a transaction or serialize the whole
read–merge–write operation through one owner that every writer uses; a lock
around only the final write is too late.

Test with a controlled interleaving: hold A after its read, request B's update,
then release A and await both operations. Assert that both independent changes
survive in the final object. A test that places B's update only before A's fresh
read proves snapshot freshness, not protection against concurrent writes.

Validate user-entered values before they reach storage, too. A field parsed with
a bare `int()`/`parseInt()` yields `None`/`NaN`, serializes to `null`, and is
silently replaced by the default on the next read — while the UI says "saved".
Declarative constraints that nothing evaluates (an HTML `min`/`max` on a form
that is never submitted) are inert; enforce the range in code.

## A compact export is not a reset payload

An allowlist serializer may omit inactive optional settings. That is useful for
portable exports, but unsafe for a reset passed through a merge-based writer:
**omitted means preserve the stored value, not restore the default.** Resetting
with an export of the defaults can therefore leave an optional feature enabled
while the UI reports success.

Keep patch, replacement, and reset semantics explicit. If the writer preserves
omitted keys, send the schema's explicit clearing value for every setting the
reset promises to clear. `null` is suitable only when the schema accepts it as
disabled; otherwise use the declared default or the writer's deletion operation.
For example, a nullable pair of schedule boundaries must both be cleared:

```python
stored = {"theme": "dark", "quiet_start": "22:00", "quiet_end": "07:00"}
compact_defaults = {"theme": "system"}  # serializer omits inactive boundaries

assert {**stored, **compact_defaults}["quiet_start"] == "22:00"  # still active
reset_payload = {**compact_defaults, "quiet_start": None, "quiet_end": None}
assert {**stored, **reset_payload} == {
    "theme": "system", "quiet_start": None, "quiet_end": None,
}
```

Test the real reset entry point with non-default state already stored, then
reload through the normal reader and assert the feature is disabled. An empty
store cannot expose this bug. Separately confirm that an ordinary partial
update still preserves omitted settings; making every omission clear a key
would fix reset by breaking patch semantics.

## Bootstrap ordering: don't swallow the loader's own warnings

When config configures logging, the order is fixed:

1. `basicConfig` with hardcoded defaults, **before** `load_config()` — the
   loader emits the "unknown key / wrong type" warnings, and they must land
   somewhere.
2. Re-apply level and format from the loaded config afterwards.

Two details that bite:

- **Keep the output stream pinned in both calls.** A process that speaks a
  protocol over stdout (stdio JSON-RPC, a CLI whose stdout is piped into another
  tool) corrupts that stream the moment a log record goes to it. Log to stderr,
  explicitly, in the bootstrap call and the reconfigure call.
- **Resolve the level before applying it.** `basicConfig(level="LOUD",
  force=True)` removes the existing handlers *before* raising on the bad level,
  so an invalid value can leave the process with no logging at all. Look the
  level up first, fall back to the default with a warning, and never let a bad
  config value raise out of the logging setup.
