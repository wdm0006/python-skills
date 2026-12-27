---
name: writing-technical-guides
description: Plan and draft developer tutorials, engineering posts, project READMEs and release notes from code or evidence. For line editing with a prose linter use editing-prose-with-riff. For API docstring conventions use documenting-python-libraries.
---

# Write a guide a developer can use

Start from a reader task and a stopping point. A reader who follows the
instructions should be able to tell whether the result worked. Preserve
the project’s voice, vocabulary and chosen environment.

## Choose a structure

| Format | Open with | Include before the end |
|---|---|---|
| README | A problem and the shortest useful example | Supported environments, limitations and a next step |
| Tutorial | Starting state and a visible outcome | Inputs, commands, checks, a likely failure and cleanup |
| Engineering post | One surprising observation | Reproduction, competing explanations, tradeoff and scope |
| Release notes | Which users are affected | Behavior change, compatibility, migration and rollback |

## Establish what can be said

Build a small evidence ledger. Pair each version, supported platform,
public name and numeric claim with a source at the same revision. Prefer
shipped artifacts and consumer behavior over plans. For unreleased work
label the target version and avoid telling readers to install it already.

For a release, compare the two actual tags and check the published assets.
An internal refactor merits a migration step only if callers see a change.
For a performance post include workload, machine class, baseline, sample
count, variability and a way to rerun it. Without a comparable baseline,
describe the change without claiming a speedup.

## Write the runnable path

State the shell, starting directory, prerequisites and where output goes.
Keep commands separate from sample output. Use fictional inputs and make
placeholders obvious. Give a checkpoint immediately after a state change.
Flag destructive, billable or externally visible actions before the command.
Do not publish or run those actions as part of a documentation check.

Example for a fictional CLI changing its output location:

> In 2.0, exports go into the current directory. A scheduled job that
> previously read `reports/orders.csv` will keep reading yesterday’s file.
> Pass `--output reports/orders.csv` and check that the newest order ID
> appears before resuming the schedule.

The symptom gives readers a reason to migrate. The order ID detects a stale
file that an existence check misses. Verify flags against the actual CLI
before using a pattern like this in a real project.

## Review as a new user

Follow the safe steps in a disposable directory without a development
checkout on the import path. Record what you actually ran, what came from
source inspection and what requires an account or unavailable platform.
If the example fails, locate the first disagreement before editing the text.

Check anchors and copyable commands after rendering Markdown. For a prose
pass, use [editing-prose-with-riff](https://github.com/wdm0006/dev-skills/blob/main/skills/common/riff/SKILL.md)
when available. Reconcile every changed number, qualifier, link and command
with the evidence ledger after editing. Keep a technically necessary caveat
even when a style rule flags it.
