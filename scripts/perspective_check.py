"""Opens every page of a Perspective project in a browser and checks it renders without errors.

    uv run --no-project --with playwright==1.65.2 scripts/perspective_check.py <gateway URL> [--project project]

The pages are the project's own: page-config/config.json in projects/<project>/src. For each, it checks:

- the client connects to the gateway: its view renders, and Perspective's connection-lost banner is
  absent (8.3) or inactive (8.1);
- the page's view renders components;
- no component shows a quality overlay, which is how Perspective marks a binding that failed: an expression
  that doesn't evaluate, a tag that doesn't exist, a named query that errors;
- the page throws no JavaScript error.

A binding can show a quality overlay briefly while it first evaluates, so each page is polled until it has
been clean twice in a row, or --timeout passes. Screenshots of every page go to --screenshots, for CI to keep.

The browser is Playwright's Chromium (`playwright install chromium`), or CHROMIUM_PATH. A gateway behind a
private CA's certificate is reached with --ignore-https-errors: the e2e checks verify the ingress's TLS.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]

# Everything the browser runs in the page: the state of the client, its components and their quality overlays
PAGE_STATE = """() => {
  const banner = document.querySelector('.connection-lost-banner');
  const components = document.querySelectorAll('[data-component]');
  const bad = [...document.querySelectorAll('.ia_qualityOverlay')].map((overlay) => {
    const component = overlay.closest('[data-component]');
    const severity = [...overlay.classList].find((c) => c.startsWith('ia_qualityOverlay--')) || 'ia_qualityOverlay';
    return {
      component: component ? component.getAttribute('data-component') : '(unknown)',
      severity: severity.replace('ia_qualityOverlay--', ''),
      text: (component || overlay).innerText.replace(/\\s+/g, ' ').trim().slice(0, 80),
    };
  });
  return {
    // 8.1 keeps the banner in the page, marked inactive while connected; 8.3 adds it only when the connection drops
    connected: !banner || banner.classList.contains('banner-inactive'),
    components: components.length,
    bad,
    title: document.title,
  };
}"""


@dataclass
class Result:
    path: str
    title: str = ""
    components: int = 0
    problems: list[str] = field(default_factory=list)


def pages(project: str) -> list[str]:
    config = ROOT / "projects" / project / "src/com.inductiveautomation.perspective/page-config/config.json"
    return sorted(json.loads(config.read_text())["pages"])


def check_page(page: Page, url: str, path: str, timeout: float, screenshots: Path | None) -> Result:
    result = Result(path)
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url, wait_until="domcontentloaded")

    deadline = time.monotonic() + timeout
    clean = 0
    state: dict = {}
    while time.monotonic() < deadline:
        page.wait_for_timeout(1000)
        state = page.evaluate(PAGE_STATE)
        clean = clean + 1 if state["connected"] and state["components"] and not state["bad"] else 0
        if clean >= 2:
            break

    result.title, result.components = state.get("title", ""), state.get("components", 0)
    if not state.get("connected"):
        result.problems.append("the client isn't connected to the gateway")
    if not state.get("components"):
        result.problems.append("no components rendered")
    result.problems += [
        f"{b['component']} shows a {b['severity']} quality overlay: {b['text']!r}" for b in state.get("bad", [])
    ]
    result.problems += [f"JavaScript error: {error}" for error in errors]

    if screenshots:
        name = path.strip("/").replace("/", "-") or "index"
        page.screenshot(path=str(screenshots / f"{name}.png"), full_page=True)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("gateway", help="the gateway's URL, e.g. https://ignition.example.com or http://localhost:8088")
    parser.add_argument("--project", default="project", help="the Perspective project (default: project)")
    parser.add_argument("--timeout", type=float, default=60, help="seconds to wait for each page (default: 60)")
    parser.add_argument("--screenshots", type=Path, help="a folder for a screenshot of each page")
    parser.add_argument(
        "--ignore-https-errors", action="store_true", help="accept a certificate the system doesn't trust"
    )
    args = parser.parse_args()

    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    base = f"{args.gateway.rstrip('/')}/data/perspective/client/{args.project}"

    results: list[Result] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        context = browser.new_context(
            viewport={"width": 1440, "height": 900}, ignore_https_errors=args.ignore_https_errors
        )
        for path in pages(args.project):
            page = context.new_page()
            try:
                results.append(check_page(page, base + path, path, args.timeout, args.screenshots))
            except PlaywrightError as error:  # a page that can't load is a failed check, not a crashed run
                results.append(Result(path, problems=[f"didn't load: {error}"]))
            finally:
                page.close()
        browser.close()

    failed = [r for r in results if r.problems]
    for r in results:
        status = "FAIL" if r.problems else "ok"
        print(f"{status:4}  {r.path:12}  {r.title or '-':12}  {r.components} components")
        for problem in r.problems:
            print(f"      - {problem}")
    print(f"{len(results) - len(failed)} of {len(results)} pages of {args.project!r} rendered without errors")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
