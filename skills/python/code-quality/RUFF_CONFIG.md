# Ruff Configuration Reference

## Check the effective settings

Start with the project’s version and one affected file. Compare
`ruff check --show-settings path/to/file.py` with the CI invocation.
Use `ruff check --show-files .` to catch skipped directories and nested
configs. A command-line `--select` replaces the configured selection.
For public re-exports use explicit aliases or `__all__` to express intent.

## Example configuration for a Python 3.10 floor

```toml
[tool.ruff]
line-length = 88
target-version = "py310"

[tool.ruff.lint]
select = [
    "E",      # pycodestyle errors
    "W",      # pycodestyle warnings
    "F",      # Pyflakes
    "I",      # isort
    "B",      # flake8-bugbear
    "C4",     # flake8-comprehensions
    "UP",     # pyupgrade
    "ARG",    # flake8-unused-arguments
    "SIM",    # flake8-simplify
    "TC",    # flake8-type-checking
    "PTH",    # flake8-use-pathlib
    "ERA",    # eradicate (commented code)
    "PL",     # pylint
    "RUF",    # ruff-specific
]
ignore = [
    "E501",    # line too long (allow long literals and URLs)
    "PLR0913", # too many arguments
    "PLR2004", # magic value comparison
]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["ARG001"]


[tool.ruff.lint.isort]
known-first-party = ["my_library"]
force-single-line = true

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
```

## Rule Categories

| Code | Category | Description |
|------|----------|-------------|
| E, W | pycodestyle | PEP 8 style |
| F | Pyflakes | Logical errors |
| I | isort | Import sorting |
| B | flake8-bugbear | Bug patterns |
| C4 | comprehensions | Simplify comprehensions |
| UP | pyupgrade | Modern syntax |
| S | bandit | Security |
| ARG | unused-arguments | Unused params |
| SIM | simplify | Code simplification |

## Commands

```bash
ruff check src tests           # Lint
ruff check --fix src tests     # Lint + autofix
ruff format src tests          # Format
ruff check --select=I --fix .  # Fix imports only
```

## A Rule You Enabled Isn't a Rule That Fires

Linters ship exemptions, and the costly ones are invisible: the rule is in
`select`, the job is green, and the class of mistake you believed was policed
walks straight through. Before relying on a check to protect something, write
the violation on purpose once and confirm it gets reported.

The Ruff default that bites hardest is `dummy-variable-rgx`. It exists so
`_`-prefixed throwaways don't trip unused-variable checks, but its default
pattern matches **any** leading-underscore name — so `F811` (redefinition of an
unused name) ignores every private helper in the codebase.

```python
# module.py — two module-level definitions. The FIRST one is dead code.
def _is_rate_limited(response):          # never called; editing it has no effect
    return response.status_code == 403

def _is_rate_limited(response):          # this is the one that wins
    return response.status_code == 403 and "rate limit" in response.text.lower()
```

`ruff check --select F811` passes clean on that file. Rename both to
`is_rate_limited` and it fires immediately (verified on Ruff 0.17.0). The gate is
working — the *name* opted out of it.

This shape shows up most often after two branches independently add the same
module-level helper and a conflict resolution keeps both sides. Nothing goes
red; the bodies usually agree at first; then someone patches the dead copy and
cannot work out why the behaviour didn't change.

Prefer fixing it in config, so the check actually covers private names:

```toml
[tool.ruff.lint]
dummy-variable-rgx = "^_$"   # only a bare `_` is a throwaway
```

State the tradeoff honestly before adopting it: `_, keep = pair()` stays silent,
but `_unused = compute()` now trips `F841`. In a codebase that leans on `_name`
throwaways that is real noise — delete the assignment or use a bare `_` rather
than reverting the regex.

Independently, after resolving a conflict in a module both branches edited, look
for duplicated **module-level** definitions directly — this catches shadowing
the linter's config can't. The anchored pattern is deliberate: nested `def`/
`class` inside a class or function is indented and won't match, which is the
scope where accidental shadowing actually costs you.

```bash
grep -E '^(async def|def|class) ' module.py |
    sed -E 's/^(async )?(def|class) ([A-Za-z_][A-Za-z0-9_]*).*/\3/' | sort | uniq -d
```

The habit generalizes past Ruff: when a check is load-bearing, introduce the
mistake once and watch it get caught, the same way a regression test is only
trustworthy after you've seen it go red.

Review hits manually for legitimate overloads and conditional implementations.
