---
name: verifying-ui-with-playwright
description: Use Playwright to reproduce browser bugs, exercise real user flows, inspect responsive layouts, compare screenshots and verify motion or accessibility states. Use for browser evidence and regression tests. Defer design direction to the UI skills and agent-qa recordings to the agent-qa workflow.
---

# Verifying UI with Playwright

Start with a falsifiable claim. “At 390px, an anonymous reader can open the
menu with the keyboard, reach Pricing, and dismiss it with Escape” tells
you which browser state, actions and evidence matter.

## Establish a repeatable target

1. Read the repo's scripts, Playwright configuration and existing fixtures.
   Prefer the installed runner, configured projects and web server. Confirm
   the URL, build revision, account state, data and locale.
2. Use a disposable local account with synthetic data. Isolate browser
   contexts between tests. Never use a personal browser profile. Avoid
   real purchases, messages and destructive writes. Keep cookies, storage
   state, traces and screenshots containing private data out of Git.
3. Reproduce on the original build first. Record the browser, viewport,
   input mode, motion preference and starting URL. Test on the affected
   engine. Chromium at phone width proves a layout condition, not iOS behavior.

## Prove behavior before taking pictures

Use roles, labels or stable test IDs. Wait for the specific UI or network
transition. A loaded page can still show stale data or a skeleton. Avoid
fixed sleeps, broad text matches, forced clicks and network-idle guesses.

```typescript
import { test, expect } from '@playwright/test';

test('cancel returns focus and keeps the original value', async ({ page }) => {
  await page.goto('/settings');
  const edit = page.getByRole('button', { name: 'Edit name' });
  await edit.click();
  const dialog = page.getByRole('dialog', { name: 'Edit name' });
  const field = dialog.getByLabel('Name', { exact: true });
  await expect(field).toHaveValue('Ada');
  await field.fill('Grace');
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(edit).toBeFocused();
  await edit.click();
  await expect(field).toHaveValue('Ada');
});
```

For persistence, reload or use a second isolated client. For a blocked
operation, assert the absence of the write after a positive completion
signal. For regression tests, make the same assertion fail on the broken
build and pass on the fix. Include the nearby healthy path.

## Review the composition

Use the product's actual breakpoints, a short laptop height, and a narrow
phone. Observe overflow, clipped focus rings, image crop, wrapping and
overlay hit targets. Exercise keyboard, pointer and reduced motion.
For visual snapshots keep fonts, browser build, data and pixel ratio
constant. Mask only known nondeterministic details. Review the image diff
before accepting a new baseline. Inspect normal motion separately, because
a screenshot with animations disabled can hide the transition bug.

For a local, unauthenticated page the bundled helper captures two widths
in normal and reduced motion, with optional samples of a finite animation.
Resolve the script relative to this installed skill. Use a fresh output
directory per revision.

```bash
uv run /absolute/path/to/playwright/scripts/frames.py http://127.0.0.1:3000/ \
    --ready '[data-ready="true"]' --out /tmp/my-ui-before
```

It requires a matching Playwright Chromium installation. With the pinned
Python version of Playwright, install the browser if needed using
`uvx --from playwright==1.66.1 playwright install chromium`.
Use trusted local fixtures only. The helper blocks off-origin HTTP
requests so serve fonts and images locally. It uses fresh contexts,
does not click anything, and records the initial viewport. For a scripted
interaction, scroll timeline, canvas, video or an authenticated page, write
a project test that drives the actual state. The optional `--motion`
CSS selector must identify one element with a single finite Web Animation.
Seeking a paused animation for composition review does not test real timing.

## Report the result

Separate action assertions from visual observations. Include the exact
reproduction, evidence paths, expected versus actual results, console
errors and untested combinations. An unavailable browser is a blocked
check. A saved PNG alone proves neither correctness nor visual quality.

References: [locators](https://playwright.dev/docs/locators),
[visual comparisons](https://playwright.dev/docs/test-snapshots),
[Python page API](https://playwright.dev/python/docs/api/class-page).
