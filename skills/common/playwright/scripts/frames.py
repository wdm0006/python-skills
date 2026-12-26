# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright==1.66.1"]
# ///
"""Capture repeatable first-view frames of a trusted loopback site."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit


def origin(url):
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or u.hostname not in ("127.0.0.1", "::1", "localhost"):
        raise ValueError("expected a loopback HTTP(S) URL")
    if u.username is not None or u.password is not None:
        raise ValueError("credentials in URLs are unsupported")
    return u.scheme, u.hostname, u.port or (443 if u.scheme == "https" else 80)


def capture(browser, args, width, height, reduced):
    allowed = origin(args.url)
    mode = "reduce" if reduced else "no-preference"
    context = browser.new_context(
        viewport={"width": width, "height": height}, device_scale_factor=1,
        reduced_motion=mode, locale="en-US", timezone_id="UTC", service_workers="block",
    )
    record = {"width": width, "height": height, "motion": mode, "images": [],
              "blocked": 0, "page_errors": 0, "http_errors": 0}

    def intercept(route):
        try:
            if origin(route.request.url) == allowed:
                return route.continue_()
        except ValueError:
            pass
        record["blocked"] += 1
        route.abort()

    def count(key):
        record[key] += 1

    try:
        context.route("**/*", intercept)
        page = context.new_page()
        page.set_default_timeout(10000)
        page.on("pageerror", lambda _: count("page_errors"))
        page.on("response", lambda r: count("http_errors") if r.status >= 400 else None)
        response = page.goto(args.url, wait_until="domcontentloaded")
        if not response or not response.ok or origin(page.url) != allowed:
            raise RuntimeError("page did not load successfully on the expected origin")
        page.locator(args.ready).wait_for(state="visible")
        page.wait_for_function("document.fonts.status === 'loaded' && [...document.images].every(i => i.loading === 'lazy' || i.complete)")
        record["broken_images"] = page.evaluate(
            "[...document.images].filter(i => i.complete && i.currentSrc && !i.naturalWidth).length"
        )
        record["overflow_px"] = page.evaluate("Math.max(0, document.documentElement.scrollWidth - innerWidth)")
        samples = [0, 50, 100] if args.motion and not reduced else [None]
        for sample in samples:
            if sample is not None:
                page.locator(args.motion).evaluate("""async (element, percent) => {
                    const animations = element.getAnimations();
                    if (animations.length !== 1) throw Error('Expected one active animation');
                    const animation = animations[0];
                    const end = animation.effect.getComputedTiming().endTime;
                    if (!Number.isFinite(end) || end <= 0) throw Error('Expected a finite duration');
                    animation.pause();
                    animation.currentTime = end * percent / 100;
                    await new Promise(resolve => requestAnimationFrame(() => resolve()));
                }""", sample)
            name = f"{width}-{mode}-{sample if sample is not None else 'ready'}.png"
            page.screenshot(path=args.out / name, caret="hide")
            record["images"].append(name)
        return record
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ready", required=True, help="unique visible CSS readiness signal")
    parser.add_argument("--motion", help="optional animated element selector")
    args = parser.parse_args()
    try:
        origin(args.url)
    except ValueError as exc:
        parser.error(str(exc))
    from playwright.sync_api import sync_playwright

    args.out.mkdir(mode=0o700, exist_ok=False)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            records = [capture(browser, args, w, h, reduced)
                       for w, h in [(390, 844), (1440, 900)] for reduced in (False, True)]
        finally:
            browser.close()
    report = args.out / "frames.json"
    report.write_text(json.dumps(records, indent=2) + "\n")
    print(report)
    for row in records:
        if any(row[key] for key in ("blocked", "page_errors", "http_errors", "broken_images", "overflow_px")):
            raise SystemExit("Review capture diagnostics before accepting these frames")


if __name__ == "__main__":
    main()
