# Checkpoint validation and persistence

## Decoding persisted data is not validation

A file can be valid JSON and still poison a resumed run or a status report.
Treat saved source data as an input boundary, even when the job originally
wrote it: files can be edited, imported, or left behind by older versions.
Before calculating totals or pending work, validate the record's meaning:

- **Identity matches the requested source.** A file selected by one account's
  name must not silently accept a different embedded account identity. Pass the
  expected identity into the loader and compare using the service's identity
  rules.
- **Dates and counts are valid.** Parse real calendar dates, not just a
  `YYYY-MM-DD` shape, and require non-negative integer counts. Reject booleans
  where the language treats them as integers.
- **Record keys are unique.** Two rows for the same source/day can inflate totals
  or make pending-work arithmetic disagree with a later map-based merge. Reject
  duplicates unless the format explicitly defines how they combine; do not let
  each reader invent its own sum-or-last-write policy.

Put these checks in one shared loader/validator used by sync, import, and status
(including machine-readable status). A status command that independently decodes
JSON bypasses the guard and can confidently report a corrupted total even when
sync correctly refuses the same file. Atomic writes prevent torn files; they do
not establish these semantic invariants.

Test through the real command boundary with an offline remote stub: seed a file
with a mismatched identity, an impossible date, a negative count, and duplicate
dates **in separate cases**. Assert non-zero exit, a diagnostic identifying the
file and invalid field/key, no normal success total, and no state mutation. Keep
a valid zero-count record as a control. A single file containing every defect
only proves that the first validation check ran.

## Write the checkpoint file atomically, and pin its mode

A checkpoint that is written in place (`os.WriteFile`, `open(path, "w")`) is
truncated before it is rewritten. A crash, a kill, or a full disk in that window
leaves an empty or half-written file, and the next run either fails to parse it or
— worse — treats it as "no state" and redoes (or re-posts) everything.

Write a sibling temp file in the **same directory**, flush it to disk, then rename
over the destination. Rename within one filesystem is atomic; across filesystems it
is a copy, so never put the temp file in `/tmp`.

```go
func saveAtomic(path string, data []byte) error {
    tmp, err := os.CreateTemp(filepath.Dir(path), filepath.Base(path)+".*.tmp")
    if err != nil {
        return err
    }
    defer os.Remove(tmp.Name())               // no-op after a successful rename
    if _, err := tmp.Write(data); err != nil {
        tmp.Close()
        return err
    }
    if err := tmp.Sync(); err != nil {        // data on disk before the rename
        tmp.Close()
        return err
    }
    if err := tmp.Close(); err != nil {
        return err
    }
    if err := os.Chmod(tmp.Name(), 0o644); err != nil { // see below
        return err
    }
    return os.Rename(tmp.Name(), path)
}
```

```python
def save_atomic(path: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)                 # atomic, overwrites on all platforms
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
```

Things this changes that are easy to miss:

- **The file mode changes.** Temp-file helpers create `0600`; an in-place write
  preserves an existing file's mode and otherwise applies the umask. Decide the mode
  deliberately and `chmod` explicitly, or the first atomic save quietly makes a
  shared state file unreadable to the other user or container that reads it. A test
  that seeds a `0600` file and checks the mode after saving exposes the difference.
- **Name temp files so directory scans ignore them.** Code that lists state files by
  suffix (`*.json`) must not pick up an abandoned temp from a crashed run. End temps
  in `.tmp` and keep the suffix check exact.
- **Failure must clean up.** Remove the temp on every error path, and test that a
  failed write leaves the previous file intact and no stray temp behind.
- **Write the whole file or none of it.** Atomic replace protects against torn
  writes, not against two concurrent writers; those still need a lock or a single
  writer.
