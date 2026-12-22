"""
Unit & Contract Tests for Closed WASM Wheel Manifest, Security Hygiene,
F-String Integrity, Service Worker Two-Tier Caching & HPC Vectorization.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
import re
import tomllib
import urllib.request

import numpy as np
import pytest

from bubble_detector.config import BASE_DIR
from bubble_detector.features.utils import (
    lttb_downsample,
    van_herk_forward_min,
    van_herk_rolling_max,
)
from bubble_detector.ui.wasm_manifest import (
    BOKEH_VERSION,
    PANEL_VERSION,
    PLOTLY_VERSION,
    PURE_PYTHON_WHEELS,
    PYODIDE_LOCK_URL,
    PYODIDE_NATIVE_PACKAGES,
    manifest_lock_hash,
    verify_manifest_against_pyodide_lock,
)


def _reference_lttb(dates, values, target_points=1000):
    """Brute-force reference LTTB matching legacy scalar implementation."""
    n = len(dates)
    y = np.asarray(values, dtype=np.float64)
    if n == 0:
        return [], np.array([], dtype=np.float64)
    if n != len(y):
        return [str(d)[:10] for d in dates], y
    if target_points <= 2:
        if n == 1:
            return [str(dates[0])[:10]], np.array([y[0]], dtype=np.float64)
        return [str(dates[0])[:10], str(dates[-1])[:10]], np.array([y[0], y[-1]], dtype=np.float64)
    if n <= target_points:
        return [str(d)[:10] for d in dates], y
    x = np.linspace(0.0, 1.0, n, dtype=np.float64)
    y_clean = np.where(np.isfinite(y), y, 0.0)
    sampled = [0]
    bs = (n - 2) / (target_points - 2)
    a_idx = 0
    for b in range(target_points - 2):
        s = int(np.floor(b * bs)) + 1
        e = min(int(np.floor((b + 1) * bs)) + 1, n - 1)
        if s >= e:
            s = max(1, e - 1)
        if b < target_points - 3:
            ns = int(np.floor((b + 1) * bs)) + 1
            ne = min(int(np.floor((b + 2) * bs)) + 1, n - 1)
            if ns >= ne:
                ns = max(1, ne - 1)
            ax, ay = float(np.mean(x[ns:ne])), float(np.mean(y_clean[ns:ne]))
        else:
            ax, ay = float(x[n - 1]), float(y_clean[n - 1])
        areas = 0.5 * np.abs((x[a_idx] - ax) * (y_clean[s:e] - y_clean[a_idx]) - (x[a_idx] - x[s:e]) * (ay - y_clean[a_idx]))
        best = s + int(np.argmax(areas))
        sampled.append(best)
        a_idx = best
    sampled.append(n - 1)
    return [str(dates[i])[:10] for i in sampled], y[sampled]


def test_manifest_matches_pyproject_requirements_and_venv():
    import bokeh
    import panel
    import plotly

    assert panel.__version__ == PANEL_VERSION
    assert bokeh.__version__ == BOKEH_VERSION
    assert plotly.__version__ == PLOTLY_VERSION

    pyproject = tomllib.loads((BASE_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    deps = pyproject["project"]["dependencies"]
    assert f"panel=={PANEL_VERSION}" in deps
    assert f"bokeh=={BOKEH_VERSION}" in deps
    assert f"plotly=={PLOTLY_VERSION}" in deps

    req_txt = (BASE_DIR / "requirements.txt").read_text(encoding="utf-8")
    assert f"panel=={PANEL_VERSION}" in req_txt
    assert f"bokeh=={BOKEH_VERSION}" in req_txt
    assert f"plotly=={PLOTLY_VERSION}" in req_txt

    wheel_pkgs = {w.package for w in PURE_PYTHON_WHEELS}
    assert "panel-material-ui" not in wheel_pkgs
    assert len(manifest_lock_hash()) == 8


def test_manifest_disjoint_and_valid_against_synthetic_lock():
    fake_lock = {"packages": {p: {"version": "1.0.0"} for p in PYODIDE_NATIVE_PACKAGES}}
    assert verify_manifest_against_pyodide_lock(fake_lock) == []

    broken_lock = {"packages": {"numpy": {"version": "2.2.5"}}}
    errs = verify_manifest_against_pyodide_lock(broken_lock)
    assert any("absent from Pyodide" in e for e in errs)


def test_manifest_live_pyodide_lock_if_online():
    """Verify every native package in PYODIDE_NATIVE_PACKAGES exists in real Pyodide v0.29.3 lockfile."""
    try:
        with urllib.request.urlopen(PYODIDE_LOCK_URL, timeout=10) as resp:
            lock_data = json.loads(resp.read())
    except Exception:
        pytest.skip("Offline environment; skipping live Pyodide lockfile check")
    assert verify_manifest_against_pyodide_lock(lock_data) == []


def test_dist_index_html_security_hygiene_and_fstring_integrity():
    index_path = BASE_DIR / "dist" / "index.html"
    assert index_path.exists(), "dist/index.html must exist"
    html = index_path.read_text(encoding="utf-8")

    # 1. Exact CDN JS matches locked Panel & Bokeh versions
    assert f"cdn.holoviz.org/panel/{PANEL_VERSION}/dist/panel.min.js" in html
    assert f"cdn.bokeh.org/bokeh/release/bokeh-{BOKEH_VERSION}.min.js" in html

    # 2. Zero unsafe innerHTML / js.eval sinks
    assert ".innerHTML" not in html, "DOM XSS innerHTML sink detected in dist/index.html"
    assert "js.eval(" not in html, "Unsafe js.eval() call detected in dist/index.html"
    assert "Clear Cache & Hard Reload" in html
    assert "SciPy" not in html.split("boot-checklist")[1].split("</ul>")[0]

    # 3. Zero duplicate external <script src> or <link href> tags
    srcs = re.findall(r'<script\b[^>]*\bsrc=["\']([^"\']+)["\']', html, flags=re.IGNORECASE)
    assert len(srcs) == len(set(srcs)), f"Duplicate <script src> tags: {[s for s in srcs if srcs.count(s) > 1]}"
    hrefs = re.findall(r'<link\b[^>]*\bhref=["\']([^"\']+)["\']', html, flags=re.IGNORECASE)
    assert len(hrefs) == len(set(hrefs)), f"Duplicate <link href> tags: {[h for h in hrefs if hrefs.count(h) > 1]}"

    # 4. Unused maplibre-gl CSS & 404 favicon.ico removed; bokeh-mathjax retained
    assert "maplibre-gl" not in html
    assert "./favicon.ico" not in html
    assert "data:image/svg+xml" in html
    assert f"bokeh-mathjax-{BOKEH_VERSION}.min.js" in html

    # 5. Closed manifest + overlapped prefetch + all 11 staged wheels exist
    assert "deps=False" in html
    assert "dataPrefetch" in html
    wheels_dir = BASE_DIR / "dist" / "wheels"
    for spec in PURE_PYTHON_WHEELS:
        assert spec.filename in html, f"Missing wheel {spec.filename} in dist/index.html"
        assert (wheels_dir / spec.filename).exists(), f"Missing staged wheel {wheels_dir / spec.filename}"

    # 6. F-string spacing integrity (D10 fix)
    assert "### {ICON_BUILDING} Executive Summary" in html, "F-string Markdown heading spacing corrupted!"
    assert "({start_50yr} to {end_today})" in html, "F-string date range spacing corrupted!"

    # 7. Injected Python loader block MUST compile cleanly (catches indentation stripping!)
    import ast
    m_loader = re.search(r"await pyodide\.runPythonAsync\(`(.*?)`\);", html, re.DOTALL)
    assert m_loader is not None, "Missing injected runPythonAsync loader block"
    compile(m_loader.group(1), "<wasm-loader>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)


def test_sw_two_tier_cache_and_stamped_precache():
    root_sw = (BASE_DIR / "sw.js").read_text(encoding="utf-8")
    dist_sw = (BASE_DIR / "dist" / "sw.js").read_text(encoding="utf-8")
    build_sw = (BASE_DIR / "build" / "sw.js").read_text(encoding="utf-8")

    assert "CDN_CACHE_NAME" in root_sw
    assert "files.pythonhosted.org" in root_sw
    assert "/wheels/" in root_sw
    # Root template must remain clean without ephemeral hash suffix
    assert re.search(r"const CACHE_NAME = 'bubble-detector-wasm-v\d+\.\d+\.\d+';", root_sw)
    # Distribution SW must carry stamped query strings matching index.html fetch
    assert dist_sw == build_sw
    assert re.search(r"market_data_50yr\.json\?d=\d{4}-\d{2}-\d{2}", dist_sw)
    assert re.search(r"bubble-detector-wasm-v\d+\.\d+\.\d+-\d{4}-\d{2}-\d{2}-[0-9a-f]{8}", dist_sw)


@pytest.mark.parametrize("n", [0, 1, 2, 4, 63, 64, 65, 126, 180, 181, 500])
@pytest.mark.parametrize("w", [1, 63, 64, 126, 181])
def test_van_herk_rolling_extrema_exact_parity(n, w):
    rng = np.random.default_rng(42 + n * 7 + w)
    arr = rng.normal(-2.5, 10.0, size=n)

    ref_max = np.array([float(np.max(arr[max(0, t - w + 1) : t + 1])) for t in range(n)], dtype=np.float64)
    got_max = van_herk_rolling_max(arr, w)
    np.testing.assert_array_equal(got_max, ref_max)

    ref_min = np.array([float(np.min(arr[t : min(n, t + w)])) for t in range(n)], dtype=np.float64)
    got_min = van_herk_forward_min(arr, w)
    np.testing.assert_array_equal(got_min, ref_min)


def test_van_herk_edge_cases_dtype_and_nan():
    with pytest.raises(ValueError):
        van_herk_rolling_max(np.array([1.0, 2.0]), 0)
    with pytest.raises(ValueError):
        van_herk_forward_min(np.array([1.0, 2.0]), 0)

    # Integer array coercion (must not crash on -inf padding)
    ints = np.array([3, 1, 4, 1, 5, 9, 2, 6, 5], dtype=np.int32)
    ref_max = np.array([float(np.max(ints[max(0, t - 2) : t + 1])) for t in range(len(ints))])
    np.testing.assert_array_equal(van_herk_rolling_max(ints, 3), ref_max)

    # NaN propagation matches np.max / np.min semantics
    with_nan = np.array([1.0, np.nan, 3.0, 4.0, 5.0])
    ref_nan_max = np.array([float(np.max(with_nan[max(0, t - 2) : t + 1])) for t in range(len(with_nan))])
    np.testing.assert_array_equal(van_herk_rolling_max(with_nan, 3), ref_nan_max)


def test_lttb_prefix_sum_exact_parity_and_inf_guard():
    base = datetime.date(2000, 1, 1)
    n = 1500
    dates = [(base + datetime.timedelta(days=i)).isoformat() for i in range(n)]
    rng = np.random.default_rng(123)
    vals = rng.normal(100.0, 25.0, size=n)
    vals[17] = np.nan
    vals[250] = np.inf
    vals[900] = -np.inf

    for tgt in (2, 3, 25, 250):
        d_got, v_got = lttb_downsample(dates, vals, target_points=tgt)
        d_ref, v_ref = _reference_lttb(dates, vals, target_points=tgt)
        assert d_got == d_ref
        np.testing.assert_array_equal(v_got, v_ref)

    # Length mismatch guard must run before target_points <= 2
    d_m, v_m = lttb_downsample(["2026-01-01"], np.array([], dtype=np.float64), target_points=2)
    assert d_m == ["2026-01-01"]
    assert len(v_m) == 0


def test_tab_layout_heights_subtabs_cards_and_dual_ui_parity():
    import panel as pn
    from bubble_detector.data.date_horizons import _STAGED_TERMINAL_TRADING_DATE
    from bubble_detector.ui import dashboard as ng
    from bubble_detector.ui import panel_dashboard as pdash

    # 1. Eager tabs (Pyodide static HTML compatible) + nested 3-sub-tab Tab 8 with auto-height isolation
    assert pdash.dashboard_tabs.dynamic is False
    assert pdash.dashboard_tabs.sizing_mode == "stretch_width"
    assert isinstance(pdash.tab8_panel, pn.Tabs)
    assert len(pdash.tab8_panel) == 3
    assert pdash.tab8_panel.dynamic is False
    assert pdash.tab8_panel.sizing_mode == "stretch_width"

    # 2. Explicit calibrated pane heights & stretch_width (zero stretch_both vertical distortion)
    for pane in (
        pdash.pane_macro,
        pdash.pane_leverage,
        pdash.pane_econometric,
        pdash.pane_sentiment,
        pdash.pane_sector,
        pdash.pane_mahalanobis,
    ):
        assert pane.sizing_mode == "stretch_width"
        assert pane.height == 540
    assert pdash.pane_tech_exuberance.sizing_mode == "stretch_width"
    assert pdash.pane_tech_exuberance.height == 850
    assert pdash.pane_composite_summary.height == 780
    assert pdash.pane_composite_validation.height == 920
    assert pdash.pane_dislocation_fidelity.height == 1020

    # 3. Above-the-fold collapsed cards, 300px sidebar, true staged terminal date in Time Bounds
    assert pdash.template.sidebar_width == 300
    cards = [item for item in pdash.template.main if isinstance(item, pn.Card)]
    assert len(cards) == 2
    assert all(c.collapsed is True for c in cards)
    assert _STAGED_TERMINAL_TRADING_DATE.isoformat() in pdash.note_pane.object

    # 4. Dual-UI parity: Tabs 1–6 height=540, hovermode='x unified', 6-button rangeselector
    state = ng.DashboardState(load_data=False)
    state.load_data("option_1")
    for w_fn, n_fn in [
        (pdash.build_macro_valuation_fig, ng.build_macro_valuation_chart),
        (pdash.build_leverage_fig, ng.build_leverage_chart),
        (pdash.build_econometric_fig, ng.build_econometric_chart),
        (pdash.build_sentiment_vol_fig, ng.build_sentiment_vol_chart),
        (pdash.build_sector_health_fig, ng.build_sector_health_chart),
        (pdash.build_mahalanobis_fig, ng.build_mahalanobis_chart),
    ]:
        wf = w_fn("option_1")
        nf = n_fn(state)
        for fig in (wf, nf):
            assert fig.layout.height == 540
            assert fig.layout.hovermode == "x unified"
            assert len(fig.layout.xaxis.rangeselector.buttons) == 6
    for wf, n_fn in [
        (pdash.build_tech_exuberance_fig("option_1"), ng.build_tech_exuberance_chart),
        (pdash.build_composite_summary_fig("option_1"), ng.build_composite_summary_chart),
        (pdash.build_composite_validation_fig("option_1"), ng.build_composite_validation_chart),
        (pdash.build_dislocation_fidelity_fig("option_1"), ng.build_dislocation_fidelity_chart),
    ]:
        assert wf.layout.hovermode == "x unified"
        assert n_fn(state).layout.hovermode == "x unified"

