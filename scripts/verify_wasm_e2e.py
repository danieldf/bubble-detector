"""
Headless Chromium (Playwright) End-to-End Verification for Panel Pyodide WASM Dashboard.
=======================================================================================

Supports two modes:
  1. Local pre-deploy verification:  python scripts/verify_wasm_e2e.py --dir dist
  2. Live canary verification:       python scripts/verify_wasm_e2e.py --url https://danieldf.github.io/bubble-detector/

Enforces strict ZERO-error gating AND per-tab plot geometry verification:
  - Aborts ALL requests to `pypi.org` (proves 0 runtime PyPI dependency resolution).
  - Fails immediately if `#wasm-fatal-error` appears or splash fails to dismiss.
  - Fails on ANY `pageerror`, `console.error`, or HTTP status >= 400 (incl. favicon.ico).
  - Verifies synthetic fallback banner is hidden, all 8 tabs exist, and rendered Plotly heights
    match calibrated envelopes (no 4.28x vertical distortion from Tab 8!):
      * Tab 1 (Macro Valuation):             [460, 620] px
      * Tab 6 (Macro Mahalanobis Distance):  [460, 620] px
      * Tab 7 (Tech Exuberance Score):       [760, 960] px
      * Tab 8.1 / 8.2 / 8.3 sub-tabs:        [700, 1060] px each
  - Verifies Option 1 -> Option 3 horizon switching succeeds cleanly.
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

EXPECTED_TAB8_SUBTABS = (
    ("8.1 Composite Summary", 700, 900),
    ("8.2 S&P 500 Regime Bands", 840, 1040),
    ("8.3 20-Year 8-Dislocation", 880, 1080),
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


def _snapshot_visible_dom(page) -> dict:
    return page.evaluate(
        """() => {
            const texts = [];
            const plots = [];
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
                    if (root.shadowRoot) walk(root.shadowRoot);
                }
                if (root.childNodes) {
                    for (const ch of root.childNodes) walk(ch);
                }
            }
            walk(document.body);
            return { allText: texts.join(' \\n '), plots };
        }"""
    )


def _click_tab_by_substring(page, label_substr: str) -> bool:
    return page.evaluate(
        """(target) => {
            let clicked = false;
            function walk(root) {
                if (!root || clicked) return;
                if (root.nodeType === Node.ELEMENT_NODE) {
                    if (root.tagName === 'SCRIPT' || root.tagName === 'STYLE' || root.hidden) return;
                    const st = window.getComputedStyle(root);
                    if (st && (st.display === 'none' || st.visibility === 'hidden')) return;
                    if (root.classList && (root.classList.contains('bk-tab') || root.getAttribute('role') === 'tab')) {
                        const txt = (root.textContent || '').trim();
                        if (txt.includes(target)) {
                            root.click();
                            clicked = true;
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
            return clicked;
        }""",
        label_substr,
    )


def _assert_visible_plot_height(page, label: str, min_h: int, max_h: int, timeout_s: float = 12.0) -> dict | None:
    deadline = time.monotonic() + timeout_s
    last_plots: list[dict] = []
    while time.monotonic() < deadline:
        snap = _snapshot_visible_dom(page)
        last_plots = snap["plots"]
        matched = [pl for pl in last_plots if pl["w"] > 100 and min_h <= pl["h"] <= max_h and pl["traces"] > 0]
        if matched:
            return matched[0]
        page.wait_for_timeout(400)
    print(f"[E2E FAIL] {label}: expected plot height in [{min_h}, {max_h}] px with traces>0, got {last_plots}", file=sys.stderr, flush=True)
    return None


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
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("response", lambda resp: http_errors.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None)

        print(f"[E2E] Navigating to {url} (timeout={timeout_s}s, viewport=1440x900, pypi.org ABORTED)...", flush=True)
        page.goto(url, wait_until="domcontentloaded", timeout=60_000)

        deadline = time.monotonic() + timeout_s
        booted = False
        while time.monotonic() < deadline:
            fatal = page.query_selector("#wasm-fatal-error")
            if fatal is not None:
                print(f"[E2E FAIL] Fatal error overlay appeared:\n{fatal.inner_text()}", file=sys.stderr, flush=True)
                browser.close()
                return 1
            if page.query_selector("#wasm-splash-overlay") is None:
                booted = True
                break
            page.wait_for_timeout(500)

        if not booted:
            status = page.query_selector("#boot-status")
            print(f"[E2E FAIL] Splash overlay did not dismiss within {timeout_s}s (last status: {status.inner_text() if status else 'unknown'})", file=sys.stderr, flush=True)
            browser.close()
            return 1

        # Poll up to 12s after splash dismissal for tabs + Tab 1 plot
        render_deadline = time.monotonic() + 12.0
        missing_tabs = list(EXPECTED_TABS)
        snap = {"allText": "", "plots": []}
        while True:
            snap = _snapshot_visible_dom(page)
            missing_tabs = [t for t in EXPECTED_TABS if t not in snap["allText"]]
            if (not missing_tabs and snap["plots"]) or time.monotonic() >= render_deadline:
                break
            page.wait_for_timeout(400)

        if "CRITICAL: Synthetic Fallback Data Engaged" in snap["allText"]:
            print("[E2E FAIL] Synthetic fallback data banner is active!", file=sys.stderr, flush=True)
            browser.close()
            return 1
        if missing_tabs:
            print(f"[E2E FAIL] Missing dashboard tabs: {missing_tabs}", file=sys.stderr, flush=True)
            browser.close()
            return 1

        # 1. Verify Tab 1 (Macro Valuation) height is NOT vertically distorted!
        p1 = _assert_visible_plot_height(page, "Tab 1 (Macro Valuation)", 460, 620)
        if p1 is None:
            browser.close()
            return 1
        print(f"[E2E] Tab 1 plot OK: {p1['w']:.0f}x{p1['h']:.0f} px ({p1['traces']} traces)", flush=True)

        # 2. Verify Tab 6 (Macro Mahalanobis Distance) & Tab 7 (Tech Exuberance Score)
        for tab_lbl, lo, hi in [
            ("Macro Mahalanobis Distance", 460, 620),
            ("Tech Exuberance Score", 760, 960),
        ]:
            if not _click_tab_by_substring(page, tab_lbl):
                print(f"[E2E FAIL] Could not click tab '{tab_lbl}'", file=sys.stderr, flush=True)
                browser.close()
                return 1
            pl = _assert_visible_plot_height(page, tab_lbl, lo, hi)
            if pl is None:
                browser.close()
                return 1
            print(f"[E2E] {tab_lbl} plot OK: {pl['w']:.0f}x{pl['h']:.0f} px ({pl['traces']} traces)", flush=True)

        # 3. Verify Tab 8 (Composite Summary Indicators) & all 3 nested sub-tabs
        if not _click_tab_by_substring(page, "Composite Summary Indicators"):
            print("[E2E FAIL] Could not click Tab 8", file=sys.stderr, flush=True)
            browser.close()
            return 1
        page.wait_for_timeout(800)
        for sub_lbl, lo, hi in EXPECTED_TAB8_SUBTABS:
            if not _click_tab_by_substring(page, sub_lbl):
                print(f"[E2E FAIL] Could not click nested sub-tab '{sub_lbl}'", file=sys.stderr, flush=True)
                browser.close()
                return 1
            pl = _assert_visible_plot_height(page, sub_lbl, lo, hi)
            if pl is None:
                browser.close()
                return 1
            print(f"[E2E] {sub_lbl} plot OK: {pl['w']:.0f}x{pl['h']:.0f} px ({pl['traces']} traces)", flush=True)

        # 4. Return to Tab 1 and exercise horizon switch (Option 1 -> Option 3)
        _click_tab_by_substring(page, "Macro Valuation")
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
            print("[E2E FAIL] Could not locate Option 3 select option.", file=sys.stderr, flush=True)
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

    print(f"[E2E PASS] {url} booted cleanly (8/8 tabs, 3/3 Tab 8 sub-tabs, exact heights OK, 0 PyPI calls, 0 console/page/HTTP errors)", flush=True)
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
