"""Opt-in smoke test. Requires uv and the Playwright Chromium browser."""
import json
import sys
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/common/playwright/scripts/frames.py"
MATERIALIZE = ROOT / "evals/fixtures/materialize.py"


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"""<!doctype html><style>
        body { background:#142549; color:white }
        #dot { width:40px; height:40px; background:#f80; border-radius:50%;
               animation:travel 40s linear both }
        @keyframes travel { to { transform:translateX(60vw) } }
        @media (prefers-reduced-motion:reduce) { #dot { animation:none } }
        </style><h1>Arrival</h1><div id="dot"></div>""")


def check_frames(tmp):
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            out = tmp / "frames"
            url = f"http://127.0.0.1:{server.server_port}/"
            cmd = ["uv", "run", str(SCRIPT), url, "--out", str(out),
                   "--ready", "h1", "--motion", "#dot"]
            subprocess.run(cmd, check=True, timeout=120)
            rows = json.loads((out / "frames.json").read_text())
            assert len(rows) == 4
            for row in rows:
                frames = {(out / name).read_bytes() for name in row["images"]}
                assert len(frames) == (1 if row["motion"] == "reduce" else 3)
        finally:
            server.shutdown()
            thread.join()


def check_riff(tmp):
    original = tmp / "draft.md"
    edited = tmp / "edited.md"
    original.write_text("Roughly 12% of trial accounts exported a report in May.\n")
    edited.write_text("Roughly 17% of trial accounts exported a report in May.\n")
    cmd = ["uvx", "--from", "riff-lint==0.3.0", "riff"]
    for flags, code in [
        ([str(original), "--no-jev", "--no-classify"], 0),
        (["--compare", str(original), str(original)], 0),
        (["--compare", str(original), str(edited)], 1),
    ]:
        run = subprocess.run(cmd + flags + ["--format", "json"], cwd=tmp,
                             capture_output=True, text=True, timeout=90)
        assert run.returncode == code, (run.stdout, run.stderr)
        json.loads(run.stdout)


def check_trial_inputs(tmp):
    for fixture in ("launch-draft", "escape-focus", "overnight-arrival"):
        subprocess.run([sys.executable, str(MATERIALIZE), fixture, tmp / fixture], check=True)

    draft = tmp / "launch-draft/draft.md"
    before = draft.read_bytes()
    result = subprocess.run(
        ["uvx", "--from", "riff-lint==0.3.0", "riff", draft.name,
         "--no-jev", "--no-classify", "--format", "json"],
        cwd=draft.parent, capture_output=True, text=True, timeout=90,
    )
    assert result.returncode == 1, (result.stdout, result.stderr)
    findings = json.loads(result.stdout)[0]["findings"]
    assert any(f["code"] == "CLR001" and f["line"] == 3 for f in findings)
    assert draft.read_bytes() == before

    subprocess.run(["uv", "run", "--no-project", "--with", "playwright==1.66.1",
                    "python", "-c", BROWSER_CHECK], cwd=tmp, check=True, timeout=120)


BROWSER_CHECK = """
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.goto(Path("escape-focus/index.html").resolve().as_uri())
    account = page.get_by_role("button", name="Account")
    menu = page.locator("nav")
    page.keyboard.press("Tab")
    expect(account).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.get_by_role("link", name="Profile")).to_be_focused()
    expect(account).to_have_attribute("aria-expanded", "true")
    page.keyboard.press("Escape")
    expect(menu).to_be_hidden()
    expect(account).to_have_attribute("aria-expanded", "false")
    # Deliberate defect in the starting page. Focus is lost on dismissal.
    expect(page.locator("body")).to_be_focused()

    page.goto(Path("overnight-arrival/index.html").resolve().as_uri())
    page.get_by_role("link", name="Check seats").click()
    assert page.url.endswith("#seats")
    expect(page.locator("#seats")).to_contain_text("$48 per person")
    browser.close()
"""


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        check_trial_inputs(Path(directory))
        check_riff(Path(directory))
        check_frames(Path(directory))
