# Developer workflows

Pick a request and adapt the names to your project. Follow the links to
read the skills first. [Install bundles](BUNDLES.md) for Codex, Cursor or
GitHub Copilot, or [use Claude Code](README.md#plugin-bundles).

## Review a Python change before shipping

> Review the new output buffer option. Follow one caller that passes an
> empty list, show what happens to that exact object, and check the installed
> wheel from a clean directory. Leave publishing to me.

Use [code quality](skills/python/code-quality/SKILL.md) to distinguish
identity from equality. Use [API design](skills/python/api-design/SKILL.md)
for a public contract and [packaging](skills/python/packaging/SKILL.md)
to verify the documented import path. Keep the reproducer and installed
module path with the review.

## Investigate an implausible model score

> Accuracy jumped after adding account-level features. Trace when each
> feature became available, rebuild validation for new accounts and
> compare the same baseline on the same folds.

Start with [Python ML](skills/python/building-sklearn-pipelines/SKILL.md).
Check disjoint groups, late labels and unknown categories. Use
[threshold calibration](skills/common/threshold-calibration/SKILL.md)
only after the split is trustworthy. Preserve the final holdout.

## Rename a database column while workers run

> Review this PostgreSQL migration for old readers, late writers and
> skipped rows. Give me a rehearsal plan and the condition that would
> block cutover. Do not change the database.

[Trace the callers](skills/common/tracing-codebase-history/SKILL.md)
through background jobs and retries. Apply the
[PostgreSQL guide](skills/common/migrating-postgresql/SKILL.md) to
check for stale non-null values. Keep [Terraform address changes](skills/python/web-app-architecture/TERRAFORM.md)
separate from schema changes.

## Check whether a release caused an incident

> Use this redacted event timeline to compare builds. Which hypothesis
> can we rule out? What would we have to observe before declaring recovery?

![Build A failures rose from 0.5% to 6% before B received traffic. In the final window A was at 6.1% and B at 5.5%.](docs/showcase/incident.svg)

In the [synthetic incident](skills/common/diagnosing-production-incidents/SKILL.md),
build B cannot explain the start of the spike. Check traffic allocation and
shared dependencies before proposing a rollback. Use
[defect reporting](skills/common/defect-reports/SKILL.md) to separate a
confirmed symptom from an unproven cause.

## Defend a dashboard number

> Reconcile the delivery chart with the order IDs. Show where the count
> changes, then redraw the comparison for a reader who cannot use tooltips.

Start with [the sample CSVs](evals/fixtures/duplicate-region/files).
[Review the join](skills/common/derived-metrics/DATA_REVIEW.md), then
[choose a chart](skills/common/designing-data-visualizations/SKILL.md).
The five orders include one pending order. Of four measured deliveries,
three arrived on time. Include the units and exclusions in the text alternative.

## Launch a feature and teach people to use it

> Show the arrival time before motion starts. Write a short guide using
> the real booking action. Check the fare, keyboard path and phone layout.

[Art-direct the first frame](skills/common/cinematic-ui/SKILL.md),
[draft the tutorial](skills/common/writing-technical-guides/SKILL.md)
and [check the prose with Riff](skills/common/riff/SKILL.md). Use
[Playwright](skills/common/playwright/SKILL.md) for direct browser evidence.
For existing agent-qa recordings, [review the saved verdict](skills/common/agent-qa-testing/SKILL.md)
before deciding whether a new live run is necessary.
