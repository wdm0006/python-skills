# /// script
# requires-python = ">=3.11"
# dependencies = ["Markdown>=3.7,<4", "nh3==0.3.8", "MarkupSafe>=3", "fastapi>=0.115,<1", "pydantic-settings>=2,<3", "mcp>=1.10,<2", "aiosqlite", "sqlalchemy[asyncio]>=2,<3"]
# ///
"""Run selected examples with real dependencies via uv run tests/smoke_examples.py."""
import asyncio
import re
import tempfile
import tomllib
from pathlib import Path

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

SKILLS = Path(__file__).resolve().parents[1] / "skills"
WEB = SKILLS / "python/web-app-architecture"


def example(path, marker, kind="python"):
    blocks = re.findall(r"^```" + kind + r"\n(.*?)^```$", path.read_text(), re.M | re.S)
    block, = [src for src in blocks if marker in src]
    return block


def load(path, marker):
    namespace = {"__name__": "smoke"}
    exec(compile(example(path, marker), str(path), "exec"), namespace)
    return namespace


async def main():
    render = load(SKILLS / "common/rendering-untrusted-content/SKILL.md", "import markdown, nh3")["_markdown"]
    link = render("[docs](https://example.org)")
    assert 'rel="noopener noreferrer"' in link and ">docs</a>" in link
    assert "text-align" in render("| a | b |\n| :--- | ---: |\n| a | b |")
    server = load(SKILLS / "python/mcp-servers/SKILL.md", "def read_config(")
    assert server["read_config"]("display") == {"data": {"theme": "system"}}
    assert "error" in server["read_config"]("/tmp/unlisted")

    client_ip = load(WEB / "AUTH.md", "def trusted_client_ip")["trusted_client_ip"]
    for headers, hops, expected in [
        ([], 1, "10.0.0.1"),
        ([b"bad"], 1, "10.0.0.1"),
        ([b"192.0.2.4"], 2, "10.0.0.1"),
        ([b"192.0.2.4", b"192.0.2.5"], 1, "10.0.0.1"),
        ([b"192.0.2.5, 192.0.2.4"], 1, "192.0.2.4"),
        ([b"192.0.2.5, 192.0.2.4, 10.0.0.2"], 2, "192.0.2.4"),
    ]:
        request = Request({"type": "http", "client": ("10.0.0.1", 80),
                           "headers": [(b"x-forwarded-for", h) for h in headers]})
        assert client_ip(request, trusted_proxy_hops=hops) == expected

    stack = WEB / "STACK.md"
    project = tomllib.loads(example(stack, "[project]", "toml"))["project"]
    assert project["version"] and any(s.startswith("aiosqlite") for s in project["dependencies"])
    settings = load(stack, "class Settings(")["Settings"]
    for kwargs in ({"environment": "prod"}, {"environment": "production", "secret_key": " "}):
        try:
            settings(_env_file=None, database_url="postgres://localhost/db", **kwargs)
        except ValueError:
            continue
        raise AssertionError(kwargs)
    with tempfile.TemporaryDirectory() as tmp:
        engine = create_async_engine(settings.model_fields["database_url"].default.replace("./local.db", f"{tmp}/local.db"))
        async with engine.connect() as conn:
            assert await conn.scalar(text("select 1")) == 1
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
