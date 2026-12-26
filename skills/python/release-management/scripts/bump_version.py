#!/usr/bin/env python3
"""Bump version number in project files.

Usage:
    uv run python scripts/bump_version.py patch      # 1.2.3 -> 1.2.4
    uv run python scripts/bump_version.py minor      # 1.2.3 -> 1.3.0
    uv run python scripts/bump_version.py major      # 1.2.3 -> 2.0.0
    uv run python scripts/bump_version.py 1.5.0      # Set a specific version
"""

import argparse
import ast
from contextlib import contextmanager
import re
import sys
import tomllib
from datetime import date
from pathlib import Path
from typing import Literal

BUMP_TYPES = ("major", "minor", "patch")

# Outcomes of a --changelog request. Only CHANGELOG_ALREADY_RELEASED is an
# intentional no-op; the other two mean the caller asked for an entry that
# could not be written.
CHANGELOG_UPDATED = "updated"
CHANGELOG_ALREADY_RELEASED = "already-released"
CHANGELOG_MISSING = "no-changelog"
CHANGELOG_NO_UNRELEASED = "no-unreleased-heading"

ChangelogOutcome = Literal[
    "updated",
    "already-released",
    "no-changelog",
    "no-unreleased-heading",
]


def get_current_version(project_path: Path) -> str | None:
    """Get current version from pyproject.toml."""
    pyproject = project_path / "pyproject.toml"
    if not pyproject.exists():
        return None

    with pyproject.open("rb") as file:
        project = tomllib.load(file).get("project", {})

    version = project.get("version")
    return version if isinstance(version, str) else None


def parse_version(version: str) -> tuple[int, int, int]:
    """Parse a semantic version string into a (major, minor, patch) tuple."""
    parts = version.split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"Invalid version format: {version!r} (expected MAJOR.MINOR.PATCH)")
    return int(parts[0]), int(parts[1]), int(parts[2])


def bump_version(current: str, spec: str) -> str:
    """Calculate the new version from a bump type (major/minor/patch) or explicit version."""
    if spec in BUMP_TYPES:
        major, minor, patch = parse_version(current)
        if spec == "major":
            return f"{major + 1}.0.0"
        if spec == "minor":
            return f"{major}.{minor + 1}.0"
        return f"{major}.{minor}.{patch + 1}"

    # Otherwise treat spec as an explicit version; validate its format.
    parse_version(spec)
    return spec


def _replace_version(content: str, current: str, target: str) -> str:
    """Accept a replacement only if it changes exactly project.version."""
    expected = tomllib.loads(content)
    expected["project"]["version"] = target
    pattern = rf"""(?m)^[ \t]*version[ \t]*=[ \t]*(["'])({re.escape(current)})\1"""
    for match in re.finditer(pattern, content):
        candidate = content[:match.start(2)] + target + content[match.end(2):]
        if tomllib.loads(candidate) == expected:
            return candidate
    raise ValueError("Cannot safely rewrite project.version")


def _package_version(content: str, current: str, target: str) -> str:
    # Restrict edits to a single module-level literal, never comments or examples.
    lines = content.splitlines(keepends=True)
    for node in ast.parse(content).body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "__version__"
                and isinstance(node.value, ast.Constant)):
            continue
        if node.value.value != current:
            raise ValueError("Package __version__ differs from project.version")
        index = node.lineno - 1
        pattern = rf"""^(__version__[ \t]*=[ \t]*["']){re.escape(current)}(["'])"""
        lines[index], count = re.subn(pattern, rf"\g<1>{target}\2", lines[index])
        if not count:
            raise ValueError("Unsupported __version__ assignment")
    return "".join(lines)


@contextmanager
def _rollback(files):
    originals = {path: path.read_bytes() for path in files if path.is_file()}
    try:
        yield
    except Exception:
        for path, original in originals.items():
            if path.read_bytes() != original:
                path.write_bytes(original)
        raise


def _targets(project_path):
    return [project_path / "pyproject.toml", project_path / "setup.cfg",
            *sorted((project_path / "src").glob("*/__init__.py"))]


def update_version(project_path: Path, new_version: str, dry_run: bool = False) -> list[str]:
    current = get_current_version(project_path)
    if not current or current == new_version:
        return []
    parse_version(new_version)
    pyproject, cfg, *packages = _targets(project_path)
    content = pyproject.read_bytes().decode()
    changes = {pyproject: _replace_version(content, current, new_version)}
    name = tomllib.loads(content)["project"].get("name", "")
    module = re.sub(r"[-_.]+", "_", name).lower()
    for init in packages:
        if init.parent.name != module:
            continue
        original = init.read_bytes().decode()
        updated = _package_version(original, current, new_version)
        if original != updated:
            changes[init] = updated
    if cfg.is_file():
        lines = cfg.read_bytes().decode().splitlines(keepends=True)
        in_metadata = False
        for i, line in enumerate(lines):
            if line.lstrip().startswith("["):
                in_metadata = line.strip() == "[metadata]"
            if in_metadata:
                lines[i] = re.sub(
                    rf"^(version[ \t]*=[ \t]*){re.escape(current)}(?=\s*$)",
                    rf"\g<1>{new_version}", line,
                )
        if "".join(lines).encode() != cfg.read_bytes():
            changes[cfg] = "".join(lines)
    if not dry_run:
        with _rollback(changes):
            for path, text in changes.items():
                path.write_bytes(text.encode())
    return [str(path) for path in changes]


def update_changelog(
    project_path: Path,
    new_version: str,
    dry_run: bool = False,
) -> ChangelogOutcome:
    """Insert a new release heading under the [Unreleased] section of the changelog."""
    changelog = project_path / "CHANGELOG.md"
    if not changelog.exists():
        return CHANGELOG_MISSING

    content = changelog.read_text()

    # Already released: leave the file untouched so retried releases don't
    # insert a second heading for the same version.
    if re.search(rf'(?m)^##\s*\[?{re.escape(new_version)}\]?(?![\w.\-])', content):
        return CHANGELOG_ALREADY_RELEASED

    today = date.today().isoformat()

    # Match the [Unreleased] heading only (not the [Unreleased]: link reference
    # at the bottom of the file), and insert the new version heading after it.
    new_content = re.sub(
        r'(?m)^(##\s*\[Unreleased\].*)$',
        rf'\1\n\n## [{new_version}] - {today}',
        content,
        count=1,
    )

    if content == new_content:
        return CHANGELOG_NO_UNRELEASED

    if not dry_run:
        changelog.write_text(new_content)

    return CHANGELOG_UPDATED


def main():
    parser = argparse.ArgumentParser(description="Bump version in project files")
    parser.add_argument(
        "bump_type",
        nargs="?",
        metavar="major|minor|patch|X.Y.Z",
        help="major, minor, patch, or an explicit version like 1.2.3",
    )
    parser.add_argument(
        "--version", "-v",
        help="Set a specific version (e.g., 1.2.3)",
    )
    parser.add_argument(
        "--project", "-p",
        type=Path,
        default=Path("."),
        help="Project path (default: current directory)",
    )
    parser.add_argument(
        "--dry-run", "-n",
        action="store_true",
        help="Show what would be changed without making changes",
    )
    parser.add_argument(
        "--changelog",
        action="store_true",
        help="Also update CHANGELOG.md",
    )
    parser.add_argument(
        "--allow-downgrade",
        action="store_true",
        help="Permit setting a version lower than the current one",
    )

    args = parser.parse_args()
    project_path = args.project.resolve()

    spec = args.version or args.bump_type
    if not spec:
        parser.print_help()
        sys.exit(1)

    try:
        current = get_current_version(project_path)
        if current:
            parse_version(current)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if not current:
        print("Error: Could not find version in pyproject.toml")
        sys.exit(1)

    try:
        new_version = bump_version(current, spec)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    if parse_version(new_version) < parse_version(current) and not args.allow_downgrade:
        print(
            f"Error: {new_version} is lower than the current {current}. "
            "Pass --allow-downgrade to override."
        )
        sys.exit(1)

    print(f"Version: {current} -> {new_version}")

    if args.dry_run:
        print("\n[DRY RUN] Would update:")
    else:
        print("\nUpdating:")

    try:
        files = _targets(project_path)
        if args.changelog:
            files.append(project_path / "CHANGELOG.md")
        if any(not path.resolve().is_relative_to(project_path) for path in files):
            raise ValueError("Release files must stay within the project")
        with _rollback(files):
            updated = update_version(project_path, new_version, args.dry_run)
            if args.changelog:
                outcome = update_changelog(project_path, new_version, args.dry_run)
    except (ValueError, OSError, SyntaxError) as exc:
        print(f"Error: {exc}")
        sys.exit(1)
    for f in updated:
        print(f"  - {f}")

    if args.changelog:
        changelog = project_path / "CHANGELOG.md"
        if outcome == CHANGELOG_UPDATED:
            print(f"  - {changelog}")
        elif outcome == CHANGELOG_ALREADY_RELEASED:
            print(f"  - {changelog}: already has a {new_version} heading, left unchanged")
        elif outcome == CHANGELOG_MISSING:
            print(f"  ! Warning: no changelog entry written - {changelog} does not exist")
        else:
            print(
                f"  ! Warning: no changelog entry written - {changelog} has no "
                "'## [Unreleased]' heading to insert the release under"
            )

    if not updated:
        print("  No files updated")

    pyproject = project_path / "pyproject.toml"
    if new_version != current and str(pyproject) not in updated:
        print(
            f"Error: read version {current} from {pyproject} but could not rewrite it; "
            "no release instructions printed."
        )
        sys.exit(1)

    if args.dry_run:
        print("\n[DRY RUN] No changes made")
    else:
        print(f"\nVersion bumped to {new_version}")
        print("\nNext steps:")
        print("  Review the diff and stage only the release files. Verify the staged diff.")
        print(f'  git commit -m "Bump version to {new_version}"')
        print(f'  git tag -a v{new_version} -m "Release v{new_version}"')
        print(f"  git push origin refs/tags/v{new_version}")


if __name__ == "__main__":
    main()
