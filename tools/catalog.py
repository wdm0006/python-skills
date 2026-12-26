"""Regenerate README installation and membership from marketplace.json."""
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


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
    return manifest["name"], plugins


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
    market, plugins = inventory()
    commands, members = [], []
    for name in sorted(plugins, key=lambda n: (n != "python-library-foundations", n)):
        commands.append(f"/plugin install {name}@{market}")
        skills = " + ".join(f"`{s}`" for s in plugins[name])
        members.append(f"- **{name}** — {skills}.")
    original = README.read_text()
    content = original
    for key, lines in [("install", ["```", *commands, "```"]), ("bundles", members)]:
        start, end = f"<!-- {key} -->", f"<!-- /{key} -->"
        if content.count(start) != 1 or content.count(end) != 1:
            raise ValueError(f"Missing or duplicate {key} section")
        left, rest = content.split(start)
        _, right = rest.split(end)
        content = left + "\n".join([start, *lines, end]) + right
    if original != content:
        if args.check:
            raise SystemExit("Catalog drift: run python tools/catalog.py")
        README.write_text(content)
    if args.install:
        install_check(market, plugins)


if __name__ == "__main__":
    main()
