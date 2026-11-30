"""Print the document title of a Perspective page once its client has connected.

    uv run --no-project --with playwright==1.65.2 scripts/page_title.py <url> [--ignore-https-errors]

Perspective sets the title from the project's page configuration, so it says which version of a
project the gateway behind the URL is serving. Prints nothing, and exits 1, if no title came in time.
"""

from __future__ import annotations

import argparse
import os
import sys

from playwright.sync_api import sync_playwright


def main() -> int:
    """Open the page and print its title."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url")
    parser.add_argument("--ignore-https-errors", action="store_true")
    parser.add_argument("--timeout", type=float, default=30, help="seconds to wait for a title")
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        page = browser.new_page(ignore_https_errors=args.ignore_https_errors)
        try:
            page.goto(args.url, timeout=args.timeout * 1000)
            # the project's title shows first; the page's follows once its view has rendered components
            page.wait_for_function(
                "document.querySelectorAll('[data-component]').length > 0 && document.title.length > 0",
                timeout=args.timeout * 1000,
            )
            page.wait_for_timeout(1000)
            print(page.title())
        except Exception as error:  # noqa: BLE001 - any failure is "no title", for the caller to retry
            print(f"no title: {error}".splitlines()[0], file=sys.stderr)
            return 1
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
