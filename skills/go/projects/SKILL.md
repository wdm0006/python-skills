---
name: building-go-projects
description: Configure Go modules, toolchain versions, golangci-lint and CI. Use for Go-specific release checks, CLI failure handling, deterministic output and HTTP clients.
---

# Go Project Setup & CI

Go's CI is deceptively easy to get *green* and hard to get *correct*. The traps
below all share one failure mode: a job that reports success while proving
nothing, or a config that breaks on a PR that never touched it. Each rule here
comes from a real green-but-wrong (or red-on-unrelated-PR) gate.

## Module path must match the repo URL

`go.mod`'s `module` line and every internal import must use the path users
actually `go install`/`go get`. A stale owner or renamed repo compiles and tests
locally but breaks `go install github.com/<owner>/<repo>@latest` for everyone.

```
module github.com/owner/project   // MUST equal the canonical repo URL
```

When you rename it, rename every internal import ref too (`grep -rl old/path`).
It's a mechanical string rename; `go build`/`go vet`/`gofmt` stay clean after.

## Pin the toolchain — `GOTOOLCHAIN=auto` makes a version matrix lie

With the default `GOTOOLCHAIN=auto`, Go silently downloads and switches to the
version in `go.mod`'s `go` directive whenever the installed toolchain is older.
So a CI matrix of `['1.21','1.22','1.23']` against `go 1.24.2` in `go.mod` runs
**1.24.2 in every cell** — the matrix tests nothing it claims to.

Keep them consistent: the `go` directive, the `setup-go` version(s), and the
matrix must agree.

```yaml
# ci.yml — matrix versions must be >= the go.mod directive
strategy:
  matrix:
    go: ['1.24', '1.25']
steps:
  - uses: actions/setup-go@v5
    with: { go-version: '${{ matrix.go }}' }
```

**gofmt runs under the `setup-go` SDK version, not the runtime toolchain.** Even
if `go build`/`go test` auto-upgrade via `GOTOOLCHAIN`, `gofmt` uses whatever
`setup-go` installed. Bumping `setup-go` can change gofmt's output (e.g. newer
gofmt realigns single-line declarations), turning a formatting check red on a PR
that changed no code. Run `gofmt` locally under the *same* version CI installs,
commit the reformat once, and pin `setup-go` so it doesn't drift again.

## golangci-lint: the config's `version` key must match the installed major

golangci-lint's `lint` job fails at the `config verify` step — before a single
line is linted — when `.golangci.yml` doesn't match the installed major version.
The rule of thumb:

- **v1** (installed by `golangci-lint-action@v6`): **no** top-level `version:`
  key. Use `disable-all` / `exclude-use-default`. v1's schema rejects `version`
  as an unknown property.
- **v2** (installed by `golangci-lint-action@v8`): `version: "2"` (a quoted
  string), `linters.default: none`, `enable: [...]`. v1-only keys like
  `disable-all` fail verify.

A config with `version: 2` (numeric) plus v1-only keys fails verify on **both**
majors. Pick a lane and keep the action version and config in lockstep:

```yaml
# v2 lane
- uses: golangci/golangci-lint-action@v8
```
```yaml
# .golangci.yml (v2)
version: "2"
linters:
  default: none
  enable: [govet]
run:
  timeout: 5m   # v2 removed the --timeout CLI flag; set it HERE, not in args:
```

Do **not** pass `args: --timeout=...` to the v2 action — the flag was removed and
the job errors. Put the timeout under `run.timeout` in the config instead.

### Pin the linter version and don't trust the capped issue list

- `version: latest` on the action only tracks the newest release of the major
  the *action* supports. A workflow on an old action major silently keeps
  installing an end-of-life linter, and the resolved version appears only in the
  run log (`gh run view <id> --log | grep -i golangci`), never in the workflow.
  Pin an explicit `version: vX.Y.Z` and commit a `.golangci.yml` that names the
  enabled linters (`default: none` + explicit `enable`), so the gate is recorded.
- golangci-lint caps repeats of one finding (`max-same-issues`, default 3), so a
  red run that lists three `errcheck` hits may have dozens. Run `errcheck ./...`
  (or set `issues.max-same-issues: 0` while fixing) and clear them all, or the
  rest resurface next run. Bare calls to `(T, error)` functions in `_test.go`
  benchmarks are the usual bulk.
- A branch cut before a lint fix landed on the base fails lint on a clean,
  unrelated diff. Compare with a two-dot diff against the remote base
  (`git diff origin/main`), then rebase rather than re-fixing the file.
- staticcheck SA4026: Go's `-0.0` literal is *positive* zero. For a negative-zero
  test input use `math.Copysign(0, -1)`.

## A test job with no tests is a no-op gate

`go test -race ./...` exits 0 when there are zero `*_test.go` files. A repo can
advertise a race-detector CI job and have it prove nothing. Green here means
"nothing failed," not "behavior is verified."

Add real tests for the pure functions first — parsers, mappers, aggregators,
state counters are trivially unit-testable and give the gate teeth. If a `test`
job is the only quality gate, confirm it actually executes assertions, not just
that it's green.

## Go input and output boundaries

Sort serialized keys, preserve UTF-8 boundaries and reject non-finite values before comparisons. Simulate the same state changes in a dry run. See [Go input and output boundaries](INPUTS.md) for details.

## Mutation-testing a Go guard: the build can fail instead of the test

To prove a test catches a deleted guard, you mutate the guard and expect a
`--- FAIL`. In Go the mutation can instead break the *build*: neutering
`if math.IsNaN(x) { … }` to `if false { … }` can leave the `math` import unused,
and `go test` reports `imported and not used` with no test failures at all. A
`grep -c -- '--- FAIL'` then reads 0, which looks like a surviving mutant. Keep
the identifiers referenced — `if false && math.IsNaN(x) {` — and check that the
output contains a FAIL line, not just that the count changed.


## Linters that cap their own output

golangci-lint reports at most 3 identical issues by default
(`max-same-issues: 3`), so a red run listing three `errcheck` hits can hide
dozens. Before fixing "the 3 shown", run `errcheck ./...` (or set
`issues.max-same-issues: 0` temporarily) and fix them all, or the rest resurface
one run at a time. Benchmarks and tests count: calling a `(T, error)` function as
a bare statement in `*_bench_test.go` fails `errcheck` — use `_, err := f()` and
`b.Fatal`. A branch cut before a lint fix landed on the base fails on files its
own diff never touched; diff two-dot against the base tip and rebase rather than
re-fixing.

## CLI and HTTP failures

Exercise real exit codes and bounded HTTP calls. Test the failure path independently of compilation. See [CLI and HTTP failures](CLIENTS.md) for details.

## Checklist

```
Go project health:
- [ ] go.mod module path == canonical repo URL; internal imports match
- [ ] go directive, setup-go version(s), and CI matrix all consistent
- [ ] gofmt run under the same version setup-go installs (reformat committed once)
- [ ] .golangci.yml version key matches the installed golangci-lint major (v1: none; v2: "2")
- [ ] golangci-lint `version:` pinned to an explicit release; errcheck run uncapped before declaring lint clean
- [ ] golangci-lint-action version paired with the config lane; timeout in run.timeout, not args
- [ ] test job actually has *_test.go files with assertions (race gate isn't a no-op)
- [ ] no map ranged directly into serialized/committed output (sort first)
- [ ] dry-run applies planning-state transitions and suppresses only external writes
- [ ] bounded text is truncated on UTF-8 rune boundaries through one shared helper
- [ ] git/gh wrappers depend on an injectable Runner, not os/exec + stderr string-matching
- [ ] outbound HTTP sets Timeout and User-Agent (and Accept-Language if parsing display text)
```
