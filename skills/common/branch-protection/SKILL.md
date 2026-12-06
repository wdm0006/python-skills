---
name: enforcing-branch-protection
description: Audits and enforces GitHub branch protection across repos with Rampart — define your policy once in rampart.yaml, audit every repo against it, and apply fixes with a dry-run-first, fail-closed workflow. Covers the config format (approvals, status checks, force-push and deletion protection, push allowlists), per-repo overrides, scheduled audits in CI with baselines, and the audit/apply exit contract. Use when setting up branch protection on a new repo, checking whether an org's repos are actually protected, remediating drift, or wiring a scheduled compliance audit.
---

# Enforcing Branch Protection with Rampart

Branch protection drifts the moment you look away: a repo created without
rulesets, an "temporary" admin merge, a force push nobody noticed. Rampart
([wdm0006/rampart](https://github.com/wdm0006/rampart)) makes protection a
declared, auditable artifact instead of a per-repo settings page. You define
the policy once in YAML; `rampart audit` checks every repo against it and
`rampart apply` fixes what drifted.

## Install and first audit

```bash
brew install wdm0006/tap/rampart

# Generate a default config
rampart init

# Audit every repo you own (public and private)
rampart audit --owner yourname
```

`audit` is read-only and combines classic branch protection with GitHub
rulesets, so it reports the *effective* protection of each repo's default
branch. Exit code: 0 when everything is compliant, non-zero when any repo is
non-compliant **or cannot be read**. That last part is deliberate — "couldn't
check" is a failure, not a pass.

## Define the policy once

`rampart.yaml` states what every repo must have:

```yaml
branch: default            # each repo's actual default branch
allow_stricter_rules: false
rules:
  require_pull_request: true
  required_approvals: 1
  dismiss_stale_reviews: true
  enforce_admins: true
  allow_force_pushes: false
  allow_deletions: false
  required_checks: []
  # restrictions:            # optional push allowlist
  #   users: [yourname]
```

Two settings do most of the real-world work:

- **`allow_stricter_rules: true`** treats repos as compliant when their
  protection is *stricter* than your config — more approvals, extra required
  checks. Use it when the config is a floor, not a ceiling. With `false`
  (the default), any difference in either direction is drift.
- **Per-repo overrides** handle legitimate exceptions (a personal sandbox, a
  repo that must allow force pushes for a rewrite) without forking the config.

## Apply: dry-run first, then verify

```bash
rampart apply --owner yourorg --dry-run   # preview every write
rampart apply --owner yourorg             # write, then re-audit
```

Apply manages a dedicated named `rampart` ruleset and uses classic protection
where needed. It can only *add* protection — it never relaxes a rule another
ruleset or classic setting made stricter. After writing, it re-audits each
repository and reports `verified` only when the repo is actually compliant;
residual drift or a failed verification read exits non-zero. Never run apply
without the dry-run first: it is the cheapest possible review of a change that
touches every repo in scope.

## Keep it honest in CI

A policy nobody re-checks is a wish. Schedule an audit:

```yaml
# .github/workflows/audit.yml — run on a schedule, not just on PRs
on:
  schedule:
    - cron: "0 6 * * 1"   # weekly, Monday morning
```

- **Baseline the known drift.** `rampart audit --baseline baseline.json` fails
  only on drift *not already recorded*, so a long-standing exception stops
  painting every run red while new drift still fails. Regenerate with
  `--write-baseline` when you consciously accept new exceptions.
- **Scope what fails the build.** `--fail-on required_approvals,allow_force_pushes`
  makes only those rules affect the exit status; everything else is still
  printed and reported. Read errors always fail regardless.
- **Machine-readable output.** `--format json` puts results on stdout
  (progress on stderr) for piping into other tooling; `--report report.html`
  writes a self-contained HTML report for humans.

## The exit contract

Rampart's exit codes are load-bearing, and the same discipline applies to any
compliance tool you wire into CI: clean, non-compliant, and unreadable are
three different outcomes; collapse them and the gate lies. An unreadable repo
is a failure, a warning that exits 0 is a pass in every pipeline that consumes
it, and "applied" only counts when a re-audit confirms it.
