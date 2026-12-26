---
name: building-browser-extensions
description: Builds and tests Manifest V3 browser extensions — service-worker message channels that survive teardown, chrome.storage read-modify-write safety, settings validation in the popup, and a Jest chrome mock that can actually fail. Use when writing or reviewing a background service worker, a popup that reads/writes chrome.storage, an extension's Jest suite, or debugging an extension whose UI silently stops responding.
---

# Manifest V3 Extensions

An MV3 background script is not a long-lived page — it is a service worker the
browser tears down whenever it looks idle. Almost every bug below is the same
bug in different clothes: **work that was started but never awaited, or state
that was written from a stale snapshot.** Both fail silently. There is no crash,
no console error in front of the user — just a setting that reverts, a button
that does nothing, or a suite that stays green over a broken handler.

## Await every side effect before the handler resolves

A fire-and-forget `chrome.storage.local.set` can be killed with the worker. If a
message handler's caller depends on that write, the write must complete *before*
the response is sent.

MV3's `onMessage` closes the reply channel as soon as the listener returns unless
it returns literal `true`:

```js
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.action === 'triggerAction') {
    doWork()                                  // resolves only after its writes land
      .then(() => sendResponse({ success: true }))
      .catch((error) => sendResponse({ success: false, error: String(error) }));
    return true;                              // REQUIRED: keeps the channel open
  }
});
```

Then let the caller **await the response** instead of guessing at a delay:

```js
// BAD — a race dressed up as a fix. Slow worker: stale read. Fast worker: wasted 500ms.
chrome.runtime.sendMessage({ action: 'triggerAction' });
setTimeout(loadFromStorage, 500);

// GOOD — the response is the signal that the write is durable.
const res = await chrome.runtime.sendMessage({ action: 'triggerAction' });
if (!res?.success) return showRetryState(res?.error);
await loadFromStorage();
```

Treat a missing or falsy response as failure, not success — a torn-down worker
resolves `sendMessage` with `undefined`. The same rule covers any awaited
teardown work behind an acknowledgement: if the handler reschedules an alarm,
`await` the `clear`/`create` pair before responding, or the caller refreshes its
UI from state that has not been rebuilt yet.

## `??`, never `||`, for numeric settings

`0` is a legitimate value for an hour, a count, or an offset, and `||` throws it
away. A user who sets a start hour of midnight gets the default instead.

```js
const startHour = stored.startHour ?? DEFAULTS.startHour;   // 0 survives
```

## chrome.storage read-modify-write is a lost update

`get` → mutate → `set` on the whole settings object races every other context
(popup, worker, options page) writing the same key. Worse, if the object is
absent from storage, code that spreads a local variable persists a **partial**
settings record — and the next reader's `stored || DEFAULTS` keeps the truthy
partial, so a missing nested key throws.

Re-read inside the write path to avoid carrying an old selection-time snapshot,
and rebuild over the defaults rather than over whatever snapshot you happen to
be holding. This narrows the stale-read window; it does **not** make the update
atomic:

```js
async function persistLastIndex(category, index) {
  const { settings } = await chrome.storage.local.get('settings');   // fresh read
  await chrome.storage.local.set({
    settings: {
      ...DEFAULTS,
      ...settings,
      enabledCategories: { ...DEFAULTS.enabledCategories, ...settings?.enabledCategories },
      lastIndices: { ...DEFAULTS.lastIndices, ...settings?.lastIndices, [category]: index },
    },
  });
}
```

Two things that snippet is doing deliberately:

- **Defaults-based, never partial.** Every key a consumer indexes into exists,
  even on a first write after storage was cleared.
- **Nested objects merged explicitly.** A shallow `{...DEFAULTS}` *aliases*
  `DEFAULTS.enabledCategories` — it is the same object, typically a module
  global shared by worker and popup. Mutating the stored copy later reaches back
  and rewrites your defaults for the rest of the process.

A fresh read still races: worker A reads, popup B saves, then A writes its
whole object and overwrites B's change. Awaiting A's `set` proves completion,
not isolation. If both contexts can update the same key, route their writes
through one owner and serialize the **whole read–merge–write sequence** there;
serializing only `set` leaves both callers free to read the same old value.
Every writer must use that route, including the popup's save handler.

Test this with a controlled interleaving: hold A after its read, request B's
save, then release A and await both acknowledgements. Assert the final settings
contain both independent changes. A synchronous storage mock or a test that
places B's save only *before* A's fresh read cannot expose the remaining race.

The cleanest version of this rule: **make selection pure and persistence
explicit.** A function that picks a random item should return
`{ item, category, index }` and write nothing; the caller awaits the persist.
Pure selection is trivially testable, and the write can no longer be silently
skipped.

## Share reminder delivery only when the side effects match

A "show something now" routine usually serves both a scheduled alarm (which must
respect quiet hours / weekends) and a manual button (which must not). Do not fork
into a second near-copy; take an explicit opt-out and default it to the safe
value:

```js
async function showReminder(skipTimeCheck = false) {
  if (!skipTimeCheck && !isWithinActiveHours(settings)) return;
  // ...
}

// alarm handler: showReminder();        → gated
// manual reminder: showReminder(true);  → schedule bypassed
```

Use the bypass only for a manual action that explicitly requests the same
reminder delivery. It bypasses the schedule, not every policy: pause and active
session checks need their own deliberate handling.

A catalog's "select this item" action has different side effects. Reusing
`showReminder(true)` would send an unwanted notification and update random
repeat-avoidance history. Give selection its own handler: validate integer
category/item indices and bounds before reading session state, reject a valid
future session deadline, then await only the selected-item write. Exact session
expiry permits selection; use the deadline validation below.

Test the distinction at the handler boundary: a manual reminder works off-hours;
a catalog selection writes the chosen item without notifying or changing
repeat-avoidance history; invalid indices and an active session leave storage
untouched. Sharing a pure lookup helper is useful; sharing an effectful pipeline
is correct only when the requested effects match.

## HTML input constraints are inert; validate in JS

`min="0" max="23"` on a number input is enforced only by form submission or an
explicit `checkValidity()`. A popup that reads `.value` on a click handler gets
none of it, and `parseInt('')` is `NaN`:

```js
// BAD — NaN >= NaN is false, so this "range check" passes for a blank field.
const start = parseInt(startInput.value);
if (start >= end) return showError();
```

`NaN` then serializes through `chrome.storage` to `null`, gets replaced by the
default on read (so the app looks fine), and renders as an **empty field** next
time the popup opens — sticky corruption behind a "Settings saved ✓" toast.
Out-of-range values are stored verbatim and can make an active-hours predicate
true for every hour of the day.

```js
function readHour(input, name) {
  const raw = input.value.trim();
  if (!/^\d+$/.test(raw)) throw new ValidationError(name);
  const n = Number(raw);
  if (!Number.isInteger(n) || n < 0 || n > 23) throw new ValidationError(name);
  return n;
}
```

Validate the whole string before conversion: `parseInt('9.5', 10)` and
`parseInt('9hours', 10)` both return `9`, which passes integer and range checks.
`Number('')` returns `0`, so conversion alone also accepts a blank as midnight.
The digit check rejects those inputs while preserving a legitimate `0`.

Validate in the shared save path, not per-field in the markup — and report the
failure instead of showing success. Test valid boundaries `0` and `23`, and
reject blank, fractional, trailing-text, negative, and `24` inputs; every rejected
save must leave storage untouched and show an error.

## Export only preferences, and download the reviewed snapshot

A preferences export is a separate data contract from `chrome.storage`. Build it
with a pure allowlist serializer; do not dump storage or spread the stored object
and delete today's known runtime keys. New session/history fields must stay out
of the export without requiring another exclusion.

```js
function buildPreferencesExport(settings) {
  return { workStartHour: settings.workStartHour,
           workEndHour: settings.workEndHour };
}

// Prepare the review, then retain the exact serialized payload.
const reviewedJson = JSON.stringify(buildPreferencesExport(settings), null, 2);
preview.textContent = reviewedJson;
// The Download handler creates its Blob from reviewedJson, not a fresh read.
```

If storage changes while the review is open, re-reading it on Download silently
exports something the user never reviewed. Keep the reviewed string until the
review is dismissed or explicitly regenerated.

Test the serializer with extra runtime/history fields and assert the whole
exported object, not just that preference keys are present. Change storage after
preparing the preview and assert the downloaded Blob's text equals the reviewed
string. In jsdom, provide `URL.createObjectURL` and spy on
`HTMLAnchorElement.prototype.click` to inspect the payload without relying on
unsupported navigation.

**Omission is not reset.** If the serializer leaves out inactive optional fields
(say a quiet-period pair that is unset) and the import/restore writer merges the
payload over existing settings, then "restore defaults" built as
`write(buildPreferencesExport(DEFAULTS))` silently keeps whatever optional value
the user had — the omitted keys are never overwritten. A recovery path must write
those fields explicitly (`quietStart: null, quietEnd: null`), not rely on the
serializer's shape. Test it from a state where the optional pair is *active*, and
assert it is cleared. Likewise, a "clear corrupt saved list" action fixes only that
list; it does not restore preferences, so don't label or test it as a full reset.

## Deadlines and local calendar boundaries

Validate persisted timestamps against the Date range. Exercise midnight,
month boundaries and both daylight saving transitions. Decide explicitly
whether a repeated wall-clock time means one delivery or two.

See [Deadlines and local calendar boundaries](SCHEDULING.md) for examples and failure cases.

## A throw during `DOMContentLoaded` kills the whole popup

Popup init typically loads state *and* binds listeners in one handler. If the
state load throws — say a partial settings object missing a nested key — the
handler unwinds before `addEventListener` runs, and every button in the popup is
dead with no visible error. Bind listeners first, then load state inside
`try/catch` and degrade to defaults.

## Notifications: stable ids replace, and `openPopup` can reject

Reusing one notification id means a new notification replaces the pending one —
usually what you want, so state it deliberately rather than discovering it. In a
click handler, clear the clicked id *before* awaiting `chrome.action.openPopup()`,
and catch that call: it rejects when there is no active window to attach to.

Action buttons (`buttons` on a `basic` notification) are not rendered on every
OS/Chrome combination. Treat them as a shortcut, never the only route: the body
click must still reach every action, and a button handler such as snooze must
re-check pause/session state itself when it reuses a code path that skips it.

## Mocks and installed-browser checks

Make mocks preserve asynchronous message lifetimes, reset default behavior
between tests, and exercise rejected writes. Gate the last awaited operation.
Smoke-test a loaded extension and check real shortcut bindings separately
from synthetic dispatch.

See [Mocks and installed-browser checks](BROWSER_TESTING.md) for examples and failure cases.

## PR-comment CI steps need two permissions

A workflow step that comments on a pull request via the issues API needs **both**
`issues: write` and `pull-requests: write`, and such a step is usually gated
`if: github.event.action == 'opened'` — so pushing another commit re-runs the
workflow as `synchronize`, skips the step, and turns the job green without
fixing anything. See
**[permissioning-ci-workflows](https://github.com/wdm0006/python-skills/blob/main/skills/common/ci-permissions/SKILL.md)** for the
scope rules and how to re-verify an event-conditioned step.

## Checklist

```
MV3 extension health:
- [ ] every onMessage handler that responds asynchronously returns true and replies on both paths
- [ ] callers await the response; no setTimeout used to "wait for" a write
- [ ] a missing/falsy sendMessage response is treated as failure
- [ ] numeric settings read with ?? (0 is valid), never ||
- [ ] storage writes re-read first and rebuild over DEFAULTS; nested objects merged explicitly
- [ ] selection/computation is pure; persistence is a separate awaited call
- [ ] manual reminder delivery bypasses only the intended schedule gate; alarms keep the default
- [ ] catalog selection validates indices and session state, without notification or repeat-history effects
- [ ] settings validated in JS (Number.isInteger + range), not by inert HTML min/max
- [ ] "restore defaults" explicitly clears optional fields the export serializer omits
- [ ] stored deadlines validated as safe integers within Date range; expiry uses strict `>`
- [ ] popup binds listeners before loading state; state load degrades to defaults
- [ ] chrome mock: reset reinstalls default implementations; async responses honored
- [ ] at least one test gates a write to prove the handler awaits it
- [ ] multi-step effects are tested by gating the terminal promise, not only an earlier step
- [ ] fake timers never swapped for real timers mid-test
- [ ] notification buttons are optional shortcuts; the body click reaches every action
- [ ] popup smoke test uses locator waits (no string predicates) and settled animations
- [ ] command dispatch tests distinguished from installed bindings checked at chrome://extensions/shortcuts
- [ ] PR-comment workflow step has issues: write AND pull-requests: write
```
