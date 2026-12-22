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
    ("8.3 20-Year 8-Dislocation", 920, 1120),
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


def _assert_visible_plot_height(
    page, label: str, min_h: int, max_h: int, min_w: int = 900, timeout_s: float = 12.0
) -> dict | None:
    deadline = time.monotonic() + timeout_s
    last_plots: list[dict] = []
    while time.monotonic() < deadline:
        snap = _snapshot_visible_dom(page)
        last_plots = snap["plots"]
        matched = [pl for pl in last_plots if pl["w"] >= min_w and min_h <= pl["h"] <= max_h and pl["traces"] > 0]
        if matched:
            return matched[0]
        page.wait_for_timeout(400)
    print(
        f"[E2E FAIL] {label}: expected plot width>={min_w} and height in [{min_h}, {max_h}] px with traces>0, got {last_plots}",
        file=sys.stderr,
        flush=True,
    )
    return None


def _check_tabs_host_height(page, max_h: int = 640) -> dict:
    return page.evaluate(
        """(limit) => {
            let result = { found: false, height: -1, width: -1, ok: false };
            function walk(root) {
                if (!root || result.found) return;
                if (root.nodeType === Node.ELEMENT_NODE) {
                    if (root.tagName === 'SCRIPT' || root.tagName === 'STYLE' || root.hidden) return;
                    const sr = root.shadowRoot;
                    if (sr && sr.querySelector('.bk-headers-wrapper')) {
                        const tabTexts = Array.from(sr.querySelectorAll('.bk-tab')).map(t => (t.textContent || '').trim());
                        if (tabTexts.some(t => t.includes('Macro Valuation'))) {
                            const r = root.getBoundingClientRect();
                            result = { found: true, height: r.height, width: r.width, ok: r.height > 0 && r.height <= limit };
                            return;
                        }
                    }
                    if (sr) walk(sr);
                }
                if (root.childNodes) {
                    for (const ch of root.childNodes) walk(ch);
                }
            }
            walk(document.body);
            return result;
        }""",
        max_h,
    )


def _check_kpi_overflow(page) -> dict:
    return page.evaluate(
        """() => {
            const LABELS = [
                'Mahalanobis Distance (DM)',
                '1-Year Distance Rank',
                'Dynamic Equity Allocation',
                'Primary Anomaly Driver',
            ];
            function isHidden(el) {
                if (!el || el.nodeType !== Node.ELEMENT_NODE) return false;
                if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE' || el.hidden) return true;
                const st = window.getComputedStyle(el);
                return Boolean(st && (st.display === 'none' || st.visibility === 'hidden'));
            }
            function deepText(node) {
                if (!node) return '';
                if (node.nodeType === Node.TEXT_NODE) return node.nodeValue || '';
                if (node.nodeType === Node.ELEMENT_NODE && isHidden(node)) return '';
                let out = '';
                if (node.shadowRoot) {
                    out += ' ' + deepText(node.shadowRoot);
                }
                if (node.childNodes) {
                    for (const ch of node.childNodes) out += ' ' + deepText(ch);
                }
                return out.replace(/\\s+/g, ' ').trim();
            }
            function directChildren(el) {
                const kids = [];
                if (el.shadowRoot) {
                    for (const ch of el.shadowRoot.children) if (!isHidden(ch)) kids.push(ch);
                }
                if (el.children) {
                    for (const ch of el.children) if (!isHidden(ch)) kids.push(ch);
                }
                return kids;
            }
            function walkAll(root, fn) {
                if (!root) return;
                if (root.nodeType === Node.ELEMENT_NODE) {
                    if (isHidden(root)) return;
                    fn(root);
                    if (root.shadowRoot) walkAll(root.shadowRoot, fn);
                }
                if (root.childNodes) {
                    for (const ch of root.childNodes) walkAll(ch, fn);
                }
            }
            function hasAllLabels(txt) {
                return LABELS.every(l => txt.includes(l));
            }
            function labelCount(txt) {
                return LABELS.filter(l => txt.includes(l)).length;
            }

            // Locate minimal container (preferring .bk-Row) containing all 4 KPI labels via Shadow-DOM-piercing text
            const candidates = [];
            walkAll(document.body, (el) => {
                const txt = deepText(el);
                if (!hasAllLabels(txt)) return;
                const childOwnsAll = directChildren(el).some(ch => hasAllLabels(deepText(ch)));
                if (!childOwnsAll) {
                    candidates.push(el);
                }
            });
            const rowEl = candidates.find(el => el.classList && el.classList.contains('bk-Row')) || candidates[0] || null;
            if (!rowEl) {
                return {
                    foundRow: false,
                    cardCount: 0,
                    singleRow: false,
                    driverValue: '',
                    driverClean: false,
                    issues: ['KPI row container not found across Shadow DOM'],
                };
            }

            // Find the 4 minimal card elements inside rowEl (one per KPI label)
            const cardBoxes = [];
            const cardEls = [];
            for (const lbl of LABELS) {
                let hit = null;
                walkAll(rowEl, (el) => {
                    if (el === rowEl) return;
                    const txt = deepText(el);
                    if (!txt.includes(lbl) || labelCount(txt) !== 1) return;
                    const childAlsoOwns = directChildren(el).some(ch => {
                        const ct = deepText(ch);
                        return ct.includes(lbl) && labelCount(ct) === 1;
                    });
                    if (!childAlsoOwns && !hit) {
                        const r = el.getBoundingClientRect();
                        if (r.width > 80 && r.height > 30) {
                            hit = el;
                        }
                    }
                });
                if (!hit) {
                    // Fallback: highest element containing only this label
                    const singles = [];
                    walkAll(rowEl, (el) => {
                        if (el === rowEl) return;
                        const txt = deepText(el);
                        if (txt.includes(lbl) && labelCount(txt) === 1) {
                            const r = el.getBoundingClientRect();
                            if (r.width > 80 && r.height > 30) singles.push({ el, area: r.width * r.height });
                        }
                    });
                    singles.sort((a, b) => b.area - a.area);
                    if (singles.length > 0) hit = singles[0].el;
                }
                if (hit) {
                    const r = hit.getBoundingClientRect();
                    cardEls.push(hit);
                    cardBoxes.push({ label: lbl, left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height, text: deepText(hit) });
                }
            }

            const issues = [];
            if (document.documentElement.scrollWidth > window.innerWidth + 2) {
                issues.push(`document horizontal overflow: scrollWidth=${document.documentElement.scrollWidth} > innerWidth=${window.innerWidth}`);
            }
            const checkOverflow = (el, tag) => {
                if (el.clientWidth > 0 && el.scrollWidth > el.clientWidth + 2) {
                    issues.push(`${tag}: scrollWidth=${el.scrollWidth} > clientWidth=${el.clientWidth}`);
                }
            };
            checkOverflow(rowEl, 'kpi_row');
            for (let i = 0; i < cardEls.length; i++) {
                const c = cardEls[i];
                const tag = `kpi_card[${cardBoxes[i].label}]`;
                checkOverflow(c, tag);
                walkAll(c, (desc) => checkOverflow(desc, `${tag}/${desc.tagName.toLowerCase()}`));
            }

            const sorted = [...cardBoxes].sort((a, b) => a.left - b.left);
            let singleRow = cardBoxes.length === 4;
            if (singleRow) {
                const tops = cardBoxes.map(b => b.top);
                if (Math.max(...tops) - Math.min(...tops) > 8) {
                    singleRow = false;
                    issues.push(`KPI cards wrapped vertically: tops=${tops.map(v => v.toFixed(1)).join(',')}`);
                }
                for (const b of cardBoxes) {
                    if (b.width <= 120 || b.height <= 40) {
                        singleRow = false;
                        issues.push(`KPI card '${b.label}' collapsed: ${b.width.toFixed(1)}x${b.height.toFixed(1)}`);
                    }
                }
                for (let i = 0; i < sorted.length - 1; i++) {
                    if (sorted[i].right > sorted[i + 1].left + 2) {
                        singleRow = false;
                        issues.push(`KPI card overlap: '${sorted[i].label}' right=${sorted[i].right.toFixed(1)} > '${sorted[i + 1].label}' left=${sorted[i + 1].left.toFixed(1)}`);
                    }
                }
            }

            const drvBox = cardBoxes.find(b => b.label === 'Primary Anomaly Driver');
            const driverValue = drvBox
                ? drvBox.text.replace('Primary Anomaly Driver', '').replace(/^\\s*[1-4]\\s*/, '').replace(/\\s+/g, ' ').trim()
                : '';
            const driverClean = Boolean(driverValue.length > 0 && driverValue !== 'N/A' && !driverValue.includes('_'));

            return {
                foundRow: true,
                cardCount: cardBoxes.length,
                singleRow,
                driverValue,
                driverClean,
                issues,
            };
        }"""
    )


def _check_kpi_callouts(page) -> dict:
    """Verify all 4 KPI superscript trigger buttons open and close their native popovers cleanly."""
    return page.evaluate(
        """() => {
            function isHidden(el) {
                if (!el || el.nodeType !== Node.ELEMENT_NODE) return false;
                if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE' || el.hidden) return true;
                const st = window.getComputedStyle(el);
                return Boolean(st && (st.display === 'none' || st.visibility === 'hidden'));
            }
            const triggers = [];
            (function walk(root) {
                if (!root) return;
                if (root.nodeType === Node.ELEMENT_NODE) {
                    if (isHidden(root)) return;
                    if (root.matches && root.matches('button.kpi-sup')) triggers.push(root);
                    if (root.shadowRoot) walk(root.shadowRoot);
                }
                if (root.childNodes) {
                    for (const ch of root.childNodes) walk(ch);
                }
            })(document.body);
            const issues = [];
            const tested = [];
            for (const btn of triggers) {
                const pid = btn.getAttribute('commandfor');
                const root = btn.getRootNode ? btn.getRootNode() : document;
                const pop = pid && root.querySelector ? root.querySelector('#' + pid) : null;
                if (!pop) {
                    issues.push(`Missing popover #${pid} in trigger root`);
                    continue;
                }
                btn.click();
                const opened = pop.matches(':popover-open');
                const r = pop.getBoundingClientRect();
                const textOk = ((pop.textContent || '').trim().length >= 40);
                if (!opened) issues.push(`#${pid} failed to open via commandfor`);
                if (r.width < 200 || r.height < 60) issues.push(`#${pid} collapsed box: ${r.width.toFixed(1)}x${r.height.toFixed(1)}`);
                if (!textOk) issues.push(`#${pid} explanation text too short`);
                const closeBtn = pop.querySelector('button.kpi-close');
                if (!closeBtn) {
                    issues.push(`#${pid} missing close button`);
                } else {
                    closeBtn.click();
                    if (pop.matches(':popover-open')) issues.push(`#${pid} failed to close via hide-popover`);
                }
                tested.push(pid);
            }
            return {
                ok: tested.length === 4 && issues.length === 0,
                count: tested.length,
                tested,
                issues,
            };
        }"""
    )


def _check_cards_freshness(page, expect_date: str) -> dict:
    """Expand Executive Summary & Horizon Specifications cards, verify date, MathML, links & zero stale/LaTeX strings."""
    STALE_TOKENS = [
        "Shiller CAPE (41.37)",
        "near 7,500",
        "$1.416T",
        "7 historical crash regimes",
    ]
    RAW_LATEX_TOKENS = [
        "\\mathbf",
        "\\text{",
        "\\in ",
        "\\ge ",
        "$D_M$",
        "$L_2$",
    ]
    EXPECTED_DOC_FILES = [
        "HighFidelityEventStudy_WhitePaper.md",
        "HighFidelityEventStudy_WhitePaper.pdf",
        "HighFidelityEventStudy_Executive_Report.md",
        "HighFidelityEventStudy_Executive_Report.pdf",
        "SectorDislocation_TechnicalReport.md",
        "SectorDislocation_TechnicalReport.pdf",
    ]
    return page.evaluate(
        """({ expectDate, staleTokens, rawLatexTokens, expectedDocs }) => {
            function isHidden(el) {
                if (!el || el.nodeType !== Node.ELEMENT_NODE) return false;
                if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE' || el.hidden) return true;
                const st = window.getComputedStyle(el);
                return Boolean(st && (st.display === 'none' || st.visibility === 'hidden'));
            }
            function deepText(node) {
                if (!node) return '';
                if (node.nodeType === Node.TEXT_NODE) return node.nodeValue || '';
                if (node.nodeType === Node.ELEMENT_NODE && isHidden(node)) return '';
                let out = '';
                if (node.shadowRoot) out += ' ' + deepText(node.shadowRoot);
                if (node.childNodes) {
                    for (const ch of node.childNodes) out += ' ' + deepText(ch);
                }
                return out.replace(/\\s+/g, ' ').trim();
            }
            function walkAll(root, fn) {
                if (!root) return;
                if (root.nodeType === Node.ELEMENT_NODE) {
                    if (isHidden(root)) return;
                    fn(root);
                    if (root.shadowRoot) walkAll(root.shadowRoot, fn);
                }
                if (root.childNodes) {
                    for (const ch of root.childNodes) walkAll(ch, fn);
                }
            }
            const headers = [];
            walkAll(document.body, (el) => {
                if (el.classList && el.classList.contains('card-header')) {
                    const txt = deepText(el);
                    if (txt.includes('Executive Summary & Quantitative Architecture') || txt.includes('Horizon Specifications & Data Integrity')) {
                        headers.push(el);
                    }
                }
            });
            for (const h of headers) {
                const btn = h.querySelector('.card-button') || h;
                btn.click();
            }
            const txt = deepText(document.body);
            const hasDate = !expectDate || txt.includes(expectDate);
            const foundStale = staleTokens.filter(tok => txt.includes(tok));
            const foundLatex = rawLatexTokens.filter(tok => txt.includes(tok));

            let mathCount = 0;
            const badMath = [];
            const links = [];
            walkAll(document.body, (el) => {
                const tag = (el.tagName || '').toLowerCase();
                if (tag === 'math') {
                    mathCount += 1;
                    const r = el.getBoundingClientRect();
                    if (r.width <= 0 || r.height <= 0) {
                        badMath.push(`${r.width}x${r.height}`);
                    }
                } else if (tag === 'a') {
                    links.push({ href: el.getAttribute('href') || '', target: el.getAttribute('target') || '' });
                }
            });
            const missingDocs = expectedDocs.filter(doc =>
                !links.some(l => l.href.includes(doc) && l.target === '_blank')
            );

            // Collapse cards back to preserve baseline Tab 1 viewport geometry
            for (const h of headers) {
                const btn = h.querySelector('.card-button') || h;
                btn.click();
            }
            return {
                ok: (
                    headers.length >= 2
                    && hasDate
                    && foundStale.length === 0
                    && foundLatex.length === 0
                    && mathCount >= 6
                    && badMath.length === 0
                    && missingDocs.length === 0
                ),
                headersFound: headers.length,
                hasDate,
                expectDate,
                foundStale,
                foundLatex,
                mathCount,
                badMath,
                docLinksFound: expectedDocs.length - missingDocs.length,
                missingDocs,
            };
        }""",
        {
            "expectDate": expect_date,
            "staleTokens": STALE_TOKENS,
            "rawLatexTokens": RAW_LATEX_TOKENS,
            "expectedDocs": EXPECTED_DOC_FILES,
        },
    )


def _check_tab7_overlap(page) -> dict:
    return page.evaluate(
        """() => {
            function findVisiblePlot(root) {
                if (!root) return null;
                if (root.nodeType === Node.ELEMENT_NODE) {
                    if (root.tagName === 'SCRIPT' || root.tagName === 'STYLE' || root.hidden) return null;
                    const st = window.getComputedStyle(root);
                    if (st && (st.display === 'none' || st.visibility === 'hidden')) return null;
                    if (root.classList && root.classList.contains('js-plotly-plot')) {
                        const r = root.getBoundingClientRect();
                        if (r.width > 100 && r.height > 100) return root;
                    }
                    if (root.shadowRoot) {
                        const hit = findVisiblePlot(root.shadowRoot);
                        if (hit) return hit;
                    }
                }
                if (root.childNodes) {
                    for (const ch of root.childNodes) {
                        const hit = findVisiblePlot(ch);
                        if (hit) return hit;
                    }
                }
                return null;
            }
            const plot = findVisiblePlot(document.body);
            if (!plot) return { ok: false, reason: 'no visible plot' };
            const anns = Array.from(plot.querySelectorAll('g.annotation'));
            const trig = anns.find(a => (a.textContent || '').includes('Tech Exuberance Trigger'));
            const sub1 = anns.find(a => (a.textContent || '').includes('1. Asset Price Action'));
            if (!sub1) return { ok: false, reason: 'Subplot 1 title annotation not found' };
            if (!trig) return { ok: true, skipped: true, reason: 'no trigger span active on horizon' };
            const a = trig.getBoundingClientRect();
            const b = sub1.getBoundingClientRect();
            const overlaps = (a.left < b.right - 2 && a.right > b.left + 2 && a.top < b.bottom - 2 && a.bottom > b.top + 2);
            return {
                ok: !overlaps,
                trigger: { l: a.left, r: a.right, t: a.top, b: a.bottom },
                sub1: { l: b.left, r: b.right, t: b.top, b: b.bottom },
            };
        }"""
    )


def _check_tab83_clearance(page) -> dict:
    return page.evaluate(
        """() => {
            function findVisiblePlot(root) {
                if (!root) return null;
                if (root.nodeType === Node.ELEMENT_NODE) {
                    if (root.tagName === 'SCRIPT' || root.tagName === 'STYLE' || root.hidden) return null;
                    const st = window.getComputedStyle(root);
                    if (st && (st.display === 'none' || st.visibility === 'hidden')) return null;
                    if (root.classList && root.classList.contains('js-plotly-plot')) {
                        const r = root.getBoundingClientRect();
                        if (r.width > 100 && r.height > 100) return root;
                    }
                    if (root.shadowRoot) {
                        const hit = findVisiblePlot(root.shadowRoot);
                        if (hit) return hit;
                    }
                }
                if (root.childNodes) {
                    for (const ch of root.childNodes) {
                        const hit = findVisiblePlot(ch);
                        if (hit) return hit;
                    }
                }
                return null;
            }
            const plot = findVisiblePlot(document.body);
            if (!plot) return { ok: false, reason: 'no visible plot' };
            const anns = Array.from(plot.querySelectorAll('g.annotation'));
            const titles = anns.filter(a => /^[1-4]\\.\\s/.test((a.textContent || '').trim()));
            const legend = plot.querySelector('g.legend');
            const issues = [];
            if (titles.length !== 4) issues.push(`Expected 4 subplot titles, found ${titles.length}`);
            if (!legend) issues.push('Legend element not found');
            if (legend) {
                const lr = legend.getBoundingClientRect();
                for (const t of titles) {
                    const tr = t.getBoundingClientRect();
                    if (tr.right > lr.left + 2) {
                        issues.push(`Title '${(t.textContent || '').trim()}' right=${tr.right.toFixed(1)} > legend.left=${lr.left.toFixed(1)}`);
                    }
                }
            }
            const sub3 = titles.find(a => (a.textContent || '').trim().startsWith('3. '));
            const x2ticks = Array.from(plot.querySelectorAll('g.x2tick text'));
            if (sub3 && x2ticks.length > 0) {
                const s3r = sub3.getBoundingClientRect();
                const maxTickBottom = Math.max(...x2ticks.map(el => el.getBoundingClientRect().bottom));
                if (maxTickBottom > s3r.top + 2) {
                    issues.push(`Subplot 2 x-ticks bottom=${maxTickBottom.toFixed(1)} > Subplot 3 title top=${s3r.top.toFixed(1)}`);
                }
            }
            return { ok: issues.length === 0, issues, titleCount: titles.length, x2TickCount: x2ticks.length };
        }"""
    )


def run_e2e(url: str, timeout_s: int = 180, expect_date: str = "") -> int:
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

        # 1. Verify Tab 1 (Macro Valuation) height is NOT vertically distorted & no dead void below!
        p1 = _assert_visible_plot_height(page, "Tab 1 (Macro Valuation)", 460, 620)
        if p1 is None:
            browser.close()
            return 1
        print(f"[E2E] Tab 1 plot OK: {p1['w']:.0f}x{p1['h']:.0f} px ({p1['traces']} traces)", flush=True)

        t1_host = _check_tabs_host_height(page, max_h=640)
        if not t1_host["ok"]:
            print(f"[E2E FAIL] Tab 1 Tabs host height out of bounds (dead space?): {t1_host}", file=sys.stderr, flush=True)
            browser.close()
            return 1
        print(f"[E2E] Tab 1 Tabs host height OK: {t1_host['height']:.0f} px (<= 640 px, zero dead void)", flush=True)

        # W2: Verify KPI row via Shadow-DOM-piercing single-row, overlap, overflow & driver cleanliness gates
        kpi_res = _check_kpi_overflow(page)
        if (
            not kpi_res["foundRow"]
            or kpi_res["cardCount"] != 4
            or not kpi_res["singleRow"]
            or not kpi_res["driverClean"]
            or kpi_res["issues"]
        ):
            print(f"[E2E FAIL] KPI row gate failed: {kpi_res}", file=sys.stderr, flush=True)
            browser.close()
            return 1
        print(
            f"[E2E] KPI row OK (foundRow={kpi_res['foundRow']}, cardCount={kpi_res['cardCount']}, "
            f"singleRow={kpi_res['singleRow']}, driver='{kpi_res['driverValue']}', driverClean={kpi_res['driverClean']})",
            flush=True,
        )

        # Verify all 4 KPI superscript popovers toggle open and close cleanly
        pop_res = _check_kpi_callouts(page)
        if not pop_res["ok"]:
            print(f"[E2E FAIL] KPI superscript callouts gate failed: {pop_res}", file=sys.stderr, flush=True)
            browser.close()
            return 1
        print(f"[E2E] KPI callouts OK (opened & closed {pop_res['count']}/4 popovers: {pop_res['tested']})", flush=True)

        # Freshness & zero-stale-string audit on Executive Summary and Horizon Specifications cards
        if expect_date:
            fresh_res = _check_cards_freshness(page, expect_date)
            if not fresh_res["ok"]:
                print(f"[E2E FAIL] Card freshness / stale-text gate failed: {fresh_res}", file=sys.stderr, flush=True)
                browser.close()
                return 1
            print(
                f"[E2E] Card freshness OK (expect_date={expect_date}, headers={fresh_res['headersFound']}, "
                f"mathCount={fresh_res['mathCount']}, rawLatex={len(fresh_res['foundLatex'])}, "
                f"docLinks={fresh_res['docLinksFound']}/6, stale=0)",
                flush=True,
            )
            page.wait_for_timeout(300)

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
            if tab_lbl == "Macro Mahalanobis Distance":
                t6_host = _check_tabs_host_height(page, max_h=640)
                if not t6_host["ok"]:
                    print(f"[E2E FAIL] Tab 6 Tabs host height out of bounds (dead space?): {t6_host}", file=sys.stderr, flush=True)
                    browser.close()
                    return 1
                print(f"[E2E] Tab 6 Tabs host height OK: {t6_host['height']:.0f} px (<= 640 px)", flush=True)
            elif tab_lbl == "Tech Exuberance Score":
                page.wait_for_timeout(400)
                t7_ov = _check_tab7_overlap(page)
                if not t7_ov["ok"]:
                    print(f"[E2E FAIL] Tab 7 trigger badge overlap: {t7_ov}", file=sys.stderr, flush=True)
                    browser.close()
                    return 1
                print(f"[E2E] Tab 7 trigger badge clearance OK: {t7_ov}", flush=True)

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
            if sub_lbl.startswith("8.3 "):
                page.wait_for_timeout(400)
                c83 = _check_tab83_clearance(page)
                if not c83["ok"]:
                    print(f"[E2E FAIL] Tab 8.3 title/legend/tick clearance failed: {c83}", file=sys.stderr, flush=True)
                    browser.close()
                    return 1
                print(f"[E2E] Tab 8.3 title/legend/tick clearance OK: {c83}", flush=True)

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


def _default_expect_date() -> str:
    try:
        from bubble_detector.data.date_horizons import _STAGED_TERMINAL_TRADING_DATE
        return _STAGED_TERMINAL_TRADING_DATE.isoformat()
    except Exception:
        return ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Playwright E2E verification for Market Bubble Detector WASM")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dir", type=Path, help="Local dist/ directory to serve over 127.0.0.1")
    group.add_argument("--url", type=str, help="Remote live URL to verify")
    parser.add_argument("--timeout", type=int, default=180, help="Max seconds to wait for Pyodide boot")
    parser.add_argument(
        "--expect-date",
        type=str,
        default=None,
        help="Expected terminal YYYY-MM-DD in Executive Summary & Horizon cards (defaults to staged date; pass '' to skip)",
    )
    args = parser.parse_args()
    expect_date = _default_expect_date() if args.expect_date is None else args.expect_date

    if args.dir is not None:
        server, local_url = _start_static_server(args.dir)
        try:
            return run_e2e(local_url, timeout_s=args.timeout, expect_date=expect_date)
        finally:
            server.shutdown()
            server.server_close()
    return run_e2e(args.url, timeout_s=args.timeout, expect_date=expect_date)


if __name__ == "__main__":
    raise SystemExit(main())
