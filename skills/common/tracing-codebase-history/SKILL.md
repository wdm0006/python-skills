---
name: tracing-codebase-history
description: Orient in an unfamiliar repository, trace a feature through entry points or investigate why behavior changed using Git history, tests and decision records. For a live outage use diagnosing-production-incidents.
---

# Follow one behavior through the repository

Start with a concrete question. “Where is a refund rounded, and why?”
usually yields a more useful map than a directory tour. Ask whether the
answer must describe the installed release, default branch or working copy.

## Establish what is running

Record the revision and relevant local changes. Check the package manifest,
executable entry point and deployment configuration. Identify generated
code, vendored sources and feature switches. If two implementations exist,
trace which one the active configuration selects. Prefer read-only inspection
until the build, dependencies and setup scripts are understood.

```bash
git rev-parse HEAD
git status --short
git rev-parse --is-shallow-repository
git grep -n -F 'refund_total' HEAD -- src tests
```

Replace the symbol and paths with the observed names. A search at HEAD
omits local edits. Inspect the working copy separately when relevant.

## Build a small map

Trace one input from a public entry through validation and transformation
to its first durable effect and the returned result. Then follow a failure
or retry. Record each edge with a file, symbol and evidence such as a call,
registration, test assertion or observed trace. Label dynamic dispatch,
jobs and remote dependencies that require runtime confirmation.

## Recover the decision

```bash
git log --follow --oneline -- src/refunds.py
git log -S 'refund_total' -p -- src/
git log -G 'round|quantize' -p -- src/refunds.py
git blame -w -L 30,55 HEAD -- src/refunds.py
```

Use one path with `--follow`. A count change search (`-S`) can miss an
edit retaining the symbol. A changed-line search (`-G`) can reveal that
edit. Inspect the patch, its parent and tests at the same revision. For a
merge, compare against the relevant parents. Check earlier filenames,
squashes and shallow history before claiming a change first appeared then.

Example: blame points to a formatting pass. Its parent already rounds the
refund. An earlier change moves rounding from each line item to the order
total, accompanied by a test with two half-cent amounts. That establishes
the behavior and a regression case. Only a decision record, review or
commit explanation can establish the intended reason. Avoid attributing
motives to the last editor.

## Hand off the minimum useful map

Give the revision, a short path with links, confirmed facts, an alternative
explanation and the next discriminating check. If a known-good revision is
available, propose a reproducible comparison in a clean worktree. Preserve
local edits. Do not switch the user’s branch or execute historical code as
a side effect of an orientation request.
