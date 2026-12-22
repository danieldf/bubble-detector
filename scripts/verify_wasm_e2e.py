"""
Headless Chromium (Playwright) End-to-End Verification for Panel Pyodide WASM Dashboard.
=======================================================================================

Supports two modes:
  1. Local pre-deploy verification:  python scripts/verify_wasm_e2e.py --dir dist
  2. Live canary verification:       python scripts/verify_wasm_e2e.py --url https://danieldf.github.io/bubble-detector/

Enforces strict ZERO-error gating:
  - Aborts ALL requests to `pypi.org` (proves 0 runtime PyPI dependency resolution).
  - Fails immediately if `#wasm-fatal-error` appears or splash fails to dismiss.
  - Fails on ANY `pageerror`, `console.error`, or HTTP status >= 400 (incl. favicon.ico).
  - Verifies synthetic fallback banner is hidden, all 8 tabs exist, `.js-plotly-plot` renders
    with non-zero bounding box, and horizon switching (`Option 1` -> `Option 3`) succeeds.
"""

from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import threading
import time


EXPECTED_TABS = (
    "Macro Valuation",
    "Systemic Leverage",
    "Econometric Bubble",
    "Sentiment & Volatility",
    "Sector Health",
    "Macro Mahalanobis Distance",
    "Tech Exuberance Score",
    "Composite Summary Indicators",
)


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return


def _start_static_server(directory: Path) -> tuple[ThreadingHTTPServer, str]:
    handler = partial(_QuietHandler, directory=str(directory.resolve()))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}/"


def run_e2e(url: str, timeout_s: int = 180) -> int:
    from playwright.sync_api import sync_playwright

    page_errors: list[str] = []
    console_errors: list[str] = []
    http_errors: list[str] = []
    blocked_pypi: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # Physically prove ZERO runtime PyPI resolution
        def _block_pypi(route):
            blocked_pypi.append(route.request.url)
            route.abort()

        page.route("**/pypi.org/**", _block_pypi)

        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "console",
            lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
        )
        page.on(
            "response",
            lambda resp: http_errors.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None,
        )

        print(f"[E2E] Navigating to {url} (timeout={timeout_s}s, pypi.org ABORTED)...", flush=True)
        page.goto(url, wait_until="domcontentloaded", timeout=60_000)

        # Race splash dismissal against fatal error overlay
        deadline = time.monotonic() + timeout_s
        booted = False
        while time.monotonic() < deadline:
            fatal = page.query_selector("#wasm-fatal-error")
            if fatal is not None:
                fatal_txt = fatal.inner_text()
                print(f"[E2E FAIL] Fatal error overlay appeared:\n{fatal_txt}", file=sys.stderr)
                browser.close()
                return 1
            splash = page.query_selector("#wasm-splash-overlay")
            if splash is None:
                booted = True
                break
            page.wait_for_timeout(500)

        if not booted:
            status = page.query_selector("#boot-status")
            status_txt = status.inner_text() if status else "unknown"
            print(f"[E2E FAIL] Splash overlay did not dismiss within {timeout_s}s (last status: {status_txt})", file=sys.stderr)
            browser.close()
            return 1

        # Poll up to 10s after splash dismissal for Bokeh/Panel Shadow DOM & Plotly layout stabilization
        render_deadline = time.monotonic() + 10.0
        dom_snapshot = {"allText": "", "plots": [], "hasOption3": False}
        missing_tabs = list(EXPECTED_TABS)
        while True:
            dom_snapshot = page.evaluate(
                """() => {
                    const texts = [];
                    const plots = [];
                    const selects = [];
                    function walk(root) {
                        if (!root) return;
                        if (root.nodeType === Node.TEXT_NODE) {
                            const v = (root.nodeValue || '').trim();
                            if (v) texts.push(v);
                            return;
                        }
                        if (root.nodeType === Node.ELEMENT_NODE) {
                            if (root.tagName === 'SCRIPT' || root.tagName === 'STYLE' || root.hidden) return;
                            const st = window.getComputedStyle(root);
                            if (st && (st.display === 'none' || st.visibility === 'hidden')) return;
                            if (root.classList && root.classList.contains('js-plotly-plot')) {
                                const r = root.getBoundingClientRect();
                                plots.push({ w: r.width, h: r.height, traces: root.querySelectorAll('.trace').length });
                            }
                            if (root.tagName === 'SELECT') selects.push(root);
                            if (root.shadowRoot) walk(root.shadowRoot);
                        }
                        if (root.childNodes) {
                            for (const ch of root.childNodes) walk(ch);
                        }
                    }
                    walk(document.body);
                    return {
                        allText: texts.join(' \\n '),
                        plots,
                        hasOption3: selects.some(s => Array.from(s.options).some(o => o.text.includes('Option 3') || o.value === 'option_3')),
                    };
                }"""
            )
            missing_tabs = [t for t in EXPECTED_TABS if t not in dom_snapshot["allText"]]
            if (not missing_tabs and dom_snapshot["plots"]) or time.monotonic() >= render_deadline:
                break
            page.wait_for_timeout(500)

        all_text = dom_snapshot["allText"]
        # Assert synthetic fallback alert is NOT visible
        if "CRITICAL: Synthetic Fallback Data Engaged" in all_text:
            print("[E2E FAIL] Synthetic fallback data banner is active!", file=sys.stderr, flush=True)
            browser.close()
            return 1

        # Assert all 8 tab labels exist (piercing Shadow DOM)
        if missing_tabs:
            print(f"[E2E FAIL] Missing dashboard tabs: {missing_tabs}", file=sys.stderr, flush=True)
            print(f"[E2E DEBUG] Sample text len={len(all_text)} head={all_text[:400]!r}", file=sys.stderr, flush=True)
            browser.close()
            return 1

        # Assert rendered Plotly plot has non-zero bounding box & real traces
        plots = dom_snapshot["plots"]
        plot_count = len(plots)
        if plot_count == 0:
            print("[E2E FAIL] No .js-plotly-plot elements found (light + shadow DOM)!", file=sys.stderr, flush=True)
            browser.close()
            return 1
        visible_plots = [pl for pl in plots if pl["w"] > 100 and pl["h"] > 100 and pl["traces"] > 0]
        if not visible_plots:
            print(f"[E2E FAIL] None of {plot_count} .js-plotly-plot elements had non-zero dimensions with traces: {plots}", file=sys.stderr, flush=True)
            browser.close()
            return 1

        # Exercise horizon switch (Option 1 -> Option 3) piercing Shadow DOM
        switched = page.evaluate(
            """() => {
                let found = null;
                function walk(root) {
                    if (!root || found) return;
                    if (root.nodeType === Node.ELEMENT_NODE) {
                        if (root.tagName === 'SCRIPT' || root.tagName === 'STYLE' || root.hidden) return;
                        const st = window.getComputedStyle(root);
                        if (st && (st.display === 'none' || st.visibility === 'hidden')) return;
                        if (root.tagName === 'SELECT') {
                            const opt = Array.from(root.options).find(o => o.text.includes('Option 3') || o.value === 'option_3');
                            if (opt) {
                                root.value = opt.value;
                                root.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
                                found = opt.text;
                                return;
                            }
                        }
                        if (root.shadowRoot) walk(root.shadowRoot);
                    }
                    if (root.childNodes) {
                        for (const ch of root.childNodes) walk(ch);
                    }
                }
                walk(document.body);
                return found;
            }"""
        )
        if not switched:
            print("[E2E FAIL] Could not locate Option 3 select option (light + shadow DOM).", file=sys.stderr, flush=True)
            browser.close()
            return 1
        page.wait_for_timeout(1500)
        print(f"[E2E] Horizon switched cleanly to: {switched}", flush=True)

        browser.close()

    failures: list[str] = []
    if blocked_pypi:
        failures.append(f"Unexpected runtime pypi.org requests blocked: {blocked_pypi}")
    if page_errors:
        failures.append(f"Uncaught page errors ({len(page_errors)}): {page_errors}")
    if console_errors:
        failures.append(f"Console errors ({len(console_errors)}): {console_errors}")
    if http_errors:
        failures.append(f"HTTP >=400 responses ({len(http_errors)}): {http_errors}")

    if failures:
        for f in failures:
            print(f"[E2E FAIL] {f}", file=sys.stderr, flush=True)
        return 1

    print(f"[E2E PASS] {url} booted cleanly (plots={plot_count}, visible={len(visible_plots)}, 8/8 tabs, 0 PyPI calls, 0 console/page/HTTP errors)", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Playwright E2E verification for Market Bubble Detector WASM")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dir", type=Path, help="Local dist/ directory to serve over 127.0.0.1")
    group.add_argument("--url", type=str, help="Remote live URL to verify")
    parser.add_argument("--timeout", type=int, default=180, help="Max seconds to wait for Pyodide boot")
    args = parser.parse_args()

    if args.dir is not None:
        server, local_url = _start_static_server(args.dir)
        try:
            return run_e2e(local_url, timeout_s=args.timeout)
        finally:
            server.shutdown()
            server.server_close()
    return run_e2e(args.url, timeout_s=args.timeout)


if __name__ == "__main__":
    raise SystemExit(main())
