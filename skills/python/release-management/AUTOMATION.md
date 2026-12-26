# Release Automation

This is the canonical PyPI release pipeline for the skill set. Other skills
(packaging, project setup) point here instead of carrying their own copy.

## Contents
- Version bump script
- The canonical publish workflow (trusted publishing)
- TestPyPI dry run
- End-to-end release runbook

## Version bump script

`scripts/bump_version.py` updates the version in `pyproject.toml`, a literal __version__ in the matching src-layout package
`__init__.py` (review custom package names separately), and (optionally) inserts a dated heading into `CHANGELOG.md`.

```bash
uv run python scripts/bump_version.py patch              # 1.2.3 -> 1.2.4
uv run python scripts/bump_version.py minor --changelog  # 1.2.3 -> 1.3.0 + changelog
uv run python scripts/bump_version.py 2.0.0              # set an explicit version
uv run python scripts/bump_version.py minor --dry-run    # preview, write nothing
```

It refuses to set a version lower than the current one unless `--allow-downgrade`
is passed, so a fat-fingered release can't quietly ship backwards.

## The canonical publish workflow (trusted publishing)

Use a protected release environment and configure the [PyPI trusted publisher](https://docs.pypi.org/trusted-publishers/) for this workflow and environment.
Only stable three-component tags may publish. The build has read access.
The publish job receives the checked distributions and never checks out source.

```yaml
# .github/workflows/release.yml
name: Release
on:
  push:
    tags: ['v*']
permissions:
  contents: read
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
      - run: uv build --out-dir "$RUNNER_TEMP/packages"
      - name: Match both artifacts to the stable tag
        run: |
          cd "$RUNNER_TEMP/packages"
          uvx twine check --strict ./*
          python - <<'PY'
          import email, os, pathlib, re, tarfile, zipfile
          tag = os.environ["GITHUB_REF_NAME"]
          if not re.fullmatch(r"v[0-9]+[.][0-9]+[.][0-9]+", tag):
              raise SystemExit("Only stable releases may publish")
          root = pathlib.Path(".")
          wheel, = root.glob("*.whl")
          source, = root.glob("*.tar.gz")
          with zipfile.ZipFile(wheel) as z, tarfile.open(source) as t:
              meta, = [n for n in z.namelist() if n.endswith(".dist-info/METADATA")]
              info, = [n for n in t.getnames() if n.count("/") == 1 and n.endswith("/PKG-INFO")]
              for raw in (z.read(meta), t.extractfile(info).read()):
                  if email.message_from_bytes(raw)["Version"] != tag[1:]:
                      raise SystemExit("Tag and distribution version differ")
          PY
      - uses: actions/upload-artifact@v4
        with:
          name: packages
          path: ${{ runner.temp }}/packages/
          if-no-files-found: error
  publish:
    needs: build
    runs-on: ubuntu-latest
    environment: release
    permissions:
      id-token: write
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: packages
          path: dist
      - uses: pypa/gh-action-pypi-publish@release/v1
  release:
    needs: publish
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: packages
          path: dist
      - uses: softprops/action-gh-release@v2
        with:
          files: dist/*
          generate_release_notes: true
```

This recipe assumes one pure Python wheel and one source distribution.
Add a clean wheel import using the actual module before uploading artifacts.
If GitHub release creation fails after PyPI succeeds, rerun only the failed job.

## TestPyPI dry run

Use a clean local build directory and the separate TestPyPI credentials.
This is a real upload to the test index. Do not push a rehearsal tag.

```bash
uv build
uvx twine check dist/*                                   # metadata sanity
uvx twine upload --repository testpypi dist/*            # needs a TestPyPI token
```

## End-to-end release runbook

```
- [ ] All tests green on main
- [ ] uv run python scripts/bump_version.py <part> --changelog
- [ ] Review the changelog including comparison links and stage only intended changes
- [ ] git diff --cached && git commit -m "Release vX.Y.Z"
- [ ] git tag -a vX.Y.Z -m "Release vX.Y.Z" && git push origin refs/tags/vX.Y.Z
- [ ] Workflow builds, publishes to PyPI, then creates the GitHub release
- [ ] Verify: from outside the checkout, run uv run --no-project --isolated --with DIST==X.Y.Z python -c "import MODULE"
```
