# Dependency upgrades and compatibility

Use this when changing a declared minimum, widening a supported range, or
refreshing a lockfile. Work in a clean checkout with disposable environments.

## Establish the constraint

1. Identify the direct dependency, affected extras, Python floor and supported
   platforms. Record the installed version and the consumer behavior that
   needs to work. Reproduce the failure before changing constraints.
2. Separate the library's public compatibility promise in project metadata
   from the versions used to reproduce development and CI. Changing only a
   development lock cannot fix metadata already shipped to consumers.
3. Read upstream release notes across the proposed range. Check removed APIs,
   default changes and wheel availability on the oldest supported interpreter.

## Exercise both ends

For a uv-managed project, replace DIST with the actual dependency. Inspect
the diff before accepting changes to unrelated packages.

```bash
uv tree --invert DIST
uv lock --upgrade-package DIST
git diff -- pyproject.toml uv.lock
uv sync --locked --extra dev
uv run --locked pytest
uv build
```

Use a separate environment outside the checkout for each consumer test.
Install the exact built wheel plus the proposed minimum dependency in one,
and the wheel with the latest allowed dependency in another. Repeat for
each affected extra. Exercise the public behavior that relies on that
dependency, including an import without optional extras. Record the actual
versions and module paths. A successful resolver run proves compatibility
of declared constraints only.

If the backend floor changes, build once with that backend preinstalled in
a clean build environment and isolation disabled, then repeat a normal
isolated build. Check wheel metadata and package data in both.

## Decide and recover

If the minimum fails, fix the compatibility code or raise the minimum and
document the impact. Add an upper bound only with evidence and a condition
for removing it. Keep the failing input as a regression case. Roll back
metadata and lock together if the upgrade regresses a supported consumer.
