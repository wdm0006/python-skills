"""Generate the README, bundle commands, catalog and skills.sh directory metadata."""
import argparse
import json
import os
import re
import shlex
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
CATALOG = ROOT / "CATALOG.md"


def inventory():
    manifest = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    skills = {}
    for path in (ROOT / "skills").glob("*/*/SKILL.md"):
        name = re.search(r"^name: (\S+)$", path.read_text(), re.M)[1]
        skills["./" + path.parent.relative_to(ROOT).as_posix()] = name
    plugins = {}
    seen = set()
    for plugin in manifest["plugins"]:
        name, paths = plugin["name"], plugin["skills"]
        if name in plugins or len(paths) != len(set(paths)) or not paths:
            raise ValueError(f"Duplicate or empty bundle membership: {name}")
        plugins[name] = [skills[path] for path in paths]
        seen.update(paths)
    if seen != skills.keys():
        raise ValueError(f"Unpublished skills: {skills.keys() - seen}")
    if len(set(skills.values())) != len(skills):
        raise ValueError("Duplicate published skill name")
    return manifest["name"], plugins, skills


def directory_config(skills):
    """Group published names once, even when they belong to several bundles."""
    groups = {title: [] for title in (
        "Python development", "Data and machine learning", "Design, writing and browser QA",
        "Databases and operations", "Go, JavaScript, Rust, Scala and Swift", "Engineering workflows",
    )}
    for path, name in sorted(skills.items(), key=lambda item: item[1]):
        language, folder = Path(path).parts[-2:]
        if folder in {"building-sklearn-pipelines", "derived-metrics", "designing-data-visualizations",
                      "text-normalization", "threshold-calibration"}:
            title = "Data and machine learning"
        elif folder in {"accessible-interfaces", "agent-qa-testing", "cinematic-ui", "interaction-states",
                        "marketing-pages", "playwright", "riff", "ui-design", "writing-technical-guides"}:
            title = "Design, writing and browser QA"
        elif folder in {"app-config", "diagnosing-production-incidents", "migrating-postgresql", "sync-jobs"}:
            title = "Databases and operations"
        elif language == "python":
            title = "Python development"
        elif language == "common":
            title = "Engineering workflows"
        else:
            title = "Go, JavaScript, Rust, Scala and Swift"
        groups[title].append(name)
    return {
        "$schema": "https://skills.sh/schemas/skills.sh.schema.json",
        "notGrouped": "bottom",
        "groupings": [{"title": title, "skills": names} for title, names in groups.items() if names],
    }


def bundle_guide(plugins):
    """Publish copyable commands without introducing a second package registry."""
    lines = [
        "# Install a Dev Skills bundle",
        "",
        "From your project root, choose a bundle and copy one command for your agent.",
        "Each command installs individual skills using Node.js and the [skills CLI](https://github.com/vercel-labs/skills).",
        "For Claude Code use the [marketplace commands](README.md#plugin-bundles).",
        "See [choosing, updating and removing skills](CATALOG.md#choose-a-bundle).",
        "",
    ]
    names = sorted(plugins)
    lines.extend(f"- [{name}](#{name}) ({len(plugins[name])})" for name in names)
    for name in names:
        lines.extend(["", f"## {name}", ""])
        for label, agent in (("Codex", "codex"), ("Cursor", "cursor"), ("GitHub Copilot", "github-copilot")):
            command = ["npx", "skills@1.12.2", "add", "wdm0006/dev-skills",
                       "-a", agent, "--skill", *plugins[name]]
            lines.extend([f"<details><summary>{label}</summary>", "", "```bash",
                          shlex.join(command), "```", "", "</details>", ""])
    return "\n".join(lines)


def install_check(market, plugins):
    with tempfile.TemporaryDirectory() as config:
        def claude(*args):
            return subprocess.check_output(
                ["claude", "plugin", *args], text=True, cwd=ROOT, timeout=90,
                env={**os.environ, "CLAUDE_CONFIG_DIR": config},
            )

        claude("validate", "--strict", ".")
        claude("marketplace", "add", str(ROOT))
        for name, expected in plugins.items():
            plugin = f"{name}@{market}"
            claude("install", plugin)
            details = claude("details", plugin)
            match = re.search(r"Skills \((\d+)\) +(.*)", details)
            if not match or sorted(match[2].split(", ")) != sorted(expected):
                raise ValueError(f"Unexpected inventory for {plugin}: {details}")
        print(f"Verified {len(plugins)} installed bundles")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--install", action="store_true", help="Check local installs in a temporary Claude config")
    args = parser.parse_args()
    market, plugins, inventory_names = inventory()
    commands, members = [], []
    for name in sorted(plugins, key=lambda n: (n != "python-library-foundations", n)):
        commands.append(f"/plugin install {name}@{market}")
        skills = " + ".join(f"`{s}`" for s in plugins[name])
        members.append(f"- **{name}** — {skills}.")
    count = len({skill for names in plugins.values() for skill in names})
    overview = (f"**[Browse {count} skills](CATALOG.md#available-skills)** · "
                f"[Compare {len(plugins)} Claude Code bundles](CATALOG.md#plugin-bundles) · "
                "[Quick start](#quick-start) · [MIT license](LICENSE)")
    for page, sections in (
        (README, [("overview", [overview]), ("install", ["```", *commands, "```"])]),
        (CATALOG, [("bundles", members)]),
    ):
        original = content = page.read_text()
        for key, lines in sections:
            start, end = f"<!-- {key} -->", f"<!-- /{key} -->"
            if content.count(start) != 1 or content.count(end) != 1:
                raise ValueError(f"Missing or duplicate {key} section in {page.name}")
            left, rest = content.split(start)
            _, right = rest.split(end)
            content = left + "\n".join([start, *lines, end]) + right
        if original != content:
            if args.check:
                raise SystemExit(f"Catalog drift in {page.name}: run python tools/catalog.py")
            page.write_text(content)
    for filename, expected in (
        ("BUNDLES.md", bundle_guide(plugins)),
        ("skills.sh.json", json.dumps(directory_config(inventory_names), indent=2) + "\n"),
    ):
        page = ROOT / filename
        if not page.exists() or page.read_text() != expected:
            if args.check:
                raise SystemExit(f"Catalog drift in {filename}: run python tools/catalog.py")
            page.write_text(expected)
    if args.install:
        install_check(market, plugins)


if __name__ == "__main__":
    main()
