# Matching the CI environment

## Pin what gates the build, and reproduce the version CI resolves

An unpinned gating tool means the gate changes without a commit. A range like
`ruff>=0.4.0` resolves to whatever shipped this morning, and a release that
*widens file coverage* — a formatter that starts formatting code blocks inside
Markdown, a linter that promotes a rule to default — turns every open PR red on
files nobody touched.

Two habits:

- **Pin the linter, formatter, and toolchain** in the manifest, and bump them in
  a dedicated PR where the reformat is the whole diff.
- **Reproduce with the version CI resolves**, not the one you happen to have:

```bash
uvx ruff@0.16.4 format --check .      # exactly what the runner would install

# Node: CI does `npm ci` then `npx prettier --check web` — that's the LOCKFILE's
# prettier. A bare `npx prettier` fetches the latest and flags files CI is fine
# with. Read the pinned version, then ask for it.
grep -m1 -A2 '"node_modules/prettier"' package-lock.json
npx -y prettier@3.8.3 --check web
```

Formatting a file CI never complained about is not a fix — it's an unrelated
diff caused by using a different tool than the gate.

## Build the environment the runner builds

Package managers will happily invent an environment for you, and the one they
invent is not CI's.

- **A fresh clone or worktree has no virtualenv.** `uv run <tool>` silently
  creates a bare one *without* your dev extras, then fails with `Failed to
  spawn: ruff` — which reads like a missing dependency rather than a missing
  environment.
- **`uv run` re-syncs from the lockfile** against your *host* interpreter. On a
  Python newer than CI's matrix, a pinned dependency with no wheel for that
  version gets built from source and fails on a compiler error that has nothing
  to do with your change.
- **Locked and unlocked installs resolve different versions.** If CI runs
  `pip install -e ".[dev]"` (no lockfile) while a local `uv run` syncs from the
  lockfile, an unpinned dependency is old locally and new on the runner. A test
  asserting a version-sensitive value (a readability score, a formatted
  string) then passes under the lock and goes red in CI — or the reverse, if
  `uv run` silently swaps your hand-built environment for the locked one. Before
  calling a failure pre-existing or unrelated, note *which* install produced it
  (`importlib.metadata.version("<pkg>")`, not a stale `__version__`), and reproduce
  with the install CI uses.
- **Extras differ.** If CI installs `[dev,web]` and `make install` installs
  `[dev]`, the full suite errors at collection locally on an import CI has.

Build it explicitly, at CI's interpreter version, with CI's extras:

```bash
uv venv .venv --python 3.12 --seed
uv pip install --python "$PWD/.venv/bin/python" -e ".[dev,web]"
.venv/bin/python -m ruff check app tests scripts
.venv/bin/python -m pytest -m "not integration"
```

Driving the tools as `.venv/bin/python -m <tool>` sidesteps the re-sync entirely.
If you prefer `uv run`, pass `--no-sync`. And prefix with `env -u VIRTUAL_ENV`
when a shell profile exports one — otherwise the run is silently redirected into
an unrelated environment and its results mean nothing.

The same shape applies to credentials: a stale `GITHUB_TOKEN`/`GH_TOKEN` exported
by the shell profile takes precedence over a working stored login, so `gh` reports
"invalid token" even though `gh auth status` also lists a good keyring account.
Run the command with the variables unset instead of re-authenticating or editing
credentials: `env -u GITHUB_TOKEN -u GH_TOKEN gh pr checks`. Do this when you are
reading CI status to confirm a run, not only when pushing.
