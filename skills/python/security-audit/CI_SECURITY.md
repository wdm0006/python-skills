# Security Scanning in CI

Wires bandit, pip-audit, semgrep, and detect-secrets into continuous integration so every push and pull request is gated on security findings, and keeps dependencies patched.

## Contents

- [GitHub Actions Job](#github-actions-job)
- [Using the Bundled Scan Script](#using-the-bundled-scan-script)
- [Pre-commit Hook for detect-secrets](#pre-commit-hook-for-detect-secrets)
- [Dependabot](#dependabot)
- [Triaging False Positives](#triaging-false-positives)

## GitHub Actions Job

Use the target project as the dependency input. For deployments, audit the
resolved production requirements as well. Commit the reviewed baseline and
the pre-commit hook below before enabling this job.

```yaml
# .github/workflows/security.yml
name: security

on:
  push:
  pull_request:

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        uses: astral-sh/setup-uv@v5

      - name: Bandit (static analysis)
        run: uv tool run bandit -r src/ -ll

      - name: pip-audit (dependency CVEs)
        run: uv tool run pip-audit .

      - name: Semgrep (SAST)
        run: uv tool run semgrep --config auto --severity ERROR --error --quiet src/

      - name: detect-secrets (hardcoded credentials)
        run: uvx pre-commit run detect-secrets --all-files
```

Each step exits non-zero on findings, which fails the job. `bandit -ll` gates on medium+ severity; drop to `-lll` for high-only. `semgrep --error` turns ERROR-severity findings into a non-zero exit.

## Using the Bundled Scan Script

After copying the bundled script into your project under scripts/ and installing its tools, run all scanners through the script this skill ships. It aggregates findings and exits non-zero when any is blocking (HIGH/CRITICAL bandit, any vulnerable dependency, ERROR-level semgrep, or any secret), so a single step gates the job.

Exit codes: `1` for a blocking finding, `2` when a requested scanner could not run at all (missing from `PATH`, failed to launch, or timed out), `0` only when every requested scanner ran and nothing blocking was found. A scanner that never ran leaves its class of finding unchecked, so it fails the gate rather than reporting a clean audit; the console summary and the `--output` JSON both name the scanners that did not run.

```yaml
      - name: Security scan
        run: uv run python scripts/security_scan.py . --output security-report.json

      - name: Upload report
        # Reports may include source snippets. Restrict artifact access.
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: security-report
          path: security-report.json
```

Skip a scanner that does not apply with `--skip` (choices: `bandit`, `pip-audit`, `semgrep`, `secrets`); for example `--skip semgrep` while tuning rules. At least one scanner must remain enabled. Empty output, missing result fields and scanner diagnostics fail the gate. The wrapper flags all detected secrets, including baseline matches. A skipped scanner is not counted as a failure, so use `--skip` for a scanner you deliberately do not want. The script reports a missing scanner as an error for that tool rather than crashing, and exits `2`, so install all four via `uv tool install` first. `--allow-scanner-failure` restores the tolerant exit `0` for callers that genuinely want it. `if: always()` uploads the JSON even when the scan fails, so findings are inspectable from the run.

## Pre-commit Hook for detect-secrets

Catch secrets before they reach history, not after CI. Create a baseline once, commit it, then wire the hook.

```bash
uv tool install pre-commit
uv tool run detect-secrets scan > .secrets.baseline
```

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/Yelp/detect-secrets
    rev: v1.5.0
    hooks:
      - id: detect-secrets
        args: ["--baseline", ".secrets.baseline"]
```

```bash
uv tool run pre-commit install
```

The hook scans staged files and blocks the commit on any secret not already recorded in the baseline. The hook checks staged files. Generate the baseline before installing so existing (audited) matches do not block every commit.

## Dependabot

pip-audit reports vulnerable dependencies; Dependabot opens the PRs that fix them. Together they close the loop — the scan fails CI, the update PR resolves it.

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: pip
    directory: "/"
    schedule:
      interval: weekly
    groups:
      dev-dependencies:
        patterns: ["*"]
        dependency-type: development

  - package-ecosystem: github-actions
    directory: "/"
    schedule:
      interval: weekly
```

The `github-actions` ecosystem also keeps the `setup-uv` and action pins in this workflow current. Grouping dev dependencies collapses routine bumps into one PR to cut review noise.

## Triaging False Positives

Suppress only after confirming a finding is genuinely safe, and record why — a bare suppression is indistinguishable from a missed bug.

**bandit — inline `# nosec`:** annotate the exact line, scoped to the specific test ID, with a reason.

```python
# Reviewed: host is validated against ALLOWED_HOSTS above.
subprocess.run(cmd, check=True)  # nosec B603
```

Prefer per-line `# nosec B<id>` over a bare `# nosec` so unrelated new issues on the same line still surface. Project-wide skips belong in `.bandit` (`skips: [B101]`), reserved for rules that never apply to the codebase (for example `B101` assert-used, which is expected in tests).

**semgrep — `# nosemgrep`:** annotate the line, scoped to the rule id.

```python
value = eval(expr)  # nosemgrep: python.lang.security.audit.eval-detected
```

**detect-secrets — the baseline:** a match already in `.secrets.baseline` is treated as reviewed and does not fail. Updating the baseline rewrites it and can exit zero on new matches. Keep this manual step out of enforcement jobs. After confirming a flagged string is a false positive (a test fixture, an example key), re-audit the baseline to mark it:

```bash
uv tool run detect-secrets scan --baseline .secrets.baseline
uv tool run detect-secrets audit .secrets.baseline
```

Auditing records the human decision in the baseline; committing the updated baseline is what silences the finding going forward. Never suppress a real secret — rotate it, then remove it from source.

**pip-audit — ignore a specific advisory:** when no fixed version exists yet and the code path is unreachable, pin and ignore the advisory id explicitly rather than disabling the scan.

```bash
uv tool run pip-audit --ignore-vuln GHSA-xxxx-xxxx-xxxx
```

Track each ignored advisory so it can be removed once a patched release ships.
