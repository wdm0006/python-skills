---
name: running-github-actions-efficiently
description: Reduce GitHub Actions runtime or spending by examining triggers, runner choice, concurrency, caching and schedules. Preserve required checks. For failed authorization use permissioning-ci-workflows.
---

# Running GitHub Actions Efficiently

Measure queue time, job duration and total runner use separately. Start
with the jobs that dominate the critical path or account usage. Check the
actual runner class, account plan and [billing documentation](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
before estimating savings. Standard hosted runners for public projects,
larger runners, storage and private usage have different billing rules.

Keep platform-specific work such as Xcode on the required OS. Before
moving a lint or packaging job to Linux, compare tool versions, inputs,
outputs and failure behavior. If moving it loses platform coverage, keep
the original job. Record the before and after on comparable revisions.

## Trigger hygiene: stop paying for the same commit twice

The most common silent waste is a workflow that runs **twice on every change**:

```yaml
on:
  push:            # ← no branch filter: fires on EVERY push to EVERY branch
  pull_request:    # ← also fires for the PR built from those same commits
```

A push to a branch with an open PR can start both workflows. Compare
the actual head and merge revisions, event permissions and purposes.
Keep both where they verify different behavior. Otherwise restrict pushes
to branches that need a post-merge run.

```yaml
on:
  push:
    branches: [main]
  pull_request:
```

Path filters can leave required checks pending when an entire workflow
is skipped. Keep the required workflow running and handle any conditional
jobs explicitly. Verify the required result on a docs-only PR, a code
change and a failing dependency. Markdown can be a shipped artifact, as
it is in this repository.

## Concurrency: kill superseded runs automatically

Without a `concurrency` block, pushing three commits in quick succession starts
three full runs and lets all three finish. You only care about the last one.

```yaml
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
```

Cancel superseded checks only when a later run covers the same purpose.
For deployments, releases or stateful writes, choose separate concurrency
groups and a queue that preserves required work. Do not interrupt an
in-flight migration or discard an intermediate release.

## Caching and matrix choices

Key caches on dependency inputs and verify a clean run. Keep coverage for each supported runtime and every platform-specific contract. See [Caching and matrix choices](CACHE_MATRIX.md) for details.

## Check the cost of schedules

Scheduled workflows can run even when code has not changed. Estimate run
volume separately from actual usage and check each trigger against the
freshness requirement.

```yaml
on:
  schedule:
    - cron: '*/15 * * * *'   # every 15 min = ~2,880 runs/month. Almost never worth it on Actions.
```

- **Uptime / health checks** do not belong on Actions — a `*/5` or `*/15` cron is
  a runaway meter. Use a purpose-built external monitor (many have free tiers).
- **Daily rebuilds of static content that hasn't changed** (e.g. redeploying a
  site on a timer) are wasted runs — deploy on push instead, and keep a
  `workflow_dispatch:` for manual rebuilds.
- **DST/timezone hacks** that register two crons and gate one out still pay the
  runner spin-up (checkout + toolchain setup) for the run that no-ops. Gate
  *before* the setup steps, or compute the schedule so only one fires.
- Genuinely periodic jobs (a real nightly build) are fine — just right-size the
  frequency to how often the input actually changes.

Find them all across a repo:

```bash
grep -rl "schedule:" .github/workflows/
```

## Bound failure time

- A job that fails after nine minutes has consumed nine minutes of runner time. Order steps cheap-to-expensive
  and lint/typecheck **before** the long build, so bad commits die fast.
- Add a `timeout-minutes:` to every job so a hung step can't burn the max 6-hour
  runner allotment.
- Flaky tests that auto-retry the whole workflow multiply cost — fix the flake
  rather than papering over it with reruns.

## Measure before and after

Don't guess which workflow is expensive — measure:

- Compare billed usage by runner class with the account usage report.
- Group run counts by workflow and event. Look for duplicate builds,
  retries and schedules. Compare queue and execution times separately.

Fix the top one or two offenders first; the distribution is almost always
long-tailed.

## Checklist

```
Audit:
- [ ] Identified every macOS/Windows job — each justified, or moved to Linux
- [ ] Listed every schedule: cron and confirmed each is worth running 24/7
- [ ] Compared runs-per-workflow to merge frequency (excess = double-fire/over-schedule)

Triggers:
- [ ] push scoped to gated branches (e.g. [main]); pull_request handles pre-merge
- [ ] No workflow builds the same commit on both push and pull_request
- [ ] Path filters preserve required checks and validate shipped documentation

Concurrency:
- [ ] concurrency + cancel-in-progress on CI workflows
- [ ] Deploy/release workflows use a distinct group and do NOT cancel mid-run

Caching & speed:
- [ ] Dependencies cached, keyed on the lockfile, with restore-keys
- [ ] setup-* built-in caching used where available
- [ ] Cheap checks (lint/typecheck) run before the long build; jobs have timeout-minutes
- [ ] macOS brew steps skip auto-update (HOMEBREW_NO_AUTO_UPDATE)

Matrix:
- [ ] Full matrix on main/nightly; reduced matrix on PRs
- [ ] Only supported runtime versions; only necessary OSes
```

For the correctness side of CI (what a gate should actually *check* per language),
see the language-specific project/setup skills. This skill is about making that
gate **cheap and fast** without weakening it.
