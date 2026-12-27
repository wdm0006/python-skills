# Contributing

A useful first contribution is one example of a task an agent gets wrong.
[Report a problem or suggest a workflow](https://github.com/wdm0006/dev-skills/issues/new/choose)
with a short prompt and the result you expected. For security concerns,
use the [private reporting process](SECURITY.md).

For a small correction, link the exact section and show the corrected
instruction. For a new workflow, explain what makes it distinct from the
closest existing skill. Use synthetic data and keep private logs out of
screenshots, issues and pull requests.

See the [release checklist](docs/RELEASING.md) for versioning and distribution.

## Local checks

Use Python 3.11 or newer. Run these commands from the repository root.

```bash
# Offline, no dependencies. The uv integration case is skipped.
python3 -m unittest discover -s tests
# Lint helper scripts, repository tools and tests. Leaves fixture inputs alone.
uvx ruff@0.17.0 check .
# Full suite including the toolchain fixture. May download tools.
RUN_UV_FIXTURE=1 uv run --no-project --python 3.12 --with 'pytest>=9,<10' python -m pytest
bash tests/smoke_scaffold.sh
```

## Adding or changing a skill

1. Describe when to activate and which adjacent request belongs elsewhere.
2. Put the decision and final checks in SKILL.md. Link longer examples from
   the same directory. Keep relative links inside the skill. For optional
   references to another skill, use its published name and the full GitHub
   file URL on main. Installers can rename or omit sibling directories.
   Mark incomplete Python snippets as `python fragment`.
3. State prerequisites and side effects. Demonstrate a success and a refusal
   or failure. Use synthetic data and a temporary directory for tests.
4. Update the appropriate skill table in CATALOG.md and membership in
   .claude-plugin/marketplace.json. Run `python3 tools/catalog.py` and commit
   the generated sections in README.md and CATALOG.md along with BUNDLES.md
   and skills.sh.json. Verify with `python3 tools/catalog.py --check`.
5. With Claude Code installed, run `python3 tools/catalog.py --check --install`
   to validate the marketplace and compare the installed inventory for each
   bundle in a temporary configuration. This does not invoke a model.
6. Add positive and neighboring prompts following [evals](evals/README.md).
   Keep private transcripts outside the repository. Treat fixture files as
   immutable inputs and exclude them from formatting.

In the PR describe the failing example, the new observable behavior, commands
run, and anything requiring a real service or a separate platform to verify.

## Creative workflow smoke test

Run `uvx --from playwright==1.66.1 playwright install chromium` once if the
matching browser is missing. Then run `python3 tests/smoke_creative.py`.
It exercises the Playwright helper on a disposable loopback page and Riff
on synthetic prose, including a deliberately changed number. It also checks
the [creative evaluation inputs](evals/README.md#comparing-output-with-and-without-guidance)
in Chromium and static Riff before any optional live trials. The first run
can download dependencies. No model key or external site is needed.
