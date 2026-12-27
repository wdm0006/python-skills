# CLI and HTTP failures

## Shelling out to git/gh: inject a runner, don't string-match stderr

CLIs that wrap `git`/`gh` by exec'ing them and classifying failures with
`strings.Contains(stderr, "404")` / `"auth login"` are brittle (tool output
wording changes between versions) and effectively untestable — there's no seam
to inject a fake. Define a small runner interface so tests can supply canned
output and error paths:

```go
type Runner interface {
    Run(ctx context.Context, name string, args ...string) (stdout, stderr string, err error)
}
```

Depend on `Runner`, not `os/exec` directly. Prefer structured output where the
tool offers it (`gh api`, `--json`) over scraping human-readable stderr.

## Exit codes are the API: fail closed, then verify the fix

A CI gate is only as honest as its exit code. [Rampart](https://github.com/wdm0006/rampart),
a Go CLI that audits and enforces GitHub branch protection across repos, treats
this as the core contract: an unreadable repository is a **failure**, never a
pass with a warning, because "couldn't check" and "compliant" must not share an
exit code. The same discipline applies to any tool whose non-zero exit blocks a
pipeline:

- **Classify every failure path before shipping.** Clean, non-compliant, and
  unreadable are three different outcomes with three different exit codes.
  Collapse them and the gate lies in exactly the direction CI rewards.
- **Fail closed on unknown states.** If the tool cannot tell whether a target
  is compliant, that is a failure. A warning that exits 0 is a pass in every
  pipeline that consumes it.
- **Re-verify after mutation.** `rampart apply` re-audits after writing
  protection, so "applied" means "verified applied", not "the API returned
  2xx". Any command that changes external state should confirm the change took.
- **Pin the contract in docs and tests.** Rampart's README states the exit
  contract, a TLA+ model checks the decision logic exhaustively, and a
  mutation gate in CI flips each comparison operator to confirm the suite
  notices (17 fail-open mutants, all killed). You don't need formal methods to
  steal the pattern: a test per exit path, plus a mutation pass over the
  operators the gate depends on.


## Outbound HTTP: always set a timeout and User-Agent

Scrapers/clients built on the default `http.Get` have **no timeout** (a hung
peer hangs the process forever) and no `User-Agent` (some services throttle or
block that). Use an explicit client:

```go
client := &http.Client{Timeout: 15 * time.Second}
req, _ := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
req.Header.Set("User-Agent", "project/1.0 (+https://github.com/owner/project)")
resp, err := client.Do(req)
```

Three details that bite in practice:

- **A UA is not cosmetic.** Some hosts answer the default `Go-http-client` agent
  with a 403, so the failure looks like an auth or outage problem. Send a
  descriptive one.
- **Pin `Accept-Language` when a parser matches display text.** A prose regex
  (`N items on …`) is only valid for the locale it was written against;
  without the header, a localized response parses to zero matches with no error.
  Set `req.Header.Set("Accept-Language", "en-US,en;q=0.9")`. Pinning narrows the
  hazard, it does not remove it — prefer a machine-readable attribute
  (`data-date`, a JSON endpoint) when the source offers one.
- **Hold the client in a package-level `var`** (`var httpClient = &http.Client{...}`)
  so tests can swap its transport for an `httptest` server and assert the headers
  and timeout were actually set.

Regex/markup-based scraping is inherently fragile — a timeout + UA is the
minimum robustness; treat parse failures as errors, not silent empties. If you
add a "parsed zero results" guard, test it against a *captured real page*: a
sanity check that looks for a total on one line (`([\d,]+) items`) never
fires when the live markup wraps that total across indented lines, so it only
ever triggers on hand-written fixtures.
