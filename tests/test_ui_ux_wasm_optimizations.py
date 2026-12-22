"""
Automated Test Suite for UI/UX WebAssembly Optimizations & Red Team Remediation.
==============================================================================

Verifies all remediation deliverables:
1. Pure-NumPy LTTB decimation (extrema preservation, monotonicity, edge cases).
2. WCAG 2.2 Level AA color contrast compliance (CR >= 4.5:1 text, >= 3.0:1 UI).
3. Zero-bloat HTML bundle size (< 150 KB, verified ~124 KB vs 4.67 MB legacy).
4. W3C Cache API Service Worker (sw.js) structure and caching strategy.
5. Keyboard operability, ARIA live region, and semantic landmark roles.
6. Responsive mobile viewport legend and margin configuration.
"""

from pathlib import Path
import datetime
import numpy as np
import pytest

from bubble_detector.config import BASE_DIR
from bubble_detector.features.utils import lttb_downsample
from bubble_detector.ui_theme import calculate_contrast_ratio
from bubble_detector.ui.panel_dashboard import (
    get_right_flushed_legend,
    get_figure_margin,
    _prepare_trace
)


def test_lttb_downsample_extrema_retention():
    """
    Assert that downsampling a 13,045-point series to 1,000 points strictly retains
    global and local crisis extrema (e.g. 1987 Black Monday 150.19 VXO, COVID 82.69 VIX).
    """
    n = 13045
    base_date = datetime.date(1976, 1, 1)
    dates = [(base_date + datetime.timedelta(days=i)).isoformat() for i in range(n)]

    # Generate synthetic walk with embedded critical historical spikes
    rng = np.random.RandomState(42)
    values = 20.0 + 5.0 * np.sin(np.linspace(0, 50, n)) + rng.normal(0, 1.0, n)

    # Embed prominent historical extrema
    idx_black_monday = 3000
    idx_covid_crash = 11500
    idx_deep_trough = 8000

    values[idx_black_monday] = 150.19  # Black Monday VXO peak
    values[idx_covid_crash] = 82.69    # COVID VIX peak
    values[idx_deep_trough] = 0.15     # Deep crisis liquidity trough

    target_pts = 1000
    d_down, v_down = lttb_downsample(dates, values, target_points=target_pts)

    assert len(d_down) == target_pts, f"Expected {target_pts} dates, got {len(d_down)}"
    assert len(v_down) == target_pts, f"Expected {target_pts} values, got {len(v_down)}"

    # Extrema retention assertions
    assert np.isclose(np.max(v_down), 150.19, atol=1e-3), (
        f"Global maximum (150.19) was lost during LTTB decimation: max found = {np.max(v_down)}"
    )
    assert np.isclose(np.min(v_down), 0.15, atol=1e-3), (
        f"Global minimum (0.15) was lost during LTTB decimation: min found = {np.min(v_down)}"
    )

    # Local extrema retention: COVID spike in neighborhood of index 11500
    covid_date = dates[idx_covid_crash]
    covid_dt = datetime.date.fromisoformat(covid_date)
    matching_vals = [
        v for d, v in zip(d_down, v_down)
        if abs((datetime.date.fromisoformat(d) - covid_dt).days) <= 15
    ]
    assert any(np.isclose(v, 82.69, atol=1e-3) for v in matching_vals), (
        "Local COVID crash spike (82.69) was lost during LTTB decimation"
    )


def test_lttb_downsample_monotonic_dates():
    """Assert that downsampled dates remain strictly chronologically sorted and endpoints match."""
    n = 5000
    base_date = datetime.date(2000, 1, 1)
    dates = [(base_date + datetime.timedelta(days=i)).isoformat() for i in range(n)]
    values = np.linspace(10.0, 50.0, n)

    d_down, v_down = lttb_downsample(dates, values, target_points=500)

    # Endpoints match
    assert d_down[0] == dates[0], "Start date must match original start date"
    assert d_down[-1] == dates[-1], "End date must match original end date"
    assert v_down[0] == values[0], "Start value must match original start value"
    assert v_down[-1] == values[-1], "End value must match original end value"

    # Monotonicity
    for i in range(len(d_down) - 1):
        assert d_down[i] < d_down[i + 1], f"Non-monotonic date at index {i}: {d_down[i]} >= {d_down[i+1]}"


def test_lttb_downsample_edge_cases():
    """Verify behavior on small arrays and boundary cases."""
    dates = ["2026-01-01", "2026-01-02", "2026-01-03"]
    values = np.array([10.0, 20.0, 30.0])

    # Series shorter than target_points returns original
    d_out, v_out = lttb_downsample(dates, values, target_points=1000)
    assert d_out == dates
    assert np.array_equal(v_out, values)

    # Empty inputs
    d_empty, v_empty = lttb_downsample([], np.array([]), target_points=10)
    assert d_empty == []
    assert len(v_empty) == 0

    # Target points <= 2 returns endpoints
    d_two, v_two = lttb_downsample(dates, values, target_points=2)
    assert d_two == [dates[0], dates[-1]]
    assert np.allclose(v_two, [values[0], values[-1]])


def test_wcag_aa_color_contrast_tokens():
    """
    Assert that all color tokens introduced for WCAG 2.2 AA compliance meet the
    minimum contrast ratio against the dark background (#181818 and #0F172A).
    - Text: CR >= 4.5:1
    - Large text / UI graphical components: CR >= 3.0:1
    """
    bg_dark = "#181818"
    bg_navy = "#0F172A"

    tokens = {
        "#32D74B": ("High-contrast green KPI", 4.5),
        "#FF453A": ("High-contrast red KPI", 4.5),
        "#FFD60A": ("High-contrast gold KPI", 4.5),
        "#B0B0B0": ("High-contrast reference line", 3.0),
        "#4CAF50": ("P-CAPE green trace", 4.5),
        "#FF5252": ("Overvaluation/Crisis line", 4.5),
    }

    for hex_code, (label, min_ratio) in tokens.items():
        cr_dark = calculate_contrast_ratio(hex_code, bg_dark)
        cr_navy = calculate_contrast_ratio(hex_code, bg_navy)
        assert cr_dark >= min_ratio, (
            f"Token {label} ({hex_code}) failed WCAG AA against {bg_dark}: CR {cr_dark:.2f} < {min_ratio}"
        )
        assert cr_navy >= min_ratio, (
            f"Token {label} ({hex_code}) failed WCAG AA against {bg_navy}: CR {cr_navy:.2f} < {min_ratio}"
        )


def test_wasm_build_packaging_html_size():
    """
    Assert that dist/index.html compiled with WASM_BUILD_PACKAGING=1 is < 120 KB,
    demonstrating the 39x+ size reduction from legacy 4.67MB.
    """
    index_path = BASE_DIR / "dist" / "index.html"
    assert index_path.exists(), "dist/index.html must exist"

    size_bytes = index_path.stat().st_size
    size_kb = size_bytes / 1024.0

    assert size_kb < 120.0, (
        f"dist/index.html size ({size_kb:.1f} KB) exceeds the 120 KB ceiling! "
        f"Build-time proxy decoupling (WASM_BUILD_PACKAGING=1) was not applied correctly."
    )
    assert size_kb < 118.0, (
        f"dist/index.html size ({size_kb:.2f} KB) leaves insufficient headroom (< 2 KB) below 120 KB ceiling! "
        f"Verify unused Bokeh JSON defs pruning is active."
    )



def test_service_worker_file_validity():
    """Verify sw.js existence, cache versioning, and cache strategy rules across root, dist/, and build/."""
    from bubble_detector import __version__

    sw_paths = [BASE_DIR / "sw.js", BASE_DIR / "dist" / "sw.js", BASE_DIR / "build" / "sw.js"]
    expected_cache = f"bubble-detector-wasm-v{__version__}"
    for sw_path in sw_paths:
        assert sw_path.exists(), f"Service worker file missing at {sw_path}"
        content = sw_path.read_text(encoding="utf-8")

        assert expected_cache in content, f"Service worker {sw_path} missing {expected_cache}"
        assert "caches.open(CACHE_NAME)" in content, "Missing caches.open call"
        assert "market_data_50yr.json" in content, "Missing pre-cached 50yr dataset"
        assert ".wasm" in content, "Missing Cache-First .wasm rule"
        assert ".whl" in content, "Missing Cache-First .whl rule"
        assert "stale-while-revalidate" in content.lower() or "cache.put" in content, (
            "Missing background cache update strategy"
        )


def test_keyboard_operability_and_aria_landmarks():
    """Verify that dist/index.html contains WCAG 2.2 AA accessibility and landmark enhancements."""
    index_path = BASE_DIR / "dist" / "index.html"
    assert index_path.exists(), "dist/index.html must exist"
    content = index_path.read_text(encoding="utf-8")

    assert "tabindex" in content and ("'role', 'button'" in content or 'role="button"' in content), (
        "dist/index.html missing keyboard operability attributes (tabindex/role)"
    )
    assert "'role', 'banner'" in content or 'role="banner"' in content, "Missing semantic banner landmark role"
    assert "'role', 'navigation'" in content or 'role="navigation"' in content, "Missing semantic navigation landmark role"
    assert "'role', 'main'" in content or 'role="main"' in content, "Missing semantic main landmark role"

    assert 'id="a11y-status-announcer"' in content, "Missing screen reader live region announcer"
    assert 'aria-live="polite"' in content or "'aria-live', 'polite'" in content, "Missing aria-live='polite' configuration"

    assert 'id="wasm-splash-overlay"' in content, "Missing progressive boot splash overlay"
    assert 'boot-checklist' in content, "Missing progressive boot checklist element"
    assert 'navigator.serviceWorker.register' in content, "Missing service worker registration script"


def test_responsive_legend_layout_logic():
    """Verify desktop vs mobile legend orientations and margin allocations."""
    leg_desktop = get_right_flushed_legend(is_mobile=False)
    mar_desktop = get_figure_margin(is_mobile=False)
    assert leg_desktop["orientation"] == "v"
    assert leg_desktop["x"] > 1.0
    assert mar_desktop["r"] == 230

    leg_mobile = get_right_flushed_legend(is_mobile=True)
    mar_mobile = get_figure_margin(is_mobile=True)
    assert leg_mobile["orientation"] == "h"
    assert leg_mobile["y"] < 0.0
    assert mar_mobile["r"] == 40


def test_wasm_dependency_version_locking_and_resilience_bridge():
    """
    Verify that dist/index.html enforces a closed, zero-PyPI-resolution wheel manifest
    (`deps=False` + pinned `.whl` filenames, zero `panel-material-ui`, zero unpinned names)
    and embeds the self-healing Bokeh/Panel deserialization resilience bridge.
    """
    import re
    index_path = BASE_DIR / "dist" / "index.html"
    assert index_path.exists(), "dist/index.html must exist"
    content = index_path.read_text(encoding="utf-8")

    # Closed deterministic deps=False installation using pinned wheel filenames
    assert "deps=False" in content, "micropip.install must use deps=False to prevent greedy resolver drift"
    assert re.search(r"panel-\d+\.\d+\.\d+-py3-none-any\.whl", content), (
        "dist/index.html must lock an exact pinned Panel wheel filename (e.g. panel-1.9.4-py3-none-any.whl)"
    )
    assert re.search(r"bokeh-\d+\.\d+\.\d+-py3-none-any\.whl", content), (
        "dist/index.html must lock an exact pinned Bokeh wheel filename (e.g. bokeh-3.9.2-py3-none-any.whl)"
    )
    assert "panel-material-ui" not in content and "panel_material_ui" not in content, (
        "Unused panel-material-ui must not be installed in WASM runtime"
    )

    # Absence of unpinned bare names in micropip.install
    assert not re.search(r"micropip\.install\(\[\s*[^\]]*?'panel'[,\]]", content), (
        "Unpinned 'panel' package detected in micropip.install"
    )
    assert not re.search(r"micropip\.install\(\[\s*[^\]]*?'bokeh'[,\]]", content), (
        "Unpinned 'bokeh' package detected in micropip.install"
    )

    # Resilience bridge presence
    assert 'id="bokeh-panel-resilience-bridge"' in content, "Missing bokeh-panel-resilience-bridge script"
    assert "external_resources" in content, "Resilience bridge must sanitize external_resources"


def test_prune_unused_bokeh_defs_transitive_and_idempotent():
    """Verify unused Bokeh defs are pruned losslessly while preserving reachable transitive dependencies."""
    from bubble_detector.ui.postprocess_wasm import _prune_unused_bokeh_defs

    doc = {
        "roots": [{"type": "object", "name": "Tabs", "attributes": {"action": "TemplateActions1"}}],
        "defs": [
            {"type": "model", "name": "TemplateActions1", "properties": [{"name": "helper", "kind": "HelperDep1"}]},
            {"type": "model", "name": "HelperDep1", "properties": []},
            {"type": "model", "name": "FloatPanel1", "properties": []},
            {"type": "model", "name": "GridStack1", "properties": []},
        ],
    }
    _prune_unused_bokeh_defs(doc)
    kept = [d["name"] for d in doc["defs"]]
    assert kept == ["TemplateActions1", "HelperDep1"]

    # Idempotency check
    _prune_unused_bokeh_defs(doc)
    assert [d["name"] for d in doc["defs"]] == ["TemplateActions1", "HelperDep1"]


def test_tabs_collapse_css_and_dynamic_false():
    """Verify both dashboard_tabs and tab8_panel collapse inactive visibility:hidden panels with dynamic=False."""
    from bubble_detector.ui.panel_dashboard import dashboard_tabs, tab8_panel

    for tabs in (dashboard_tabs, tab8_panel):
        assert tabs.dynamic is False, "Static Pyodide builds MUST keep dynamic=False"
        joined = " ".join(str(s) for s in tabs.stylesheets)
        assert "visibility: hidden" in joined and "display: none" in joined
        assert ":host >" not in joined, "Do not use ':host >' inside Shadow DOM stylesheets"


def test_kpi_typography_and_driver_formatting():
    """Verify compact KPI typography prevents horizontal overflow and driver labels are humanized."""
    from bubble_detector.ui.panel_dashboard import (
        _format_driver_label,
        metric_dm,
        metric_prob,
        metric_exposure,
        metric_driver,
    )

    assert _format_driver_label("TDA_Persistence_L2_Norm") == "TDA Persistence L2 Norm"
    assert _format_driver_label("  CAPE__Percentile  ") == "CAPE Percentile"
    assert _format_driver_label("") == "N/A"
    assert _format_driver_label(None) == "N/A"

    for num_kpi in (metric_dm, metric_prob, metric_exposure):
        assert int(str(num_kpi.font_size).replace("pt", "")) <= 24
        assert int(str(num_kpi.title_size).replace("pt", "")) <= 12
    assert int(str(metric_driver.font_size).replace("pt", "")) <= 16
    assert int(str(metric_driver.title_size).replace("pt", "")) <= 12
    assert "_" not in str(metric_driver.value)


def test_tab7_and_tab83_annotation_clearance(monkeypatch):
    """Verify Tab 7 trigger badge sits inside Subplot 1 and Tab 8.3 titles/spacing avoid legend & tick collisions."""
    monkeypatch.delenv("WASM_BUILD_PACKAGING", raising=False)
    from bubble_detector.ui.panel_dashboard import (
        HORIZON_OPTION_1_ID,
        build_tech_exuberance_fig,
        build_dislocation_fidelity_fig,
    )

    fig7 = build_tech_exuberance_fig(HORIZON_OPTION_1_ID)
    trig_anns = [a for a in fig7.layout.annotations if "Tech Exuberance Trigger" in (a.text or "")]
    if trig_anns:
        ann = trig_anns[0]
        assert ann.yref == "y domain", f"Expected trigger badge inside Subplot 1 y domain, got {ann.yref}"
        assert ann.yanchor == "top"
        assert float(ann.y) < 1.0

    fig83 = build_dislocation_fidelity_fig(HORIZON_OPTION_1_ID)
    sub_titles = [a for a in fig83.layout.annotations if (a.text or "").startswith(("1. ", "2. ", "3. ", "4. "))]
    assert len(sub_titles) == 4
    for st in sub_titles:
        assert len(st.text) <= 80, f"Subplot title too long ({len(st.text)} chars): {st.text}"
        assert st.font.size == 12
    assert fig83.layout.margin.r == 230
    assert float(fig83.layout.height) == 1020.0
    assert float(fig83.layout.yaxis2.domain[0]) - float(fig83.layout.yaxis3.domain[1]) >= 0.11


def test_solomd_sync_gitignored():
    """Verify .solomd-sync/ is ignored by .gitignore."""
    gitignore = (BASE_DIR / ".gitignore").read_text(encoding="utf-8")
    assert ".solomd-sync/" in gitignore.splitlines()


def test_no_hardcoded_stale_ui_telemetry():
    """Guard against re-introducing stale hardcoded mid-2026 live readings into either UI."""
    forbidden = (
        "Shiller CAPE (41.37)",
        "near 7,500",
        "$1.416T",
        "across 7 historical crash regimes",
        "CAPE 41.37)",
    )
    for rel in ("bubble_detector/ui/panel_dashboard.py", "bubble_detector/ui/dashboard.py"):
        src = (BASE_DIR / rel).read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in src, f"Forbidden hardcoded stale string {token!r} found in {rel}"


def test_appendix_b3_tables_match_generated_results():
    """Verify Appendix B.3 and White Paper Section 2.4 tables match generated appendix_b3_results.json."""
    import json

    res = json.loads((BASE_DIR / "HighFidelityEventStudy" / "appendix_b3_results.json").read_text(encoding="utf-8"))
    b3a = res["table_b3a"]
    mean_b = res["table_b3b"]["mean"]

    for rel in (
        "HighFidelityEventStudy/07_Appendix_B_Third_Party_Inquiries_QA.md",
        "HighFidelityEventStudy/HighFidelityEventStudy_WhitePaper.md",
    ):
        txt = (BASE_DIR / rel).read_text(encoding="utf-8")
        for key in (
            "1_spy_bh_4pct", "2a_w_tac_4pct", "2b_w_tac_dtb3",
            "3a_w_mahal_4pct", "3b_w_mahal_dtb3", "4a_w_def_4pct",
            "4b_w_def_dtb3", "5_naive_cape_dtb3",
        ):
            row = b3a[key]
            assert f"${row['final_wealth']:.1f}" in txt, f"Missing ${row['final_wealth']:.1f} for {key} in {rel}"
            assert f"{row['cagr_pct']:.2f}%" in txt, f"Missing {row['cagr_pct']:.2f}% CAGR for {key} in {rel}"
            assert f"{row['sharpe']:.2f}" in txt, f"Missing {row['sharpe']:.2f} Sharpe for {key} in {rel}"
        assert f"{mean_b['dd_def_dtb3']:.2f}%" in txt, f"Missing DTB3 mean DD {mean_b['dd_def_dtb3']:.2f}% in {rel}"
        assert f"{res['metadata']['dtb3_20yr_mean_pct']:.2f}%" in txt, f"Missing DTB3 mean yield in {rel}"


def test_verify_wasm_e2e_non_vacuous_kpi_checks():
    """Verify scripts/verify_wasm_e2e.py uses recursive Shadow-DOM piercing and hard KPI gates."""
    src = (BASE_DIR / "scripts" / "verify_wasm_e2e.py").read_text(encoding="utf-8")
    assert "TDA Persistence L2 Norm" not in src, "Do not hardcode a regime-specific driver name in E2E script"
    assert "function deepText(" in src
    assert "cardCount" in src and "singleRow" in src and "driverClean" in src
    assert 'not kpi_res["foundRow"]' in src
    assert 'kpi_res["cardCount"] != 4' in src
    assert 'not kpi_res["singleRow"]' in src
    assert 'not kpi_res["driverClean"]' in src
    assert "_check_cards_freshness" in src


def test_executive_summary_mathml_and_publication_links_parity(monkeypatch):
    """Verify both UIs render native MathML (no raw LaTeX), White Paper summary, all 6 valid doc links, and pack empty."""
    from bubble_detector.ui.panel_dashboard import (
        HORIZON_OPTION_1_ID,
        generate_executive_summary_markdown,
        generate_explanatory_markdown,
    )

    pub_paths = (
        "HighFidelityEventStudy/HighFidelityEventStudy_WhitePaper.md",
        "HighFidelityEventStudy/HighFidelityEventStudy_WhitePaper.pdf",
        "HighFidelityEventStudy/HighFidelityEventStudy_Executive_Report.md",
        "HighFidelityEventStudy/HighFidelityEventStudy_Executive_Report.pdf",
        "SectorDislocationStudy/SectorDislocation_TechnicalReport.md",
        "SectorDislocationStudy/SectorDislocation_TechnicalReport.pdf",
    )
    for rel_doc in pub_paths:
        assert (BASE_DIR / rel_doc).exists(), f"Linked publication missing on disk: {rel_doc}"

    rendered_wasm = generate_executive_summary_markdown(HORIZON_OPTION_1_ID)
    for rel_doc in pub_paths:
        assert Path(rel_doc).name in rendered_wasm, f"Missing rendered link to {Path(rel_doc).name} in panel_dashboard.py"
    dash_src = (BASE_DIR / "bubble_detector/ui/dashboard.py").read_text(encoding="utf-8")
    for rel_doc in pub_paths:
        assert Path(rel_doc).name in dash_src, f"Missing link to {Path(rel_doc).name} in bubble_detector/ui/dashboard.py"

    for rel, fn_name in (
        ("bubble_detector/ui/panel_dashboard.py", "def generate_executive_summary_markdown("),
        ("bubble_detector/ui/dashboard.py", "def render_executive_summary_card("),
    ):
        src = (BASE_DIR / rel).read_text(encoding="utf-8")
        fn_body = src.split(fn_name, 1)[1].split("\ndef ", 1)[0]
        assert "<math>" in fn_body, f"Missing native MathML <math> in {rel}:{fn_name}"
        assert "White Paper Executive Summary" in fn_body, f"Missing White Paper Executive Summary in {rel}:{fn_name}"
        for raw_tex in (r"$\mathbf", "$D_M$", "$L_2$", r"w_{\text{equity}}"):
            assert raw_tex not in fn_body, f"Raw LaTeX {raw_tex!r} left inside {rel}:{fn_name}"

    monkeypatch.setenv("WASM_BUILD_PACKAGING", "1")
    assert generate_executive_summary_markdown(HORIZON_OPTION_1_ID) == ""
    assert generate_explanatory_markdown(HORIZON_OPTION_1_ID) == ""


def test_kpi_superscript_callouts_parity():
    """Verify both UIs expose accessible commandfor/popover callouts for all 4 KPI gauges with conditional polyfills."""
    from bubble_detector.ui_theme import KPI_GAUGE_CALLOUTS

    assert len(KPI_GAUGE_CALLOUTS) == 4
    assert [c[0] for c in KPI_GAUGE_CALLOUTS] == [1, 2, 3, 4]

    for rel in ("bubble_detector/ui/panel_dashboard.py", "bubble_detector/ui/dashboard.py"):
        src = (BASE_DIR / rel).read_text(encoding="utf-8")
        assert 'command="toggle-popover"' in src
        assert 'command="hide-popover"' in src
        assert 'popover="auto"' in src
        assert "popovertarget" not in src, f"Do not combine popovertarget with commandfor in {rel}"

    pw_src = (BASE_DIR / "bubble_detector" / "ui" / "postprocess_wasm.py").read_text(encoding="utf-8")
    assert "commandForElement" in pw_src and "invokers-polyfill" in pw_src
    assert "Object.hasOwn(HTMLElement.prototype,'popover')" in pw_src


def test_makefile_and_refresh_script_integrity():
    """Verify top-level Makefile targets and refresh_dataset.py AST syntax & CLI flags."""
    import ast

    mk_path = BASE_DIR / "Makefile"
    assert mk_path.exists(), "Top-level Makefile missing"
    mk_txt = mk_path.read_text(encoding="utf-8")
    for target in ("dataset:", "dataset-offline:", "provenance:", "studies:", "plots:", "pdfs:", "wasm:", "test:", "e2e:", "verify:"):
        assert target in mk_txt, f"Makefile missing target {target}"

    script_path = BASE_DIR / "scripts" / "refresh_dataset.py"
    src = script_path.read_text(encoding="utf-8")
    ast.parse(src)
    assert '"--date"' in src and '"--no-refresh"' in src





