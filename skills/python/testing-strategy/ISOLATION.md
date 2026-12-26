# Isolating state and async work

## Asserting on Where Output Goes: Redirect in the Test Body

A test that checks logging or CLI output went to stderr (not stdout) often builds
a `StringIO`, patches `sys.stderr` in a **fixture**, then constructs a handler in
the test. That fails confusingly: pytest's capture manager reinstates its own
capture objects between the setup and call phases, so a handler built during the
test binds pytest's stream, the `StringIO` stays empty, and the "Captured stderr
call" section shows the record you were looking for. The same test passes under
`-s`, which makes it look flaky.

```python
import contextlib, io, logging

def test_records_go_to_stderr_not_stdout():
    err, out = io.StringIO(), io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
        configure_logging({"level": "INFO"})     # builds the handler *inside*
        logging.getLogger("app").info("hello")
    assert "hello" in err.getvalue()
    assert out.getvalue() == ""                  # protocol stream stays clean
```

- Redirect **inside the test body**, and build the handler there too; it behaves
  the same with and without `-s`.
- To assert on *what* was logged (not where), use `caplog` and the logger name.
- If the code under test calls `logging.basicConfig(force=True)`, restore the root
  logger's handlers and level in a fixture teardown or every later test inherits them.

## Ambient State: Tests That Only Pass on Your Machine

A test that reads state it never set — environment variables, a module-level
cache, the working directory, the clock — is testing the machine as much as the
code. These are the tests that pass locally and fail in CI, or pass or fail
depending on which test ran first. Pin every input the code reads.

**Pin every variable that feeds a lookup, not just the one you know about.**
Config-directory resolution is the classic trap: setting `HOME` looks sufficient,
but on Linux the XDG variables are set independently of `HOME`, so the lookup
ignores your temp dir and every test shares one real config directory. One test's
corrupt fixture then leaks into the next, and run order decides who fails.

```python
# BAD — HOME alone. macOS ignores XDG entirely, so this passes locally forever
# and only ever fails on Linux CI.
monkeypatch.setenv("HOME", str(tmp_path))

# GOOD — pin every input to the resolution.
monkeypatch.setenv("HOME", str(tmp_path))
monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
```

When a platform difference decides whether a variable is read, the incomplete
version of the test is not "mostly right" — it is untested on exactly the
platform that runs CI.

**Import-time configuration breaks collection, not tests.** A settings object
built at module scope (`settings = Settings()`) is evaluated on import, so a
missing variable fails *collection* — before any fixture runs, so no fixture can
fix it. Declare the variables where collection can see them (pytest config, or a
root `conftest.py`), mirroring the `env:` block CI uses. Better: build config in a
factory the test can call with overrides, so importing the module is inert.

**Module-level globals outlive the test that populated them.** A cache like
`_analyzers = None` keeps one test's mocks alive for every later test. Reset it
*before and after* — the trailing reset is what stops the last test in a file from
leaking into the next file.

```python
@pytest.fixture(autouse=True)
def reset_analyzer_cache():
    app._analyzers = None
    yield
    app._analyzers = None
```

Resetting a mock has the same trap: `reset_mock()` clears recorded calls but
**keeps** `return_value` and `side_effect`, so a stub set in one test still
answers in the next.

```python
m.reset_mock()                                       # calls cleared; stub still returns 42
m.reset_mock(return_value=True, side_effect=True)    # actually resets the stub
```

**The working directory is an input.** Code that shells out inherits the process
CWD. A test asserting "runs against the path I passed" is vacuous when the test's
own CWD is already a valid project — it passes whether or not the path is
threaded through at all. Move away first, so the fallback would actually fail.

```python
def test_runs_against_given_path(tmp_path, monkeypatch, project):
    monkeypatch.chdir(tmp_path)          # empty: a CWD fallback errors here
    assert not run_tool(project_path=str(project)).startswith("Error")
```

**Freeze the clock and keep it frozen.** Restoring the real clock mid-test — to
wait on something — silently hands wall-clock time back to any date logic that
runs afterward. A business-hours branch then follows whatever the runner's local
time happens to be, so the suite is green during the day and red at night. Drive
the pending work deterministically instead of sleeping inside a frozen-clock test.

**Pin the timezone, and test the days that are not 24 hours long.** Code that
groups by local calendar day, computes "midnight today", or adds `24 * 3600`
seconds is correct on most days and wrong on a DST transition (a 23- or 25-hour
day). A frozen clock does not help: the same instant lands on a different local
day depending on the runner's zone, so the test passes on a UTC CI box and on a
developer laptop for different reasons. Choose a zone with DST, a date on a
transition, and assert exact per-day values.

The process zone is read once at startup in many runtimes (Node, C-library
`localtime`), so changing the environment variable inside the test is too late.
Run the code under test in a child process with the zone set:

```python
def test_daily_totals_on_spring_forward_day():
    env = {**os.environ, "TZ": "America/New_York"}   # 2025-03-09 has 23 hours
    out = subprocess.run(
        ["node", "summarize.js", "fixtures/dst_week.json"],
        env=env, capture_output=True, text=True, check=True,
    ).stdout
    assert json.loads(out)["2025-03-09"] == 7        # exact, not "> 0"
```

In pure Python, prefer passing an explicit `ZoneInfo` into the function; where the
code uses the ambient zone, set `TZ` and call `time.tzset()` (POSIX only) in a
fixture and restore it afterward. Also write the midnight case: an event at
exactly 00:00 local belongs to the new day, and a future event must not leak into
today's total.

## Prove Async Completion Ordering

An immediately resolved mock can hide a missing `await`: the side effect finishes
before the test checks the response anyway. Call counts prove an operation was
started, not that it completed. Hold the operation pending, assert that success
is still pending, then release it and check the result.

Gate the **last operation that success promises**. If rescheduling clears an old
schedule and then creates a new one, gating only `clear` proves nothing about
whether `create` is awaited. Likewise, a completed storage write does not prove
that a subsequent notification was delivered.

```python
# Illustrative contract: handle_save() awaits publish() before returning success.
def test_success_waits_for_publish(monkeypatch):
    import asyncio
    from my_library import service

    async def scenario():
        entered = asyncio.Event()
        release = asyncio.Event()

        async def gated_publish(*args, **kwargs):
            entered.set()
            await release.wait()

        monkeypatch.setattr(service, "publish", gated_publish)
        task = asyncio.create_task(service.handle_save())
        try:
            # Bound the wait so a missing call fails instead of hanging.
            await asyncio.wait_for(entered.wait(), timeout=1)
            await asyncio.sleep(0)  # yield to runnable tasks; no wall-clock delay
            assert not task.done(), "success returned before publish completed"
            release.set()
            assert await asyncio.wait_for(task, timeout=1) == {"success": True}
        finally:
            release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    asyncio.run(scenario())
```

Keep the handler real and replace only its external boundary. If completion
means persisted state, let the gated fake apply the write **after** release,
rather than changing its in-memory store before waiting. Add a rejection case
at the same boundary: failed completion must not produce success, and the
exception must be handled according to the public error contract. Verify the
ordering test turns red when the final operation is scheduled without awaiting
it; reverting an await on an earlier operation tests a different claim.
