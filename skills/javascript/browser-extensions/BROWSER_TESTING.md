# Mocks and installed-browser checks

## Your chrome mock is part of the system under test

A hand-rolled `chrome` mock decides which bugs are reachable. Four failure modes,
all of which produce a green suite over broken code:

**Stubs leak across tests.** `jest.clearAllMocks()` clears recorded calls but
**keeps** implementations, so one test's `sendMessage.mockResolvedValue(...)`
answers for every later test in the file — silently unhooking the real listener.
Have the reset helper reinstall default implementations:

```js
function resetAll() {
  jest.clearAllMocks();
  installDefaultImplementations(chrome);   // not just clearAllMocks()
}
```

**A mock that drops async responses.** If the fake `sendMessage` invokes
listeners in a `forEach` and resolves `responses[0]`, then any listener that
returns `true` and responds later resolves to `undefined` — so every handler
using the async pattern above appears to fail. Honor `return true` by resolving
the promise the listener eventually fulfills. Until it does, a test needing a
real round trip must invoke the listener directly
(`chrome.runtime.onMessage.addListener.mock.calls[0][0]`).

**Synchronous mock storage cannot detect a missing `await`.** If the fake `set`
mutates its backing object and returns an already-resolved promise, the write
wins the microtask race whether or not the handler awaited it. To test *ordering*
you must gate the write, then prove the handler is still pending:

```js
let release;
const gate = new Promise((r) => { release = r; });
const realSet = chrome.storage.local.set.getMockImplementation();
chrome.storage.local.set.mockImplementation((items) =>
  items.settings ? gate.then(() => realSet(items)) : realSet(items));

const pending = handler({ action: 'save' }, {}, sendResponse);
for (let i = 0; i < 50; i++) await Promise.resolve();   // drain microtasks
expect(sendResponse).not.toHaveBeenCalled();            // fails if the await is missing
release();
await pending;
expect(sendResponse).toHaveBeenCalledWith({ success: true });
```

`getMockImplementation()` returns the default the reset helper installed, so this
*composes* with the mock instead of replacing storage behavior.

For a multi-step side effect, gate the **last promise the acknowledgement claims
is complete**, not merely an earlier step. Gating `alarms.clear` does not prove
that `alarms.create` is awaited: this broken implementation still passes a
clear-gated test while replying before the new alarm exists.

```js
async function setupAlarm() {
  await chrome.alarms.clear('reminder');
  chrome.alarms.create('reminder', schedule); // BUG — floating promise
}
```

Gate `create` itself and assert both the response and the externally visible
effect remain pending until release:

```js
let releaseCreate;
const createGate = new Promise((r) => { releaseCreate = r; });
chrome.alarms.create.mockImplementation(() => createGate);

listener({ action: 'updateSettings' }, {}, sendResponse);
for (let i = 0; i < 50; i++) await Promise.resolve();
expect(sendResponse).not.toHaveBeenCalled();

releaseCreate();
for (let i = 0; i < 50; i++) await Promise.resolve();
expect(sendResponse).toHaveBeenCalledWith({ success: true });
```

Apply the same rule to notification creation, storage writes, and any helper
whose name implies that a sequence has finished: the helper must await every
nested promise before its caller can truthfully acknowledge success.

**Fake timers are dropped the moment you go real.** `jest.useRealTimers()`
mid-test discards `setSystemTime`, so any `new Date()` afterward sees wall-clock
time and a time-of-day branch follows whatever hour CI runs at — green by day,
red at night. Stay on fake timers and drain microtasks in a loop instead of
awaiting a real `setTimeout`.

**Event helpers fire and forget.** A mock's `onAlarm._trigger(name)` (or any
`onX._trigger`) calls listeners synchronously and discards the promises they
return, so an assertion on the line after it races the handler's async work. For
deterministic async assertions, take the registered listener and await it
directly:

```js
const listener = chrome.alarms.onAlarm.addListener.mock.calls[0][0];
await listener({ name: 'reminder' });      // resolves only when the handler does
expect(chrome.notifications.create).toHaveBeenCalledTimes(1);
```

Under `jest.useFakeTimers()` `setImmediate` is faked too, so
`await new Promise(setImmediate)` hangs; use the microtask-drain loop above.

Two smaller traps: throwing from `chrome.notifications.create` is the cheapest way
to drive a handler's rejection path, but if the handler ever stops awaiting or
catching it, Jest dies with an unhandled rejection and worker crashes rather than
a named assertion failure — still red, just unreadable. And a `tests/setup.js`
that replaces `global.console` swallows probe output even under `--verbose`; write
to a temp file when you need to see inside a run.

## Smoke-testing the unpacked popup in a real browser

Jest proves logic; a browser pass proves the popup renders and binds. Load the
unpacked extension in a persistent-context browser driver and open
`chrome-extension://<id>/popup.html`. Three traps:

- **Do not use string predicates** such as `page.wait_for_function("...")`: they
  are evaluated with `eval` and violate the extension's CSP. Use locator
  assertions, or poll `locator.inner_text()` from the host script. Never relax
  the extension CSP to make verification pass.
- **Entrance animations wash out screenshots.** A tab switch re-triggers a
  fade-in; wait for it to finish (or disable animations) before a full-page
  capture, and never pixel-diff regions that show a live clock or countdown.
- **Wait on the observable, not on a storage value that may not change.** With
  one eligible item, a "pick another" action writes the same value back, so wait
  for the button label to return to idle instead.
- **A step that only records is not a guard.** A smoke step that logs "what
  happened" (a reminder replaced the running exercise, the open popup still shows
  the old count) and then prints PASS keeps passing after the bug is fixed *and*
  after it regresses. Every PASS label must come from an assertion on the fixed
  behavior; keep genuinely exploratory observations under a different label that
  cannot turn the run green. Also keep asserted message text in one place shared
  with the UI: when validation copy changes (e.g. "hour" becomes "time"), a
  harness holding a literal copy fails with the old string and gets dismissed as
  noise. Never read a harness exit status as release sign-off until each step's
  assertion is known to fail when its fix is reverted.

## Shortcut dispatch is not installed key-binding verification

Calling a registered command listener proves dispatch and worker behavior, not
that Chrome delivers the advertised key combination. Keep that integration test:

```js
const onCommand = chrome.commands.onCommand.addListener.mock.calls[0][0];
await onCommand('pause-reminders');
expect((await chrome.storage.local.get('paused')).paused).toBe(true);
```

This checks the illustrative command's state change without relying on a physical
keystroke. It cannot establish the installed shortcut. For that, load the extension
in Chrome, inspect its assigned binding at `chrome://extensions/shortcuts`, remap
it there if needed, and press the assigned combination to verify the user-visible
effect. Record the tested binding and environment with the result; do not infer
an installed binding from the manifest's suggested key alone.

Report the two results separately: "command dispatch and state verified" versus
"installed shortcut verified in Chrome". If a browser check was unavailable,
say that the installed binding remains unverified. A green dispatch test must not
be cited as end-to-end keyboard coverage.
