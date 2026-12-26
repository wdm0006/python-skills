import contextlib
import importlib.util
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (
    Path(__file__).parents[1]
    / "skills"
    / "python"
    / "release-management"
    / "scripts"
    / "bump_version.py"
)
SPEC = importlib.util.spec_from_file_location("bump_version", SCRIPT)
assert SPEC and SPEC.loader
BUMP_VERSION = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BUMP_VERSION
SPEC.loader.exec_module(BUMP_VERSION)


CHANGELOG = """\
# Changelog

## [Unreleased]

### Fixed
- Restored parity with the 1.2.3 behaviour described in the old notes.

## [1.2.2] - 2024-01-01

### Added
- Initial release.

[Unreleased]: https://example.com/compare/v1.2.2...HEAD
[1.2.3]: https://example.com/releases/v1.2.3
[1.2.2]: https://example.com/releases/v1.2.2
"""

PYPROJECT = """\
[tool.before]
version = "9.9.9"

[project]
name = "example"
version = "1.2.3"
description = "A version = \\"value\\" example"

[tool.after]
version = "8.8.8"
"""


class VersionMathTests(unittest.TestCase):
    """parse_version and bump_version are the pure core of the script."""

    def test_parse_version_splits_a_three_part_version(self):
        self.assertEqual(BUMP_VERSION.parse_version("1.2.3"), (1, 2, 3))
        self.assertEqual(BUMP_VERSION.parse_version("10.0.07"), (10, 0, 7))

    def test_parse_version_rejects_anything_else(self):
        for version in ("1.2", "1.2.3.4", "1.2.x", "v1.2.3", "1.2.-3", "1.2.3 ", "", "1.2.²"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                BUMP_VERSION.parse_version(version)

    def test_bump_types_move_the_expected_component(self):
        cases = [
            ("1.2.3", "major", "2.0.0"),
            ("1.2.3", "minor", "1.3.0"),
            ("1.2.3", "patch", "1.2.4"),
            ("0.9.9", "minor", "0.10.0"),
            ("1.9.0", "major", "2.0.0"),
        ]
        for current, spec, expected in cases:
            with self.subTest(current=current, spec=spec):
                self.assertEqual(BUMP_VERSION.bump_version(current, spec), expected)

    def test_explicit_version_is_used_verbatim(self):
        self.assertEqual(BUMP_VERSION.bump_version("1.2.3", "1.5.0"), "1.5.0")
        self.assertEqual(BUMP_VERSION.bump_version("1.2.3", "0.1.0"), "0.1.0")

    def test_explicit_version_must_be_well_formed(self):
        with self.assertRaises(ValueError):
            BUMP_VERSION.bump_version("1.2.3", "1.5")


class ProjectVersionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.project = Path(self.temp_dir.name)
        self.pyproject = self.project / "pyproject.toml"
        self.pyproject.write_text(PYPROJECT)

    def test_get_current_version_reads_project_table(self):
        self.assertEqual(BUMP_VERSION.get_current_version(self.project), "1.2.3")

    def test_update_changes_only_project_version(self):
        expected = PYPROJECT.replace('version = "1.2.3"', 'version = "1.2.4"')

        updated = BUMP_VERSION.update_version(self.project, "1.2.4")

        self.assertEqual(updated, [str(self.pyproject)])
        self.assertEqual(self.pyproject.read_text(), expected)

    def test_missing_project_version_uses_existing_failure_path(self):
        self.pyproject.write_text('[tool.example]\nversion = "9.9.9"\n\n[project]\nname = "example"\n')

        self.assertIsNone(BUMP_VERSION.get_current_version(self.project))
        self.assertEqual(BUMP_VERSION.update_version(self.project, "1.2.4"), [])


class UpdateChangelogTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.project = Path(self.temp_dir.name)
        self.changelog = self.project / "CHANGELOG.md"
        self.changelog.write_text(CHANGELOG)

    def headings(self, version):
        return re.findall(
            rf'(?m)^##\s*\[{re.escape(version)}\] - \d{{4}}-\d{{2}}-\d{{2}}$',
            self.changelog.read_text(),
        )

    def update(self, version, dry_run=False):
        return BUMP_VERSION.update_changelog(self.project, version, dry_run)

    def test_first_update_inserts_one_heading_below_unreleased(self):
        self.assertEqual(self.update("1.2.3"), BUMP_VERSION.CHANGELOG_UPDATED)

        self.assertEqual(len(self.headings("1.2.3")), 1)
        lines = self.changelog.read_text().splitlines()
        unreleased = lines.index("## [Unreleased]")
        self.assertEqual(lines[unreleased + 1], "")
        self.assertRegex(lines[unreleased + 2], r'^## \[1\.2\.3\] - \d{4}-\d{2}-\d{2}$')

    def test_repeated_update_reports_already_released(self):
        self.assertEqual(self.update("1.2.3"), BUMP_VERSION.CHANGELOG_UPDATED)
        after_first = self.changelog.read_bytes()

        self.assertEqual(self.update("1.2.3"), BUMP_VERSION.CHANGELOG_ALREADY_RELEASED)

        self.assertEqual(self.changelog.read_bytes(), after_first)
        self.assertEqual(len(self.headings("1.2.3")), 1)

    def test_missing_changelog_reports_no_changelog(self):
        self.changelog.unlink()

        self.assertEqual(self.update("1.2.3"), BUMP_VERSION.CHANGELOG_MISSING)

    def test_changelog_without_unreleased_heading_is_left_untouched(self):
        self.changelog.write_text(CHANGELOG.replace("## [Unreleased]\n", "", 1))
        before = self.changelog.read_bytes()

        self.assertEqual(self.update("1.2.3"), BUMP_VERSION.CHANGELOG_NO_UNRELEASED)

        self.assertEqual(self.changelog.read_bytes(), before)
        self.assertEqual(self.headings("1.2.3"), [])

    def test_dry_run_reports_the_outcome_without_writing(self):
        before = self.changelog.read_bytes()

        self.assertEqual(self.update("1.2.3", dry_run=True), BUMP_VERSION.CHANGELOG_UPDATED)

        self.assertEqual(self.changelog.read_bytes(), before)
        self.assertEqual(self.headings("1.2.3"), [])

    def test_version_mentioned_only_in_prose_or_links_is_not_a_release_heading(self):
        # The fixture already cites 1.2.3 in release notes and in a link
        # reference, so the first insertion must still happen.
        self.assertEqual(self.update("1.2.3"), BUMP_VERSION.CHANGELOG_UPDATED)
        self.assertEqual(len(self.headings("1.2.3")), 1)

    def test_other_versions_are_still_inserted(self):
        self.assertEqual(self.update("1.2.3"), BUMP_VERSION.CHANGELOG_UPDATED)
        self.assertEqual(self.update("1.3.0"), BUMP_VERSION.CHANGELOG_UPDATED)

        self.assertEqual(len(self.headings("1.2.3")), 1)
        self.assertEqual(len(self.headings("1.3.0")), 1)

    def test_existing_heading_for_a_longer_version_does_not_block_a_prefix(self):
        self.assertEqual(self.update("1.2.30"), BUMP_VERSION.CHANGELOG_UPDATED)
        self.assertEqual(self.update("1.2.3"), BUMP_VERSION.CHANGELOG_UPDATED)

        self.assertEqual(len(self.headings("1.2.3")), 1)
        self.assertEqual(len(self.headings("1.2.30")), 1)


class ChangelogReportingTests(unittest.TestCase):
    """--changelog must say what happened instead of silently doing nothing."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        # main() resolves --project, so match that here (/var -> /private/var).
        self.project = Path(self.temp_dir.name).resolve()
        (self.project / "pyproject.toml").write_text(PYPROJECT)
        self.changelog = self.project / "CHANGELOG.md"
        self.changelog.write_text(CHANGELOG)

    def run_main(self, spec="patch", *extra_args):
        argv = ["bump_version.py", spec, "--project", str(self.project), "--changelog"]
        argv.extend(extra_args)
        out = io.StringIO()
        original_argv = sys.argv
        sys.argv = argv
        try:
            with contextlib.redirect_stdout(out):
                BUMP_VERSION.main()
        finally:
            sys.argv = original_argv
        return out.getvalue()

    def test_updated_changelog_is_listed(self):
        output = self.run_main()

        self.assertIn(f"  - {self.changelog}\n", output)
        self.assertNotIn("Warning", output)

    def test_missing_unreleased_heading_is_reported(self):
        self.changelog.write_text(CHANGELOG.replace("## [Unreleased]\n", "", 1))
        before = self.changelog.read_bytes()

        output = self.run_main()

        self.assertIn("Warning", output)
        self.assertIn("## [Unreleased]", output)
        self.assertEqual(self.changelog.read_bytes(), before)

    def test_missing_changelog_file_is_reported(self):
        self.changelog.unlink()

        output = self.run_main()

        self.assertIn("Warning", output)
        self.assertIn(str(self.changelog), output)
        self.assertFalse(self.changelog.exists())

    def test_already_released_version_is_reported(self):
        output = self.run_main()
        self.assertIn(f"  - {self.changelog}\n", output)
        after_first = self.changelog.read_bytes()

        output = self.run_main("1.2.4")

        self.assertIn("already has a 1.2.4 heading", output)
        self.assertNotIn("Warning", output)
        self.assertEqual(self.changelog.read_bytes(), after_first)

    def test_dry_run_reports_without_writing(self):
        self.changelog.write_text(CHANGELOG.replace("## [Unreleased]\n", "", 1))
        before = self.changelog.read_bytes()

        output = self.run_main("patch", "--dry-run")

        self.assertIn("Warning", output)
        self.assertIn("## [Unreleased]", output)
        self.assertEqual(self.changelog.read_bytes(), before)


class ExplicitVersionCommandTests(unittest.TestCase):
    """`bump_version.py X.Y.Z` must set that version, not only major/minor/patch."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        # main() resolves --project, so match that here (/var -> /private/var).
        self.project = Path(self.temp_dir.name).resolve()
        self.addCleanup(self.temp_dir.cleanup)
        self.pyproject = self.project / "pyproject.toml"
        self.pyproject.write_text(PYPROJECT)

    def run_main(self, *args):
        argv = ["bump_version.py", *args, "--project", str(self.project)]
        out = io.StringIO()
        original_argv = sys.argv
        sys.argv = argv
        try:
            with contextlib.redirect_stdout(out):
                BUMP_VERSION.main()
        finally:
            sys.argv = original_argv
        return out.getvalue()

    def test_positional_version_sets_that_exact_version(self):
        output = self.run_main("1.5.0")

        self.assertIn("Version: 1.2.3 -> 1.5.0", output)
        self.assertIn('version = "1.5.0"', self.pyproject.read_text())
        self.assertEqual(BUMP_VERSION.get_current_version(self.project), "1.5.0")

    def test_positional_version_flag_form_agrees(self):
        self.run_main("--version", "1.5.0")

        self.assertEqual(BUMP_VERSION.get_current_version(self.project), "1.5.0")

    def test_positional_bump_type_still_works(self):
        self.run_main("minor")

        self.assertEqual(BUMP_VERSION.get_current_version(self.project), "1.3.0")

    def test_lower_positional_version_is_refused_without_allow_downgrade(self):
        with self.assertRaises(SystemExit) as raised:
            self.run_main("1.0.0")

        self.assertEqual(raised.exception.code, 1)
        self.assertEqual(BUMP_VERSION.get_current_version(self.project), "1.2.3")


SIBLING_VERSIONS = """
[tool.other]
version = {q}9.9.9{q}
"""


class QuoteStyleTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project = Path(self.temp_dir.name).resolve()
        self.addCleanup(self.temp_dir.cleanup)
        self.pyproject = self.project / "pyproject.toml"

    def write(self, q, version_line=None):
        version_line = version_line or f"version = {q}1.2.3{q}"
        self.pyproject.write_text(
            "[tool.before]\n"
            f"version = {q}7.7.7{q}\n\n"
            f"[project]\nname = \"demo\"\n{version_line}\n"
            + SIBLING_VERSIONS.format(q=q)
        )

    def run_main(self, *args):
        original_argv = sys.argv
        sys.argv = ["bump_version.py", *args, "--project", str(self.project)]
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                BUMP_VERSION.main()
        except SystemExit as exit_:
            return exit_.code, out.getvalue()
        finally:
            sys.argv = original_argv
        return 0, out.getvalue()

    def test_both_quote_styles_update_only_project_version(self):
        for q in ('"', "'"):
            with self.subTest(quote=q):
                self.write(q)
                updated = BUMP_VERSION.update_version(self.project, "1.2.4")

                self.assertEqual(updated, [str(self.pyproject)])
                text = self.pyproject.read_text()
                self.assertIn(f"version = {q}1.2.4{q}", text)
                self.assertIn(f"version = {q}7.7.7{q}", text)
                self.assertIn(f"version = {q}9.9.9{q}", text)
                self.assertEqual(BUMP_VERSION.get_current_version(self.project), "1.2.4")

    def test_unrewritable_project_version_fails_without_release_instructions(self):
        self.write('"', 'version = """1.2.3"""')
        before = self.pyproject.read_text()

        code, output = self.run_main("patch")

        self.assertEqual(code, 1)
        self.assertNotIn("Version bumped", output)
        self.assertNotIn("git tag", output)
        self.assertNotIn("git push", output)
        self.assertEqual(self.pyproject.read_text(), before)

    def test_multiline_example_and_commented_header(self):
        text = '[project] # metadata\r\nname = "demo"\r\ndescription = """\r\nversion = "1.2.3"\r\n"""\r\n'
        self.pyproject.write_bytes((text + 'version = "1.2.3"\r\n').encode())
        cfg = self.project / "setup.cfg"
        cfg.write_text("[metadata]\nversion = 1.2.3\n[other]\nversion = 1.2.3\n")
        for name in ["demo", "other"]:
            package = self.project / "src" / name
            package.mkdir(parents=True)
            (package / "__init__.py").write_text("__version__ = '1.2.3'\n")
        self.assertEqual(self.run_main("patch")[0], 0)
        self.assertEqual(self.pyproject.read_bytes(), (text + 'version = "1.2.4"\r\n').encode())
        self.assertEqual(cfg.read_text(), "[metadata]\nversion = 1.2.4\n[other]\nversion = 1.2.3\n")
        self.assertIn("1.2.3", (package / "__init__.py").read_text())
        self.assertIn("1.2.4", (package.parent / "demo/__init__.py").read_text())

    def test_refusal_leaves_companions_untouched(self):
        self.write('"', 'version = """1.2.3"""')
        cfg = self.project / "setup.cfg"
        cfg.write_text("[metadata]\nversion = 1.2.3\n")
        log = self.project / "CHANGELOG.md"
        log.write_text(CHANGELOG)
        self.assertEqual(self.run_main("patch", "--changelog")[0], 1)
        self.assertEqual(cfg.read_text(), "[metadata]\nversion = 1.2.3\n")
        self.assertEqual(log.read_text(), CHANGELOG)

    def test_same_version_is_not_reported_as_failure(self):
        self.write("'")

        code, output = self.run_main("1.2.3")

        self.assertEqual(code, 0)
        self.assertIn("Version bumped", output)


if __name__ == "__main__":
    unittest.main()
