# Reminders and preference exports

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
