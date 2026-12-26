"""Opt-in smoke test. Requires uv and the Playwright Chromium browser."""
import json
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/common/playwright/scripts/frames.py"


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


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        check_riff(Path(directory))
        check_frames(Path(directory))
