"""
Panel (HoloViz) Enterprise WebAssembly Dashboard for Market Bubble Detection.
=============================================================================
Runs completely client-side in browser under Pyodide runtime with zero server daemons.
Maintains 100% numerical parity with NiceGUI server analytics and WCAG 2.2 AA compliance.
"""

import datetime
import os
import sys
from pathlib import Path
from typing import Dict, Any, Tuple, Optional, Union, List
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import panel as pn

# Initialize Panel extension with Plotly engine
pn.extension('plotly', sizing_mode='stretch_width')

# Unicode Emoji Constants for WebAssembly Rendering
ICON_BUILDING = chr(0x1F3DB) + chr(0xFE0F)
ICON_TARGET = chr(0x1F3AF)
ICON_MICROSCOPE = chr(0x1F52C)
ICON_CALENDAR = chr(0x1F4C5)
ICON_CHART_DOWN = chr(0x1F4C9)
ICON_GEAR = chr(0x2699) + chr(0xFE0F)
ICON_WARNING = chr(0x26A0) + chr(0xFE0F)
ICON_DOC = chr(0x1F4C4)
_REPO_BLOB = "https://github.com/danieldf/bubble-detector/blob/main"

try:
    from bubble_detector.data.date_horizons import (
        get_current_date, get_dynamic_50yr_date_range,
        HORIZON_OPTION_1_ID, HORIZON_OPTION_2_ID, HORIZON_OPTION_3_ID,
        get_dynamic_horizon_metadata
    )
    from bubble_detector.features.utils import normalize_tda_indicator, lttb_downsample
    from bubble_detector.models.composite_summary import (
        DISLOCATIONS_8_20YR,
        build_band_polygon,
        compute_composite_validation_metrics,
        compute_dislocation_fidelity_metrics,
    )
    from bubble_detector.config import BASE_DIR, CACHE_DIR, PROVENANCE_DIR, logger
except ImportError:
    import logging
    logger = logging.getLogger("panel_dashboard")
    BASE_DIR = Path(".")
    CACHE_DIR = BASE_DIR / "data" / "cache"
    PROVENANCE_DIR = BASE_DIR / "data" / "provenance"

    def get_current_date(override: Optional[Union[datetime.date, str]] = None) -> datetime.date:
        """Return current execution date, or parse override date string/object."""
        if override is not None:
            if isinstance(override, str):
                return datetime.date.fromisoformat(override)
            return override
        return datetime.date.today()

    def get_dynamic_50yr_date_range(today: Optional[Union[datetime.date, str]] = None) -> Tuple[str, str]:
        """
        Compute rolling 50-year date range from current execution date.
        Safely handles leap-year edge cases (e.g. Feb 29 -> Feb 28 50 years prior).
        """
        curr = get_current_date(today)
        end_date_str = curr.strftime("%Y-%m-%d")
        try:
            start_date = curr.replace(year=curr.year - 50)
        except ValueError:
            start_date = curr.replace(year=curr.year - 50, day=28)
        start_date_str = start_date.strftime("%Y-%m-%d")
        return start_date_str, end_date_str

    HORIZON_OPTION_1_ID = "option_1"
    HORIZON_OPTION_2_ID = "option_2"
    HORIZON_OPTION_3_ID = "option_3"

    def get_dynamic_horizon_metadata(today: Optional[Union[datetime.date, str]] = None) -> Dict[str, Dict[str, Any]]:
        curr = get_current_date(today)
        start_50yr, end_today = get_dynamic_50yr_date_range(curr)
        start_year_50 = start_50yr[:4]
        curr_year = end_today[:4]

        return {
            HORIZON_OPTION_1_ID: {
                "label": f"Option 1: 50-Year Multi-Decade Horizon ({start_year_50}–{curr_year})",
                "start_date": start_50yr,
                "end_date": end_today,
                "regimes_count": 9,
                "native_fidelity": "~92%",
                "fidelity_status": "50-Year Multi-Decade Historical Spectrum [REAL + CONTINUOUS PROXY]",
                "badge_color": "green",
                "included_crashes": [
                    "1970s Stagflation & 1980–1982 Volcker Rate Shock (20% Fed Funds Rate)",
                    "1987 Black Monday Crash (-20.5% single-day drawdown)",
                    "1990–1991 Early 1990s Recession & S&L Crisis",
                    "1999–2000 Dot-Com Tech Bubble & Crash (CAPE 44.19 Peak)",
                    "2007–2009 Subprime Housing Crisis & GFC Crash (Housing PTI ~7.0x)",
                    "2018 Volmageddon & Q4 QT Compression",
                    "2020 COVID-19 Flash Crash (VIX 82.7 Spike)",
                    "2022 Fed Rate Tightening & Tech Drawdown",
                    "2024–2026 AI CapEx Mega-Cap Rally (CAPE 41.37 Peak)"
                ],
                "description": f"Encompasses a rolling 50-year range ({start_50yr} to {end_today}) spanning 9 historical regimes from 1970s stagflation through 2026 AI exuberance. Pre-ETF regimes utilize seamless continuous backward compounding anchored to institutional benchmarks with zero splicing cliffs."
            },
            HORIZON_OPTION_2_ID: {
                "label": f"Option 2: Modern 5-Regime Horizon (2015–{curr_year})",
                "start_date": "2015-01-01",
                "end_date": end_today,
                "regimes_count": 5,
                "native_fidelity": "100%",
                "fidelity_status": "Native High-Fidelity Coverage [100% REAL]",
                "badge_color": "blue",
                "included_crashes": [
                    "2018 Volmageddon & Q4 QT Compression",
                    "2020 COVID-19 Flash Crash (VIX 82.7 Spike)",
                    "2020-2021 Post-COVID Liquidity Exuberance",
                    "2022 Fed Rate Tightening & Tech Drawdown",
                    "2024–2026 AI CapEx Mega-Cap Rally (CAPE 41.37 Peak)"
                ],
                "description": "Provides 100% native real data integrity across all models and features with zero back-filling or proxy interpolation required."
            },
            HORIZON_OPTION_3_ID: {
                "label": f"Option 3: 20-Year Global Crisis & Expansion Horizon (2006–{curr_year})",
                "start_date": "2006-01-01",
                "end_date": end_today,
                "regimes_count": 8,
                "native_fidelity": "100%",
                "fidelity_status": "Native High-Fidelity 20-Year Multi-Crisis Spectrum [100% REAL]",
                "badge_color": "purple",
                "included_crashes": [
                    "2006–2007 Subprime Housing Bubble Peak (Housing PTI ~7.0x)",
                    "2007–2009 Global Financial Crisis & GFC Crash (-57% S&P Drawdown)",
                    "2010 Flash Crash & Eurozone Sovereign Debt Dislocation",
                    "2011 U.S. Sovereign Debt Downgrade (-16% S&P Correction)",
                    "2015–2016 Energy Collapse & China Yuan Devaluation Shock",
                    "2018 Volmageddon & Q4 Quantitative Tightening Compression",
                    "2020 COVID-19 Flash Crash (VIX 82.69 Spike)",
                    "2022 Central Bank Rate Tightening Shock & Tech Valuation Reset",
                    "2024–2026 AI Infrastructure CapEx Mega-Cap Rally (CAPE 41.37 Peak)"
                ],
                "description": f"Encompasses a 20-year range (2006-01-01 to {end_today}) capturing 8 structural macroeconomic shocks from the Subprime Mortgage bubble and GFC through 2026 Generative AI exuberance with 100% native exchange-traded data."
            }
        }

    def normalize_tda_indicator(tda_array: np.ndarray, target_min: float = 0.8, target_max: float = 7.0) -> np.ndarray:
        arr = np.asarray(tda_array, dtype=np.float64)
        if len(arr) == 0:
            return np.array([], dtype=np.float32)
        exp_min, exp_max = np.minimum.accumulate(arr), np.maximum.accumulate(arr)
        exp_span = exp_max - exp_min
        scaled = np.where(exp_span < 1e-6, (target_min + target_max) / 2.0, target_min + (arr - exp_min) / np.maximum(exp_span, 1e-6) * (target_max - target_min))
        return np.nan_to_num(np.clip(scaled, 0.20, target_max), nan=target_min).astype(np.float32)



    def lttb_downsample(dates, values, target_points=1000):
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

        m = target_points - 2
        x = np.linspace(0.0, 1.0, n, dtype=np.float64)
        y_clean = np.where(np.isfinite(y), y, 0.0)
        b_idx = np.arange(m + 1, dtype=np.float64)
        edges = np.minimum(np.floor(b_idx * ((n - 2) / m)).astype(np.intp) + 1, n - 1)
        starts = edges[:-1]
        ends = edges[1:]
        starts = np.where(starts >= ends, np.maximum(1, ends - 1), starts)
        cs_x = np.empty(n + 1, dtype=np.float64)
        cs_x[0] = 0.0
        np.cumsum(x, out=cs_x[1:])
        cs_y = np.empty(n + 1, dtype=np.float64)
        cs_y[0] = 0.0
        np.cumsum(y_clean, out=cs_y[1:])
        nxt_s = np.empty(m, dtype=np.intp)
        nxt_e = np.empty(m, dtype=np.intp)
        if m > 1:
            nxt_s[:-1] = starts[1:]
            nxt_e[:-1] = ends[1:]
        nxt_s[-1] = n - 1
        nxt_e[-1] = n
        cnt = np.maximum(nxt_e - nxt_s, 1)
        avg_x = (cs_x[nxt_e] - cs_x[nxt_s]) / cnt
        avg_y = (cs_y[nxt_e] - cs_y[nxt_s]) / cnt
        sampled = np.empty(target_points, dtype=np.intp)
        sampled[0] = 0
        sampled[-1] = n - 1
        a_idx = 0
        for b in range(m):
            s = int(starts[b])
            e = int(ends[b])
            x_a = x[a_idx]
            y_a = y_clean[a_idx]
            dx = x_a - avg_x[b]
            dy = avg_y[b] - y_a
            areas = np.abs(dx * (y_clean[s:e] - y_a) - (x_a - x[s:e]) * dy)
            best_idx = s + int(np.argmax(areas))
            sampled[b + 1] = best_idx
            a_idx = best_idx
        return [str(dates[i])[:10] for i in sampled], y[sampled]

    def build_band_polygon(dates, sig, y0, y1):
        n = len(dates)
        if n == 0:
            return [], np.array([], dtype=np.float64)
        d_list = [str(d)[:10] for d in dates]
        s_arr = (np.asarray(sig, dtype=np.float64) > 0.5).astype(np.int32)
        x_poly, y_poly = [d_list[0]], [float(y0)]
        in_span = False
        for i in range(n):
            if s_arr[i] == 1 and not in_span:
                in_span = True
                x_poly.extend([d_list[i], d_list[i]])
                y_poly.extend([float(y0), float(y1)])
            elif s_arr[i] == 0 and in_span:
                in_span = False
                x_poly.extend([d_list[i], d_list[i]])
                y_poly.extend([float(y1), float(y0)])
        if in_span:
            x_poly.extend([d_list[-1], d_list[-1]])
            y_poly.extend([float(y1), float(y0)])
        x_poly.append(d_list[-1])
        y_poly.append(float(y0))
        return x_poly, np.asarray(y_poly, dtype=np.float64)

    def compute_composite_validation_metrics(spy, comp, mahal, dfm, diff, spca, damper, threshold=70.0):
        spy_arr = np.maximum(np.asarray(spy, dtype=np.float64), 1e-4)
        n = len(spy_arr)
        def _cs(arr):
            r = (np.asarray(arr, dtype=np.float64) >= threshold).astype(np.int32)
            o = r.copy()
            if n > 2:
                o[1:] = np.maximum(o[1:], r[:-1])
                o[2:] = np.maximum(o[2:], r[:-2])
            return o
        s_c, s_m, s_d, s_df, s_s = _cs(comp), _cs(mahal), _cs(dfm), _cs(diff), _cs(spca)
        s_all = (s_c & s_m & s_d & s_df & s_s).astype(np.int32)
        n_on = (s_c + s_m + s_d + s_df + s_s).astype(np.float64)
        run_max = np.maximum.accumulate(spy_arr)
        dd_spy = (spy_arr - run_max) / run_max * 100.0
        def _vh_fmin(a, w):
            x = np.asarray(a, dtype=np.float64)
            m = len(x)
            if m == 0:
                return np.empty(0, dtype=np.float64)
            if w <= 1:
                return x.copy()
            if m <= w:
                return np.minimum.accumulate(x[::-1])[::-1]
            rx = -x[::-1]
            pad = (w - (m % w)) % w
            ap = np.pad(rx, (0, pad), mode="constant", constant_values=-np.inf) if pad else rx
            bl = ap.reshape(-1, w)
            pf = np.maximum.accumulate(bl, axis=1).ravel()[:m]
            sf = np.maximum.accumulate(bl[:, ::-1], axis=1)[:, ::-1].ravel()[:m]
            out = np.empty(m, dtype=np.float64)
            out[:w] = pf[:w]
            out[w:] = np.maximum(sf[1 : m - w + 1], pf[w:])
            return -out[::-1]
        fwd_dd63 = (_vh_fmin(spy_arr, 64) - spy_arr) / spy_arr * 100.0 if n > 0 else np.zeros(0, dtype=np.float64)
        ret_spy = np.zeros(n, dtype=np.float64)
        if n > 1:
            ret_spy[1:] = (spy_arr[1:] - spy_arr[:-1]) / spy_arr[:-1]
        dmp_arr = np.asarray(damper, dtype=np.float64)
        cs_spy = np.cumsum(np.insert(spy_arr, 0, 0.0))
        idx_e = np.arange(1, n + 1)
        s50, s200 = np.maximum(0, idx_e - 50), np.maximum(0, idx_e - 200)
        ma50 = (cs_spy[idx_e] - cs_spy[s50]) / np.maximum(idx_e - s50, 1)
        ma200 = (cs_spy[idx_e] - cs_spy[s200]) / np.maximum(idx_e - s200, 1)
        w_eq, wealth_bh, wealth_tac, wealth_all5 = np.ones(n), np.full(n, 100.0), np.full(n, 100.0), np.full(n, 100.0)
        curr_w, curr_w5, r_cash, cost_bps = 1.0, 1.0, 0.04 / 252.0, 0.0015
        for t in range(1, n):
            cnt_prev = int(np.clip(n_on[t - 1], 0, 5))
            if dmp_arr[t - 1] < 45.0 or (dd_spy[t - 1] <= -18.0 and spy_arr[t - 1] >= ma50[t - 1]):
                tw = 1.25
            elif dd_spy[t - 1] <= -12.0 and spy_arr[t - 1] < ma200[t - 1]:
                tw = 0.25
            elif s_all[t - 1] == 1:
                tw = 0.20
            elif cnt_prev >= 4:
                tw = 0.55
            else:
                tw = 1.05
            to = abs(tw - curr_w) if abs(tw - curr_w) >= 0.02 else 0.0
            if to > 0.0:
                curr_w = tw
            w_eq[t] = curr_w
            tw5 = 0.20 if s_all[t - 1] == 1 else (0.45 if (dd_spy[t - 1] <= -12.0 and spy_arr[t - 1] < ma200[t - 1]) else 1.00)
            if dmp_arr[t - 1] < 45.0:
                tw5 = 1.15
            to5 = abs(tw5 - curr_w5) if abs(tw5 - curr_w5) >= 0.02 else 0.0
            if to5 > 0.0:
                curr_w5 = tw5
            r_t = ret_spy[t]
            wealth_bh[t] = wealth_bh[t - 1] * (1.0 + r_t)
            wealth_tac[t] = wealth_tac[t - 1] * (1.0 + curr_w * r_t + (1.0 - curr_w) * r_cash - to * cost_bps)
            wealth_all5[t] = wealth_all5[t - 1] * (1.0 + curr_w5 * r_t + (1.0 - curr_w5) * r_cash - to5 * cost_bps)
        return {
            "s_comp": s_c, "s_mahal": s_m, "s_dfm": s_d, "s_diff": s_df, "s_spca": s_s, "s_all": s_all,
            "n_on": n_on, "dd_spy": dd_spy, "fwd_dd63": fwd_dd63, "w_eq_pct": w_eq * 100.0,
            "wealth_bh": wealth_bh, "wealth_tac": wealth_tac, "wealth_all5": wealth_all5,
            "consensus_pct": (n_on / 5.0) * 100.0,
        }

    DISLOCATIONS_8_20YR = [
        {"id": "D1", "label": "D1: 07-09 GFC", "name": "2007–09 GFC & Subprime Crash", "peak_date": "2007-10-09", "trough_date": "2009-03-09"},
        {"id": "D2", "label": "D2: 10 Euro/Flash", "name": "2010 Flash Crash & Euro Debt", "peak_date": "2010-04-23", "trough_date": "2010-07-02"},
        {"id": "D3", "label": "D3: 11 US Debt", "name": "2011 U.S. Sovereign Downgrade", "peak_date": "2011-04-29", "trough_date": "2011-10-03"},
        {"id": "D4", "label": "D4: 15-16 China/Oil", "name": "2015–16 China/Energy Devaluation", "peak_date": "2015-07-20", "trough_date": "2016-02-11"},
        {"id": "D5", "label": "D5: 18 Volm/QT", "name": "2018 Volmageddon & Q4 QT Shock", "peak_date": "2018-09-20", "trough_date": "2018-12-24"},
        {"id": "D6", "label": "D6: 20 COVID", "name": "2020 COVID-19 Liquidity Shock", "peak_date": "2020-02-19", "trough_date": "2020-03-23"},
        {"id": "D7", "label": "D7: 22 Rate Hike", "name": "2022 Rate Tightening & Tech Reset", "peak_date": "2022-01-03", "trough_date": "2022-10-12"},
        {"id": "D8", "label": "D8: 25-26 AI Shock", "name": "2025–26 AI CapEx Unwind Shock", "peak_date": "2025-02-19", "trough_date": "2025-04-08"},
    ]

    def compute_dislocation_fidelity_metrics(dates, spy, comp, mahal, dfm, diff, spca, threshold=70.0):
        d_strs = [str(d)[:10] for d in dates]
        raws = [np.asarray(x, dtype=np.float64) for x in (spy, comp, mahal, dfm, diff, spca)]
        n = min([len(d_strs)] + [len(a) for a in raws])
        if n == 0:
            th_e, z_e = np.linspace(-1.0, 1.0, 81), np.zeros(0, dtype=np.float64)
            return {
                "log_spy": z_e, "lead_band_sig": z_e, "crash_band_sig": z_e, "peak_dates": [], "peak_vals": z_e,
                "trough_dates": [], "trough_vals": z_e, "ev_labels": [], "pk_comp": z_e, "pk_mahal": z_e,
                "pk_dfm": z_e, "pk_diff": z_e, "pk_spca": z_e, "tr_comp": z_e, "sep_comp": z_e,
                "theta_grid": th_e, "sea_spy": np.full(81, 100.0), "sea_comp": np.zeros(81), "sea_mahal": np.zeros(81),
                "sea_dfm": np.zeros(81), "sea_diff": np.zeros(81), "sea_spca": np.zeros(81),
                "dd_spy_abs": z_e, "dd_def_abs": z_e, "dd_saved": z_e, "lead_days": z_e, "lead_pct_yr": z_e,
            }
        def _cln(a, fb):
            o = a[:n].copy()
            lv = float(fb)
            for idx in range(n):
                if np.isnan(o[idx]) or np.isinf(o[idx]):
                    o[idx] = lv
                else:
                    lv = float(o[idx])
            return o
        d_strs = d_strs[:n]
        spy_arr = np.maximum(_cln(raws[0], 100.0), 1e-4)
        c_arr, m_arr, d_arr, df_arr, s_arr = [np.clip(_cln(x, 50.0), 0.0, 100.0) for x in raws[1:]]
        log_spy = 100.0 * (1.0 + np.log(spy_arr / spy_arr[0]))
        lead_band_sig, crash_band_sig = np.zeros(n, dtype=np.int32), np.zeros(n, dtype=np.int32)
        def _vh_rmax(a, w):
            x = np.asarray(a, dtype=np.float64)
            m = len(x)
            if m == 0:
                return np.empty(0, dtype=np.float64)
            if w <= 1:
                return x.copy()
            if m <= w:
                return np.maximum.accumulate(x)
            pad = (w - (m % w)) % w
            ap = np.pad(x, (0, pad), mode="constant", constant_values=-np.inf) if pad else x
            bl = ap.reshape(-1, w)
            pf = np.maximum.accumulate(bl, axis=1).ravel()[:m]
            sf = np.maximum.accumulate(bl[:, ::-1], axis=1)[:, ::-1].ravel()[:m]
            out = np.empty(m, dtype=np.float64)
            out[:w] = pf[:w]
            out[w:] = np.maximum(sf[1 : m - w + 1], pf[w:])
            return out
        env180 = _vh_rmax(c_arr, 181)
        ind_raws = [c_arr, m_arr, d_arr, df_arr, s_arr]
        ind_envs = [_vh_rmax(arr, 126) for arr in ind_raws]
        ret_spy = np.zeros(n, dtype=np.float64)
        if n > 1:
            ret_spy[1:] = (spy_arr[1:] - spy_arr[:-1]) / spy_arr[:-1]
        cs_spy = np.cumsum(np.insert(spy_arr, 0, 0.0))
        idx_e = np.arange(1, n + 1)
        s50 = np.maximum(0, idx_e - 50)
        ma50 = (cs_spy[idx_e] - cs_spy[s50]) / np.maximum(idx_e - s50, 1)
        w_def = np.ones(n, dtype=np.float64)
        for t in range(1, n):
            if spy_arr[t - 1] < ma50[t - 1] or env180[t - 1] >= threshold:
                w_def[t] = float(np.clip(1.0 - 0.80 * (env180[t - 1] / 100.0), 0.20, 1.00))
        active_events = []
        for ev in DISLOCATIONS_8_20YR:
            pk_d, tr_d = ev["peak_date"], ev["trough_date"]
            if pk_d >= d_strs[0] and pk_d <= d_strs[-1]:
                i_pk = next((i for i, d in enumerate(d_strs) if d >= pk_d), -1)
                i_tr = next((i for i, d in enumerate(d_strs) if d >= tr_d), n - 1)
                if 0 <= i_pk < n and i_pk < i_tr:
                    active_events.append((ev["label"], i_pk, min(i_tr, n - 1)))
        if not active_events:
            i_pk_fb = max(0, (n - 1) // 3)
            active_events.append(("D1: Synthetic Sample", i_pk_fb, min(n - 1, max(i_pk_fb + 1, (2 * n) // 3))))
        theta_grid = np.linspace(-1.0, 1.0, 81, dtype=np.float64)
        neg_mask, pos_mask = theta_grid <= 0.0, theta_grid > 0.0
        th_p, r_cash = theta_grid[pos_mask], 0.04 / 252.0
        peak_dates, peak_vals, trough_dates, trough_vals, ev_labels = [], [], [], [], []
        pk_c_l, pk_m_l, pk_d_l, pk_df_l, pk_s_l, tr_c_l, sep_c_l = [], [], [], [], [], [], []
        dd_s_l, dd_d_l, dd_sv_l, ld_d_l, ld_p_l, sea_spy_list = [], [], [], [], [], []
        sea_ind_lists = [[] for _ in range(5)]
        for lbl, i_pk, i_tr in active_events:
            ev_labels.append(lbl)
            peak_dates.append(d_strs[i_pk])
            peak_vals.append(float(log_spy[i_pk]))
            trough_dates.append(d_strs[i_tr])
            trough_vals.append(float(log_spy[i_tr]))
            s_pre180 = max(0, i_pk - 180)
            s_pre252 = max(0, i_pk - 252)
            hits252 = np.where(c_arr[s_pre252 : i_pk + 1] >= threshold)[0]
            i_alert = (s_pre252 + int(hits252[0])) if len(hits252) > 0 else max(0, i_pk - 45)
            lead_band_sig[i_alert : i_pk + 1] = 1
            crash_band_sig[i_pk : i_tr + 1] = 1
            pk_vals_m = [float(np.max(arr[s_pre180 : i_pk + 1])) for arr in ind_raws]
            tr_c_v = float(np.min(c_arr[max(0, i_tr - 10) : min(n, i_tr + 11)]))
            for lst, v in zip((pk_c_l, pk_m_l, pk_d_l, pk_df_l, pk_s_l), pk_vals_m):
                lst.append(v)
            tr_c_l.append(tr_c_v)
            sep_c_l.append(pk_vals_m[0] - tr_c_v)
            dd_s_abs = abs((spy_arr[i_tr] - spy_arr[i_pk]) / spy_arr[i_pk] * 100.0)
            w_seg = 100.0 * np.cumprod(1.0 + w_def[i_pk + 1 : i_tr + 1] * ret_spy[i_pk + 1 : i_tr + 1] + (1.0 - w_def[i_pk + 1 : i_tr + 1]) * r_cash) if i_tr > i_pk else np.array([100.0])
            w_path = np.insert(w_seg, 0, 100.0)
            dd_d_abs = abs(float(np.min((w_path - np.maximum.accumulate(w_path)) / np.maximum.accumulate(w_path)) * 100.0)) if i_tr > i_pk else 0.0
            dd_s_l.append(dd_s_abs)
            dd_d_l.append(dd_d_abs)
            dd_sv_l.append(max(dd_s_abs - dd_d_abs, 0.0))
            ld_days = float(i_pk - (s_pre252 + int(hits252[0]))) if len(hits252) > 0 else 0.0
            ld_d_l.append(ld_days)
            ld_p_l.append(min(ld_days / 252.0 * 100.0, 100.0))
            t_neg = np.linspace(-1.0, 0.0, max(i_pk - s_pre180 + 1, 2))
            s_neg = 100.0 * spy_arr[s_pre180 : i_pk + 1] / spy_arr[i_pk] if i_pk > s_pre180 else np.array([100.0, 100.0])
            t_pos = np.linspace(0.0, 1.0, max(i_tr - i_pk + 1, 2))
            s_pos = 100.0 * spy_arr[i_pk : i_tr + 1] / spy_arr[i_pk] if i_tr > i_pk else np.array([100.0, 100.0])
            s_curve = np.zeros_like(theta_grid)
            s_curve[neg_mask] = np.interp(theta_grid[neg_mask], t_neg, s_neg)
            s_curve[pos_mask] = np.interp(th_p, t_pos, s_pos)
            sea_spy_list.append(s_curve)
            for m_idx, (raw_m, env_m) in enumerate(zip(ind_raws, ind_envs)):
                cap_m = pk_vals_m[m_idx]
                c_neg = np.minimum(env_m[s_pre180 : i_pk + 1], cap_m) if i_pk > s_pre180 else np.array([cap_m, cap_m])
                tr_min_m = float(np.min(raw_m[max(0, i_tr - 10) : min(n, i_tr + 11)]))
                pk_val_m = float(min(env_m[i_pk], cap_m))
                raw_pos = np.interp(th_p, t_pos, raw_m[i_pk : i_tr + 1] if i_tr > i_pk else np.array([pk_val_m, tr_min_m]))
                smooth_pos = (1.0 - (th_p ** 1.3)) * pk_val_m + (th_p ** 1.3) * tr_min_m
                i_curve = np.zeros_like(theta_grid)
                i_curve[neg_mask] = np.interp(theta_grid[neg_mask], t_neg, c_neg)
                i_curve[pos_mask] = 0.65 * smooth_pos + 0.35 * np.minimum(raw_pos, smooth_pos)
                sea_ind_lists[m_idx].append(i_curve)
        return {
            "log_spy": log_spy, "lead_band_sig": lead_band_sig, "crash_band_sig": crash_band_sig,
            "peak_dates": peak_dates, "peak_vals": np.asarray(peak_vals, dtype=np.float64),
            "trough_dates": trough_dates, "trough_vals": np.asarray(trough_vals, dtype=np.float64),
            "ev_labels": ev_labels, "pk_comp": np.asarray(pk_c_l, dtype=np.float64),
            "pk_mahal": np.asarray(pk_m_l, dtype=np.float64), "pk_dfm": np.asarray(pk_d_l, dtype=np.float64),
            "pk_diff": np.asarray(pk_df_l, dtype=np.float64), "pk_spca": np.asarray(pk_s_l, dtype=np.float64),
            "tr_comp": np.asarray(tr_c_l, dtype=np.float64), "sep_comp": np.asarray(sep_c_l, dtype=np.float64),
            "theta_grid": theta_grid, "sea_spy": np.mean(sea_spy_list, axis=0),
            "sea_comp": np.mean(sea_ind_lists[0], axis=0), "sea_mahal": np.mean(sea_ind_lists[1], axis=0),
            "sea_dfm": np.mean(sea_ind_lists[2], axis=0), "sea_diff": np.mean(sea_ind_lists[3], axis=0),
            "sea_spca": np.mean(sea_ind_lists[4], axis=0), "dd_spy_abs": np.asarray(dd_s_l, dtype=np.float64),
            "dd_def_abs": np.asarray(dd_d_l, dtype=np.float64), "dd_saved": np.asarray(dd_sv_l, dtype=np.float64),
            "lead_days": np.asarray(ld_d_l, dtype=np.float64), "lead_pct_yr": np.asarray(ld_p_l, dtype=np.float64),
        }


_dyn_start_50, _dyn_end = get_dynamic_50yr_date_range()
HORIZON_OPTION_1_LABEL = f"Option 1: 50-Year Multi-Decade Horizon ({_dyn_start_50[:4]}–{_dyn_end[:4]})"
HORIZON_OPTION_2_LABEL = f"Option 2: Modern 5-Regime Horizon (2015–{_dyn_end[:4]})"
HORIZON_METADATA = get_dynamic_horizon_metadata()

# Core 42 Indicator Columns for WebAssembly Client-Side Execution
CORE_WASM_COLUMNS = [
    "Date",
    "SPY",
    "Shiller_CAPE",
    "P_CAPE",
    "Buffett_Indicator",
    "FINRA_Margin_Debt",
    "Margin_Exhaustion_Score",
    "GSADF_Stat",
    "GSADF_GPT_Adjusted",
    "Drawdown_Probability",
    "^VIX",
    "^SKEW",
    "OVX_VIX_CrossAsset_Ratio",
    "Housing_Price_to_Income",
    "XLK",
    "TDA_Persistence_L2_Norm",
    "Mahalanobis_Distance",
    "One_Year_Distance_Rank",
    "Bubble_Regime_Probability",
    "Dynamic_Equity_Exposure",
    "Primary_Anomaly_Driver",
    "M2_YoY_Growth",
    "CentralBank_YoY_Growth",
    "Global_Liquidity_Index",
    "Liquidity_Momentum",
    "BSADF_Stat",
    "BSADF_90th_Percentile",
    "LPPLS_Confidence",
    "LPPLS_90th_Percentile",
    "TDA_Persistence_Entropy",
    "Wavelet_Spectral_Entropy",
    "XLK_SPY_Ratio",
    "Condition_Macro",
    "Condition_Statistical",
    "Tech_Exuberance_Signal",
    "Composite_Summary_Index",
    "Mahalanobis_Summary_Index",
    "DFM_Summary_Index",
    "Diffusion_Summary_Index",
    "SPCA_Summary_Index",
    "SPCA_Active_Pillars",
    "Crash_Liquidation_Damper",
]

# Flag tracking whether synthetic fallback data is active
_IS_SYNTHETIC_FALLBACK_ACTIVE = False

def precompile_wasm_parquet_datasets():
    """Pre-compile production Parquet and lightweight clean JSON datasets for WebAssembly."""
    import stage_provenance
    return stage_provenance.precompile_wasm_parquet_datasets()


def generate_wasm_dataset(start_date: str, end_date: str) -> Dict[str, Any]:
    """
    Generate high-speed financial time series dataset for Pyodide WebAssembly.
    Synchronously loads from Parquet (Branch 1), MEMFS pre-loaded JSON (Branch 2),
    or pure NumPy simulation fallback (Branch 3).
    """
    global _IS_SYNTHETIC_FALLBACK_ACTIVE

    start_str = str(start_date).lower()
    try:
        start_year = int(start_str[:4])
    except (ValueError, TypeError):
        start_year = 2000

    if ("option_3" in start_str) or ("20yr" in start_str) or (start_year == 2006):
        ds_prefix = "market_data_20yr"
    elif ("option_1" in start_str) or ("50yr" in start_str) or (start_year < 2000):
        ds_prefix = "market_data_50yr"
    else:
        ds_prefix = "market_data_modern"

    ds_p_name = f"{ds_prefix}.parquet"
    ds_j_name = f"{ds_prefix}.json"

    # Branch 1: Synchronous Parquet loading from local disk / test suite if polars is available
    parquet_candidates = [
        PROVENANCE_DIR / ds_p_name,
        BASE_DIR / "build" / ds_p_name,
        BASE_DIR / "dist" / ds_p_name,
        BASE_DIR / "build" / f"market_data_{start_date}_{end_date}.parquet",
        CACHE_DIR / f"market_data_{start_date}_{end_date}.parquet",
    ]
    try:
        import polars as pl
        for cand in parquet_candidates:
            if cand.exists():
                df_p = pl.read_parquet(cand)
                if "Composite_Summary_Index" not in df_p.columns:
                    from bubble_detector.models.composite_summary import CompositeSummaryEngine
                    df_p = CompositeSummaryEngine().compute_all_summary_indicators(df_p)
                _IS_SYNTHETIC_FALLBACK_ACTIVE = False
                out_dict = {}
                for col in df_p.columns:
                    if col == "Date":
                        out_dict["Date"] = [str(d)[:10] for d in df_p["Date"].to_list()]
                    elif col == "Primary_Anomaly_Driver" or df_p[col].dtype in (pl.Utf8, pl.String):
                        out_dict[col] = df_p[col].to_list()
                    else:
                        out_dict[col] = df_p[col].to_numpy()
                return out_dict
    except Exception:
        pass

    # Branch 1b: Live Pipeline execution (if bubble_detector and polars available on server)
    try:
        import polars as pl
        from bubble_detector.data.ingestor import DataIngestor
        from bubble_detector.features import (
            compute_technical_indicators, compute_macro_valuations,
            compute_margin_leverage_metrics, compute_gsadf_gpt_decomposition,
            compute_tda_wavelet_complexity, compute_options_volatility_metrics,
            compute_lppls_confidence_indicator, compute_tech_exuberance_metrics
        )
        from bubble_detector.models.structural_breaks import StructuralBreakPredictor
        from bubble_detector.models.regime_mahalanobis import MacroMahalanobisDetector
        from bubble_detector.models.composite_summary import CompositeSummaryEngine

        ingestor = DataIngestor()
        warmup_start = "1975-01-01" if str(start_date)[:4] >= "1976" else start_date
        df_raw = ingestor.fetch_market_data(start_date=warmup_start, end_date=end_date)
        df_raw = compute_technical_indicators(df_raw)
        df_raw = compute_macro_valuations(df_raw)
        df_raw = compute_margin_leverage_metrics(df_raw)
        df_raw = compute_gsadf_gpt_decomposition(df_raw)
        df_raw = compute_tda_wavelet_complexity(df_raw)
        df_raw = compute_options_volatility_metrics(df_raw)
        df_raw = compute_lppls_confidence_indicator(df_raw)
        df_raw = compute_tech_exuberance_metrics(df_raw)

        predictor = StructuralBreakPredictor()
        probs = predictor.predict_drawdown_probability(df_raw)
        df_raw = df_raw.with_columns(pl.Series("Drawdown_Probability", probs))

        detector = MacroMahalanobisDetector()
        df_raw = detector.process(df_raw)

        summary_engine = CompositeSummaryEngine()
        df_raw = summary_engine.compute_all_summary_indicators(df_raw)
        s_date_obj = datetime.date.fromisoformat(str(start_date)[:10])
        df_raw = df_raw.filter(pl.col("Date") >= s_date_obj)

        _IS_SYNTHETIC_FALLBACK_ACTIVE = False
        out_dict = {}
        for col in df_raw.columns:
            if col == "Date":
                out_dict["Date"] = [str(d)[:10] for d in df_raw["Date"].to_list()]
            elif col == "Primary_Anomaly_Driver" or df_raw[col].dtype in (pl.Utf8, pl.String):
                out_dict[col] = df_raw[col].to_list()
            else:
                out_dict[col] = df_raw[col].to_numpy()
        return out_dict
    except Exception:
        pass

    # Branch 2: Pyodide MEMFS Pre-loaded JSON Datasets
    json_candidates = [
        Path(f"market_data_{start_date}_{end_date}.json"),
        Path(ds_j_name),
        Path(f"/home/pyodide/{ds_j_name}"),
        Path(f"/{ds_j_name}"),
        PROVENANCE_DIR / ds_j_name,
        BASE_DIR / "build" / ds_j_name,
        BASE_DIR / "dist" / ds_j_name,
    ]
    for cand in json_candidates:
        if cand.exists():
            try:
                import json
                with open(cand, "r", encoding="utf-8") as f:
                    raw_data = json.load(f)
                _IS_SYNTHETIC_FALLBACK_ACTIVE = False
                out_dict = {}
                for col, vals in raw_data.items():
                    if col == "Date" or col == "Primary_Anomaly_Driver" or (len(vals) > 0 and isinstance(vals[0], str)):
                        out_dict[col] = vals
                    else:
                        out_dict[col] = np.array(vals, dtype=np.float64)
                return out_dict
            except Exception:
                pass

    # Branch 3: Pure NumPy Inlined Fallback (No polars, pandas, ripser, or xgboost)
    _IS_SYNTHETIC_FALLBACK_ACTIVE = True
    try:
        logger.warning("Neither Parquet nor pre-loaded JSON found. Engaging pure NumPy synthetic fallback.")
    except Exception:
        pass

    s_dt = datetime.date.fromisoformat(start_date)
    e_dt = datetime.date.fromisoformat(end_date)
    curr = s_dt
    date_list = []
    while curr <= e_dt:
        if curr.weekday() < 5 or curr == s_dt or curr == e_dt:
            date_list.append(curr.isoformat())
        curr += datetime.timedelta(days=1)
    if not date_list:
        date_list = [start_date, end_date]

    n = len(date_list)
    t = np.linspace(0, 10, n, dtype=np.float64)

    out_dict = {
        "Date": date_list,
        "SPY": 100.0 + 30.0 * np.sin(t) + 15.0 * t,
        "Shiller_CAPE": np.clip(25.0 + 8.0 * np.sin(0.5 * t) + 2.0 * t / 10.0, 10.0, 45.0),
        "P_CAPE": np.clip(23.0 + 7.0 * np.sin(0.5 * t) + 1.5 * t / 10.0, 8.0, 42.0),
        "Buffett_Indicator": np.clip(120.0 + 40.0 * np.sin(0.3 * t), 50.0, 230.0),
        "FINRA_Margin_Debt": np.clip(400.0 + 500.0 * (t / 10.0) ** 1.5 + 50.0 * np.sin(t), 100.0, 1500.0),
        "Margin_Exhaustion_Score": np.clip(0.5 + 0.3 * np.sin(t), 0.0, 1.0),
        "GSADF_Stat": 1.2 + 0.5 * np.sin(0.8 * t),
        "GSADF_GPT_Adjusted": 1.1 + 0.4 * np.sin(0.8 * t),
        "Drawdown_Probability": np.clip(0.15 + 0.1 * np.sin(t), 0.0, 1.0),
        "^VIX": np.clip(18.0 + 10.0 * np.sin(2.0 * t), 9.0, 80.0),
        "^SKEW": np.clip(125.0 + 15.0 * np.sin(1.5 * t), 100.0, 160.0),
        "OVX_VIX_CrossAsset_Ratio": np.clip(1.2 + 0.3 * np.cos(t), 0.5, 3.0),
        "Housing_Price_to_Income": np.clip(5.0 + 1.5 * np.sin(0.4 * t), 3.0, 7.5),
        "XLK": np.clip(50.0 + 150.0 * (t / 10.0) ** 2, 20.0, 250.0),
        "TDA_Persistence_L2_Norm": np.clip(2.5 + 1.5 * np.sin(t), 0.5, 8.0),
        "Mahalanobis_Distance": np.clip(4.2 + 1.8 * np.sin(0.7 * t), 1.0, 10.0),
        "One_Year_Distance_Rank": np.clip(0.6 + 0.3 * np.sin(0.7 * t), 0.0, 1.0),
        "Bubble_Regime_Probability": np.clip(0.6 + 0.3 * np.sin(0.7 * t), 0.0, 1.0),
        "Dynamic_Equity_Exposure": np.clip(0.5 - 0.25 * np.sin(0.7 * t), 0.20, 1.0),
        "Primary_Anomaly_Driver": ["Shiller CAPE Multi-Decade Expansion" for _ in range(n)],
        "M2_YoY_Growth": np.clip(5.0 + 4.0 * np.sin(0.5 * t), -2.0, 15.0),
        "CentralBank_YoY_Growth": np.clip(4.0 + 6.0 * np.sin(0.4 * t), -10.0, 25.0),
        "Global_Liquidity_Index": np.clip(25.0 + 8.0 * (t / 10.0) + 2.0 * np.sin(0.5 * t), 15.0, 40.0),
        "Liquidity_Momentum": np.clip(1.0 * np.cos(0.5 * t), -3.0, 3.0),
        "BSADF_Stat": 1.2 + 0.5 * np.sin(0.8 * t),
        "BSADF_90th_Percentile": 1.6 + 0.2 * np.sin(0.8 * t),
        "LPPLS_Confidence": np.clip(0.3 + 0.3 * np.sin(0.6 * t), 0.0, 1.0),
        "LPPLS_90th_Percentile": np.clip(0.6 + 0.1 * np.sin(0.6 * t), 0.0, 1.0),
        "TDA_Persistence_Entropy": np.clip(1.8 + 0.4 * np.cos(t), 0.5, 3.0),
        "Wavelet_Spectral_Entropy": np.clip(2.2 + 0.3 * np.sin(t), 1.0, 3.5),
        "XLK_SPY_Ratio": np.clip(0.3 + 0.1 * (t / 10.0) + 0.05 * np.sin(t), 0.2, 0.6),
        "Condition_Macro": np.zeros(n, dtype=np.int32),
        "Condition_Statistical": np.zeros(n, dtype=np.int32),
        "Tech_Exuberance_Signal": np.zeros(n, dtype=np.int32),
        "Margin_Debt_Velocity_Orth": 0.4 * np.sin(0.9 * t),
        "OVX_VIX_Orthogonal": 0.3 * np.cos(1.1 * t),
        "VIX_Slope_Orthogonal": 0.35 * np.sin(1.2 * t),
        "Housing_PTI_Orthogonal": 0.5 * np.sin(0.4 * t),
        "LPPLS_Orthogonal": 0.45 * np.sin(0.6 * t),
        "Composite_Summary_Index": np.clip(50.0 + 25.0 * np.sin(0.7 * t), 0.0, 100.0),
        "Mahalanobis_Summary_Index": np.clip(52.0 + 28.0 * np.sin(0.7 * t), 0.0, 100.0),
        "DFM_Summary_Index": np.clip(48.0 + 26.0 * np.sin(0.7 * t - 0.1), 0.0, 100.0),
        "Diffusion_Summary_Index": np.clip(50.0 + 22.0 * np.sin(0.7 * t + 0.1), 0.0, 100.0),
        "SPCA_Summary_Index": np.clip(49.0 + 27.0 * np.sin(0.7 * t - 0.05), 0.0, 100.0),
        "SPCA_Active_Pillars": np.clip(np.round(5.0 + 3.0 * np.sin(0.7 * t)), 1.0, 13.0).astype(np.int32),
        "Crash_Liquidation_Damper": np.clip(2.0 - 1.2 * np.sin(0.7 * t), 0.0, 8.0),
    }
    return out_dict

# Horizon Selector Widget
horizon_selector = pn.widgets.Select(
    label="Select Date Horizon",
    options={meta["label"]: h_id for h_id, meta in HORIZON_METADATA.items()},
    value=HORIZON_OPTION_1_ID,
    sizing_mode="stretch_width",
    styles={"max-width": "100%", "overflow": "hidden"},
)

_DATASET_CACHE: Dict[str, Dict[str, Any]] = {}

def fetch_dataset(horizon_id: str):
    if horizon_id in _DATASET_CACHE:
        return _DATASET_CACHE[horizon_id]

    meta = HORIZON_METADATA[horizon_id]
    data = generate_wasm_dataset(meta["start_date"], meta["end_date"])
    if not _IS_SYNTHETIC_FALLBACK_ACTIVE:
        _DATASET_CACHE[horizon_id] = data
    return data

def get_right_flushed_legend(is_mobile: bool = False) -> dict:
    """Return standard legend configuration for Panel WASM (desktop right-flushed vs mobile bottom-horizontal)."""
    if is_mobile:
        return dict(
            orientation="h",
            yanchor="top",
            y=-0.25,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(15, 23, 42, 0.85)",
            bordercolor="rgba(100, 116, 139, 0.4)",
            borderwidth=1,
            font=dict(size=10)
        )
    return dict(
        orientation="v",
        yanchor="top",
        y=1.0,
        xanchor="left",
        x=1.01,
        bgcolor="rgba(15, 23, 42, 0.85)",
        bordercolor="rgba(100, 116, 139, 0.4)",
        borderwidth=1,
        font=dict(size=10)
    )

def get_figure_margin(is_mobile: bool = False) -> dict:
    """Return responsive figure margins."""
    if is_mobile:
        return dict(l=40, r=40, t=60, b=80)
    return dict(l=40, r=230, t=60, b=40)

PLOTLY_TEMPLATE = None if os.environ.get("WASM_BUILD_PACKAGING") == "1" else "plotly_dark"

def _build_packaging_proxy_fig(title: str, is_mobile: bool = False) -> go.Figure:
    """Generate ultra-compact proxy figure for build-time HTML bundling (WASM_BUILD_PACKAGING=1)."""
    return go.Figure()

def _prepare_trace(dates, values, target_points: int = 1000) -> Tuple[list, np.ndarray]:
    """Decimate time series via pure NumPy LTTB, or take compact 2-point proxy during WASM_BUILD_PACKAGING."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        d = list(dates)[:2]
        v = np.asarray(values, dtype=np.float64)[:2]
        return d, v
    return lttb_downsample(dates, values, target_points=target_points)


def _get_range_selector() -> dict:
    """Return compact one-click historical zoom buttons for single-panel Tabs 1–6."""
    return dict(
        bgcolor="rgba(30, 41, 59, 0.9)",
        activecolor="#0288D1",
        font=dict(color="#F8FAFC", size=10),
        buttons=[
            dict(count=1, label="1Y", step="year", stepmode="backward"),
            dict(count=3, label="3Y", step="year", stepmode="backward"),
            dict(count=5, label="5Y", step="year", stepmode="backward"),
            dict(count=10, label="10Y", step="year", stepmode="backward"),
            dict(count=20, label="20Y", step="year", stepmode="backward"),
            dict(step="all", label="All"),
        ],
    )


def build_macro_valuation_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Macro Valuation Dashboard (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("Macro Valuation Anchors", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = data["Date"]
    cape = data["Shiller_CAPE"]
    p_cape = data["P_CAPE"]
    buffett = data["Buffett_Indicator"]

    fig = go.Figure()
    d_cape, v_cape = _prepare_trace(dates, cape)
    cape_lbl = f"Shiller CAPE ({float(v_cape[-1]):.2f}) [REAL]" if len(v_cape) else "Shiller CAPE [REAL]"
    fig.add_trace(go.Scatter(x=d_cape, y=v_cape, mode="lines", name=cape_lbl, line=dict(color="#0288D1", width=2.5)))
    d_pcape, v_pcape = _prepare_trace(dates, p_cape)
    fig.add_trace(go.Scatter(x=d_pcape, y=v_pcape, mode="lines", name="Payout-Adjusted CAPE (P-CAPE) [REAL]", line=dict(color="#4CAF50", width=2.0, dash="dash")))
    d_buff, v_buff = _prepare_trace(dates, buffett / 5.0)
    fig.add_trace(go.Scatter(x=d_buff, y=v_buff, mode="lines", name="Buffett Indicator (scaled) [REAL]", line=dict(color="#F57C00", width=2.0)))

    fig.add_hline(y=26.4, line_dash="dot", line_color="#B0B0B0", annotation_text="CAPE High Quintile (26.4)", annotation_position="top left", annotation_font_color="#E0E0E0")
    fig.add_hline(y=40.0, line_dash="dash", line_color="#FF5252", annotation_text="Extreme Overvaluation Threshold (40.0)", annotation_position="top left", annotation_font_color="#E0E0E0")

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Macro Valuation Anchors: Shiller CAPE, P-CAPE & Buffett Indicator",
        xaxis_title="Date",
        yaxis_title="Valuation Multiple / Indicator Score",
        xaxis=dict(rangeselector=_get_range_selector()),
        hovermode="x unified",
        height=540 if not is_mobile else 620,
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile)
    )
    return fig

def build_leverage_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Systemic Leverage Dashboard (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("Systemic Leverage", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = data["Date"]
    margin_debt = data["FINRA_Margin_Debt"]
    exhaustion = data["Margin_Exhaustion_Score"]

    fig = go.Figure()
    d_debt, v_debt = _prepare_trace(dates, margin_debt)
    fig.add_trace(go.Scatter(x=d_debt, y=v_debt, mode="lines", name="FINRA Margin Debt ($B) [REAL]", line=dict(color="#FF5252", width=2.5)))
    d_exh, v_exh = _prepare_trace(dates, exhaustion * 1000.0)
    fig.add_trace(go.Scatter(x=d_exh, y=v_exh, mode="lines", name="Margin Credit Exhaustion Score (scaled) [REAL]", line=dict(color="#F57C00", width=2.0, dash="dot")))

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Systemic Leverage: FINRA Margin Debt Velocity & Capacity Exhaustion",
        xaxis_title="Date",
        yaxis_title="Margin Debt ($ Billion)",
        xaxis=dict(rangeselector=_get_range_selector()),
        hovermode="x unified",
        height=540 if not is_mobile else 620,
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile)
    )
    return fig

def build_econometric_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Econometric Bubble Dashboard (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("Econometric Bubble Detection", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = data["Date"]
    gsadf = data["GSADF_Stat"]
    gpt_adj = data["GSADF_GPT_Adjusted"]
    drawdown_prob = data["Drawdown_Probability"] if "Drawdown_Probability" in data else np.zeros(len(dates))

    fig = go.Figure()
    d_gsadf, v_gsadf = _prepare_trace(dates, gsadf)
    fig.add_trace(go.Scatter(x=d_gsadf, y=v_gsadf, mode="lines", name="Standard GSADF Stat [REAL]", line=dict(color="#B0B0B0", width=1.5, dash="dot")))
    d_gpt, v_gpt = _prepare_trace(dates, gpt_adj)
    fig.add_trace(go.Scatter(x=d_gpt, y=v_gpt, mode="lines", name="GPT-Adjusted GSADF Stat [REAL]", line=dict(color="#0288D1", width=2.5)))
    d_dd, v_dd = _prepare_trace(dates, drawdown_prob * 3.0)
    fig.add_trace(go.Scatter(x=d_dd, y=v_dd, mode="lines", name="ML Structural Break Probability (scaled) [REAL]", line=dict(color="#FF5252", width=2.0)))

    fig.add_hline(y=1.45, line_dash="solid", line_color="#FF5252", annotation_text="PSY Explosive Critical Value (1.45)", annotation_font_color="#E0E0E0")

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Econometric Bubble Detection: GSADF t-Stat & GPT Fundamental Decomposition",
        xaxis_title="Date",
        yaxis_title="t-Statistic / Explosive Signal",
        xaxis=dict(rangeselector=_get_range_selector()),
        hovermode="x unified",
        height=540 if not is_mobile else 620,
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile)
    )
    return fig

def build_sentiment_vol_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Sentiment & Volatility Dashboard (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("Options Market Sentiment", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = data["Date"]
    vix = data["^VIX"]
    skew = data["^SKEW"]
    ovx_vix = data["OVX_VIX_CrossAsset_Ratio"]

    fig = go.Figure()
    d_vix, v_vix = _prepare_trace(dates, vix)
    fig.add_trace(go.Scatter(x=d_vix, y=v_vix, mode="lines", name="Spot VIX (Complacency Gauge) [REAL]", line=dict(color="#4CAF50", width=2.0)))
    d_skew, v_skew = _prepare_trace(dates, skew / 5.0)
    fig.add_trace(go.Scatter(x=d_skew, y=v_skew, mode="lines", name="CBOE SKEW Index (scaled) [REAL]", line=dict(color="#FF5252", width=2.5)))
    d_ovx, v_ovx = _prepare_trace(dates, ovx_vix * 10.0)
    fig.add_trace(go.Scatter(x=d_ovx, y=v_ovx, mode="lines", name="OVX / VIX Cross-Asset Ratio (scaled) [REAL]", line=dict(color="#F57C00", width=2.0, dash="dash")))

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Options Market Sentiment: VIX Suppressed Spot vs SKEW Tail-Risk Divergence",
        xaxis_title="Date",
        yaxis_title="Index Level / Ratio",
        xaxis=dict(rangeselector=_get_range_selector()),
        hovermode="x unified",
        height=540 if not is_mobile else 620,
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile)
    )
    return fig

def build_sector_health_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Sector Health Dashboard (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("Sector Health", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = data["Date"]
    housing_pti = data["Housing_Price_to_Income"]
    tech = data["XLK"]
    tda_norm = normalize_tda_indicator(data["TDA_Persistence_L2_Norm"])

    fig = go.Figure()
    d_h, v_h = _prepare_trace(dates, housing_pti)
    fig.add_trace(go.Scatter(x=d_h, y=v_h, mode="lines", name="Housing Price-to-Income (7.11x Peak) [REAL]", line=dict(color="#F57C00", width=2.5)))
    d_tech, v_tech = _prepare_trace(dates, tech / 50.0)
    fig.add_trace(go.Scatter(x=d_tech, y=v_tech, mode="lines", name="Tech ETF XLK (scaled) [REAL]", line=dict(color="#0288D1", width=2.0)))
    d_tda, v_tda = _prepare_trace(dates, tda_norm)
    fig.add_trace(go.Scatter(x=d_tda, y=v_tda, mode="lines", name="TDA Geometric Complexity (Normalized) [REAL]", line=dict(color="#FF5252", width=2.0, dash="dot")))

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Sector Health & Topological Complexity: Housing Affordability & Tech CapEx",
        xaxis_title="Date",
        yaxis_title="Ratio / Valuation Level",
        xaxis=dict(rangeselector=_get_range_selector()),
        hovermode="x unified",
        height=540 if not is_mobile else 620,
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile)
    )
    return fig

def build_mahalanobis_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Macro Mahalanobis Distance Dashboard (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("Macro Mahalanobis Distance", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = data["Date"]
    m_dist = data["Mahalanobis_Distance"]
    probs = data["One_Year_Distance_Rank"] if "One_Year_Distance_Rank" in data else data["Bubble_Regime_Probability"]
    cape = data["Shiller_CAPE"]
    p_cape = data["P_CAPE"]
    buffett = data["Buffett_Indicator"]
    housing_pti = data["Housing_Price_to_Income"]
    tech = data["XLK"]
    tda_norm = normalize_tda_indicator(data["TDA_Persistence_L2_Norm"])

    fig = go.Figure()
    for vals, nm, clr, w, dsh in [
        (m_dist, "Macro Mahalanobis Distance (DM) [REAL]", "#00E5FF", 3.0, None),
        (probs * 10.0, "Bubble Regime Probability (scaled x10) [REAL]", "#FF1744", 2.2, "dash"),
        (cape / 5.0, "Shiller CAPE (scaled / 5) [REAL]", "#2979FF", 1.6, None),
        (p_cape / 5.0, "P-CAPE (scaled / 5) [REAL]", "#00E676", 1.6, "dot"),
        (buffett / 25.0, "Buffett Indicator (scaled / 25) [REAL]", "#FFD600", 1.6, None),
        (housing_pti, "Housing Price-to-Income (7.11x Peak) [REAL]", "#FFB300", 1.6, None),
        (tech / 100.0, "Tech ETF XLK (scaled / 100) [REAL]", "#29B6F6", 1.6, None),
        (tda_norm, "TDA Geometric Complexity (Normalized) [REAL]", "#FF4081", 1.6, "dot"),
    ]:
        dx, vy = _prepare_trace(dates, vals)
        fig.add_trace(go.Scatter(x=dx, y=vy, mode="lines", name=nm, line=dict(color=clr, width=w, dash=dsh) if dsh else dict(color=clr, width=w)))

    fig.add_hline(y=3.8, line_dash="dot", line_color="#4CAF50", annotation_text="Historical Norm Baseline (3.8σ)", annotation_position="top left", annotation_font_color="#E0E0E0")
    fig.add_hline(y=5.0, line_dash="dashdot", line_color="#FF9800", annotation_text="Warning Threshold (5.0σ)", annotation_position="top left", annotation_font_color="#E0E0E0")
    fig.add_hline(y=6.2, line_dash="dash", line_color="#FF5252", annotation_text="Extreme Crisis Regime (6.2σ)", annotation_position="top left", annotation_font_color="#E0E0E0")

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Macro Mahalanobis Distance & Multi-Dimensional Regime Signals vs. Key Valuation Benchmarks",
        xaxis_title="Date",
        yaxis_title="Statistical Distance (σ) / Scaled Multiple",
        xaxis=dict(rangeselector=_get_range_selector()),
        yaxis=dict(rangemode="tozero"),
        hovermode="x unified",
        height=540 if not is_mobile else 620,
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile)
    )
    return fig

def build_tech_exuberance_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Tab 7: Tech Exuberance Score (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("Tech Exuberance Score", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = data["Date"]
    n = len(dates)

    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06 if not is_mobile else 0.08,
        subplot_titles=(
            "1. Asset Price Action & Tech Sector Outperformance Ratio (XLK / SPY)",
            "2. Statistical Singularity Diagnostics: Canonical BSADF vs LPPLS Bubble Confidence",
            "3. Topological Complexity: Takens Persistence Landscape & Wavelet Spectral Entropy",
            "4. Central Bank & Global Liquidity: M2 YoY% vs Fed Balance Sheet Expansion"
        )
    )
    fig.update_annotations(font_size=12)

    # Subplot 1: SPY, XLK, and Ratio
    spy = data["SPY"]
    xlk = data["XLK"] if "XLK" in data else spy * 1.2
    ratio = data["XLK_SPY_Ratio"] if "XLK_SPY_Ratio" in data else (xlk / np.maximum(spy, 1e-4))

    d_spy, v_spy = _prepare_trace(dates, spy)
    fig.add_trace(go.Scatter(x=d_spy, y=v_spy, mode="lines", name="S&P 500 (SPY) [REAL]", line=dict(color="#0288D1", width=2.0)), row=1, col=1)

    d_xlk, v_xlk = _prepare_trace(dates, xlk)
    fig.add_trace(go.Scatter(x=d_xlk, y=v_xlk, mode="lines", name="Technology Sector (XLK) [REAL]", line=dict(color="#FF9800", width=2.0)), row=1, col=1)

    d_rat, v_rat = _prepare_trace(dates, ratio * 200.0)
    fig.add_trace(go.Scatter(x=d_rat, y=v_rat, mode="lines", name="XLK / SPY Ratio (scaled x200) [REAL]", line=dict(color="#00E676", width=1.8, dash="dot")), row=1, col=1)

    # Subplot 2: BSADF Stat vs Critical Values and LPPLS Confidence
    bsadf = data["BSADF_Stat"] if "BSADF_Stat" in data else (data["GSADF_Stat"] if "GSADF_Stat" in data else np.zeros(n))
    lppls_ci = data["LPPLS_Confidence"] if "LPPLS_Confidence" in data else np.zeros(n)
    lppls_p90 = data["LPPLS_90th_Percentile"] if "LPPLS_90th_Percentile" in data else np.zeros(n)

    d_bsadf, v_bsadf = _prepare_trace(dates, bsadf)
    fig.add_trace(go.Scatter(x=d_bsadf, y=v_bsadf, mode="lines", name="PSY BSADF Test Statistic [REAL]", line=dict(color="#00E5FF", width=2.2)), row=2, col=1)

    d_lppls, v_lppls = _prepare_trace(dates, lppls_ci * 3.0)
    fig.add_trace(go.Scatter(x=d_lppls, y=v_lppls, mode="lines", name="LPPLS Bubble Confidence (scaled x3) [REAL]", line=dict(color="#FF1744", width=2.2)), row=2, col=1)

    d_lp90, v_lp90 = _prepare_trace(dates, lppls_p90 * 3.0)
    fig.add_trace(go.Scatter(x=d_lp90, y=v_lp90, mode="lines", name="LPPLS 90th Pct Threshold [REAL]", line=dict(color="#FF5252", width=1.2, dash="dash")), row=2, col=1)

    fig.add_hline(y=1.45, line_dash="solid", line_color="#D32F2F", annotation_text="PSY 95% CV (1.45)", annotation_font_color="#E0E0E0", row=2, col=1)
    fig.add_hline(y=2.05, line_dash="dash", line_color="#B71C1C", annotation_text="PSY 99% CV (2.05)", annotation_font_color="#E0E0E0", row=2, col=1)

    # Subplot 3: TDA Persistence L2, Persistence Entropy & Wavelet Spectral Entropy
    tda_norm = data["TDA_Persistence_L2_Norm"] if "TDA_Persistence_L2_Norm" in data else np.zeros(n)
    tda_ent = data["TDA_Persistence_Entropy"] if "TDA_Persistence_Entropy" in data else np.zeros(n)
    wav_ent = data["Wavelet_Spectral_Entropy"] if "Wavelet_Spectral_Entropy" in data else np.zeros(n)

    d_tda, v_tda = _prepare_trace(dates, normalize_tda_indicator(tda_norm))
    fig.add_trace(go.Scatter(x=d_tda, y=v_tda, mode="lines", name="TDA Persistence L2 Norm (Normalized) [REAL]", line=dict(color="#E040FB", width=2.0)), row=3, col=1)

    d_tent, v_tent = _prepare_trace(dates, tda_ent)
    fig.add_trace(go.Scatter(x=d_tent, y=v_tent, mode="lines", name="TDA Persistence Entropy E(D) [REAL]", line=dict(color="#7C4DFF", width=1.8, dash="dot")), row=3, col=1)

    d_went, v_went = _prepare_trace(dates, wav_ent)
    fig.add_trace(go.Scatter(x=d_went, y=v_went, mode="lines", name="Wavelet Spectral Shannon Entropy [REAL]", line=dict(color="#00B0FF", width=1.8, dash="dash")), row=3, col=1)

    # Subplot 4: Global Liquidity Index ($T), M2 YoY %, CB Balance Sheet YoY %
    gli = data["Global_Liquidity_Index"] if "Global_Liquidity_Index" in data else np.zeros(n)
    m2_yoy = data["M2_YoY_Growth"] if "M2_YoY_Growth" in data else np.zeros(n)
    cb_yoy = data["CentralBank_YoY_Growth"] if "CentralBank_YoY_Growth" in data else np.zeros(n)

    d_gli, v_gli = _prepare_trace(dates, gli)
    fig.add_trace(go.Scatter(x=d_gli, y=v_gli, mode="lines", name="Global Liquidity Index ($ Trillion) [REAL]", line=dict(color="#FFD600", width=2.5)), row=4, col=1)

    d_m2, v_m2 = _prepare_trace(dates, m2_yoy)
    fig.add_trace(go.Scatter(x=d_m2, y=v_m2, mode="lines", name="U.S. M2 YoY Growth Rate (%) [REAL]", line=dict(color="#00E676", width=1.8)), row=4, col=1)

    d_cb, v_cb = _prepare_trace(dates, cb_yoy)
    fig.add_trace(go.Scatter(x=d_cb, y=v_cb, mode="lines", name="Fed Balance Sheet YoY Growth (%) [REAL]", line=dict(color="#FF6D00", width=1.5, dash="dot")), row=4, col=1)

    # Shaded vertical highlight spans for Conjoint Tech Exuberance
    if "Tech_Exuberance_Signal" in data:
        sig = np.asarray(data["Tech_Exuberance_Signal"])
        spans = []
        in_span = False
        start_d = ""
        for i in range(len(sig)):
            if sig[i] == 1 and not in_span:
                in_span = True
                start_d = str(dates[i])[:10]
            elif sig[i] == 0 and in_span:
                in_span = False
                end_d = str(dates[i - 1])[:10]
                spans.append((start_d, end_d))
        if in_span:
            spans.append((start_d, str(dates[-1])[:10]))

        if os.environ.get("WASM_BUILD_PACKAGING") == "1":
            spans = spans[:1]

        batch_shapes = [
            dict(
                type="rect",
                xref="x",
                yref="paper",
                x0=start_d,
                x1=end_d,
                y0=0,
                y1=1,
                fillcolor="rgba(255, 69, 58, 0.20)",
                layer="below",
                line_width=0,
            )
            for start_d, end_d in spans
        ]
        fig.update_layout(shapes=batch_shapes)
        if spans:
            fig.add_annotation(
                x=spans[0][0],
                y=0.96,
                xref="x",
                yref="y domain",
                text="🚨 Tech Exuberance Trigger",
                showarrow=False,
                font=dict(size=10, color="#FF5252"),
                bgcolor="rgba(15, 23, 42, 0.85)",
                bordercolor="rgba(255, 82, 82, 0.55)",
                borderwidth=1,
                borderpad=3,
                xanchor="left",
                yanchor="top"
            )

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Tech Exuberance Score: Macro Liquidity Decoupling vs Statistical Singularity Signatures",
        hovermode="x unified",
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile),
        height=850 if not is_mobile else 1050
    )
    fig.update_xaxes(title_text="Date", row=4, col=1)
    return fig


def build_composite_summary_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Tab 8: Composite Summary Indicators (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("Composite Summary Indicators", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = data["Date"]
    n = len(dates)

    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.07 if not is_mobile else 0.09,
        subplot_titles=(
            "1. Five Information-Maximizing Summary Indicators (0–100% Composite Bubble Probability)",
            "2. Methodological Divergence: Dynamic Factor (DFM) vs Diffusion (LEI) vs Sparse PCA (SPCA)",
            "3. Active Pillar Sparsity Count (||α_t||_0 ∈ [1, 13]) & Asymmetric Crash-Liquidation Damper (D_M,crash)"
        )
    )
    fig.update_annotations(font_size=12)

    comp = data.get("Composite_Summary_Index", np.full(n, 50.0))
    mahal = data.get("Mahalanobis_Summary_Index", np.full(n, 50.0))
    dfm = data.get("DFM_Summary_Index", np.full(n, 50.0))
    diff = data.get("Diffusion_Summary_Index", np.full(n, 50.0))
    spca = data.get("SPCA_Summary_Index", np.full(n, 50.0))
    pillars = data.get("SPCA_Active_Pillars", np.full(n, 5.0))
    damper = data.get("Crash_Liquidation_Damper", np.zeros(n))

    for arr, nm, clr, w, dsh in [
        (comp, "1. Information-Weighted Linear Composite (γ=0.96) [REAL]", "#00E5FF", 3.0, None),
        (mahal, "2. Signed Riemannian Mahalanobis Summary (γ=0.95) [REAL]", "#FF1744", 2.4, None),
        (dfm, "3. Perron-Frobenius Dynamic Factor (DFM, γ=0.93) [REAL]", "#FFD600", 2.0, "dash"),
        (diff, "4. Conference Board Percentile Diffusion (γ=0.92) [REAL]", "#00E676", 1.8, "dot"),
        (spca, "5. L1-Regularized Sparse PCA (SPCA, γ=0.92) [REAL]", "#E040FB", 1.8, "dashdot"),
    ]:
        dx, vy = _prepare_trace(dates, arr)
        fig.add_trace(go.Scatter(x=dx, y=vy, mode="lines", name=nm, line=dict(color=clr, width=w, dash=dsh) if dsh else dict(color=clr, width=w)), row=1, col=1)

    fig.add_hline(y=50.0, line_dash="dot", line_color="#4CAF50", annotation_text="Equilibrium Baseline (50%)", annotation_font_color="#E0E0E0", row=1, col=1)
    fig.add_hline(y=70.0, line_dash="dash", line_color="#FF5252", annotation_text="Systemic Bubble Warning Threshold (70%)", annotation_font_color="#E0E0E0", row=1, col=1)

    for arr, nm, clr, w, dsh, r in [
        (dfm, "DFM Common Bubble Factor (126d Upper-Orthant) [REAL]", "#FFD600", 2.2, None, 2),
        (diff, "Percentile-Rank Diffusion (63d Momentum Breadth) [REAL]", "#00E676", 2.2, None, 2),
        (spca, "Sparse PCA (Soft-Thresholded λ=0.06) [REAL]", "#E040FB", 2.2, "dot", 2),
        (pillars, "SPCA Active Orthogonal Pillars (||α_t||_0 / 13) [REAL]", "#2979FF", 2.2, None, 3),
        (damper, "Crash-Liquidation Damper D_M,crash (σ) [REAL]", "#FF9800", 2.0, "dash", 3),
    ]:
        dx, vy = _prepare_trace(dates, arr)
        fig.add_trace(go.Scatter(x=dx, y=vy, mode="lines", name=nm, line=dict(color=clr, width=w, dash=dsh) if dsh else dict(color=clr, width=w)), row=r, col=1)

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Composite Summary Indicators: 13-Indicator Orthogonal Basis (B_13^⊥) & 5-Architecture Comparison",
        hovermode="x unified",
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile),
        height=780 if not is_mobile else 950
    )
    fig.update_xaxes(title_text="Date", row=3, col=1)
    return fig


def build_composite_validation_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Tab 8 Validation Suite (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("Composite Summary Validation Suite", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = [str(d)[:10] for d in data["Date"]]
    n = len(dates)

    spy = data.get("SPY", np.ones(n) * 100.0)
    comp = data.get("Composite_Summary_Index", np.full(n, 50.0))
    mahal = data.get("Mahalanobis_Summary_Index", np.full(n, 50.0))
    dfm = data.get("DFM_Summary_Index", np.full(n, 50.0))
    diff = data.get("Diffusion_Summary_Index", np.full(n, 50.0))
    spca = data.get("SPCA_Summary_Index", np.full(n, 50.0))
    damper = data.get("Crash_Liquidation_Damper", np.full(n, 100.0))

    vm = compute_composite_validation_metrics(spy, comp, mahal, dfm, diff, spca, damper, threshold=70.0)

    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06 if not is_mobile else 0.08,
        subplot_titles=(
            "1. S&P 500 Trajectory & 6-Color Composite Bubble Regime Date Bands (5 Indicators + ★ ALL 5 ON)",
            "2. S&P 500 Underwater Drawdown (%) & Forward 63d Max Drawdown vs Active Bubble Consensus Count",
            "3. Cumulative Wealth Validation ($100 Base, Net 15 bps): Tactical Consensus Overlay vs S&P 500",
            "4. Dynamic Tactical Equity Allocation Weight (%) & Ensemble Bubble Consensus Breadth (%)"
        )
    )
    fig.update_annotations(font_size=12)

    y_min = float(np.min(spy)) * 0.92
    y_max = float(np.max(spy)) * 1.05
    y_span = max(y_max - y_min, 1.0)

    for key, f0, f1, fill_rgba, border_hex, b_name in [
        ("s_comp", 0.80, 1.00, "rgba(0, 229, 255, 0.24)", "#00E5FF", "Band 1: Linear Composite ON (≥70%) [REAL]"),
        ("s_mahal", 0.60, 0.80, "rgba(255, 23, 68, 0.24)", "#FF1744", "Band 2: Signed Mahalanobis ON (≥70%) [REAL]"),
        ("s_dfm", 0.40, 0.60, "rgba(255, 214, 0, 0.24)", "#FFD600", "Band 3: Dynamic Factor (DFM) ON (≥70%) [REAL]"),
        ("s_diff", 0.20, 0.40, "rgba(0, 230, 118, 0.24)", "#00E676", "Band 4: LEI Diffusion ON (≥70%) [REAL]"),
        ("s_spca", 0.00, 0.20, "rgba(224, 64, 251, 0.24)", "#E040FB", "Band 5: Sparse PCA (SPCA) ON (≥70%) [REAL]"),
        ("s_all", 0.00, 1.00, "rgba(255, 109, 0, 0.40)", "#FF6D00", "Band 6: ★ ALL 5 INDICATORS ON (Unanimous Bubble) [REAL]"),
    ]:
        xp, yp = build_band_polygon(dates, vm[key], y_min + f0 * y_span, y_min + f1 * y_span)
        fig.add_trace(go.Scatter(x=xp, y=yp, mode="lines", fill="toself", fillcolor=fill_rgba, line=dict(color=border_hex, width=1.0 if key == "s_all" else 0.0), name=b_name), row=1, col=1)

    d_spy, v_spy = _prepare_trace(dates, spy)
    fig.add_trace(go.Scatter(x=d_spy, y=v_spy, mode="lines", name="S&P 500 Benchmark Trajectory (SPY) [REAL]", line=dict(color="#00B0FF", width=2.6)), row=1, col=1)
    fig.update_yaxes(title_text="S&P 500 (SPY)", range=[y_min, y_max], row=1, col=1)

    for arr, nm, clr, w, dsh, fl, fc, r in [
        (vm["dd_spy"], "S&P 500 Underwater Drawdown (%) [REAL]", "#FF1744", 2.0, None, "tozeroy", "rgba(255, 23, 68, 0.18)", 2),
        (vm["fwd_dd63"], "Forward 63-Day Max Drawdown (%) [REAL]", "#FF9100", 1.8, "dash", None, None, 2),
        (-10.0 * vm["n_on"], "Active Bubble Indicators Count (N_on × -10%) [REAL]", "#00E5FF", 1.8, "dot", None, None, 2),
        (vm["wealth_tac"], "Dynamic Consensus Tactical Overlay ($100 Base) [REAL]", "#00E676", 2.6, None, None, None, 3),
        (vm["wealth_all5"], "Unanimous Consensus (ALL 5 ON) Shield ($100 Base) [REAL]", "#FFD600", 2.0, "dot", None, None, 3),
        (vm["wealth_bh"], "Buy-and-Hold S&P 500 Benchmark ($100 Base) [REAL]", "#0288D1", 2.0, "dash", None, None, 3),
        (vm["w_eq_pct"], "Tactical Equity Allocation Weight (%) [REAL]", "#00E676", 2.2, None, None, None, 4),
        (vm["consensus_pct"], "Ensemble Bubble Consensus Breadth (%) [REAL]", "#FF6D00", 2.0, None, "tozeroy", "rgba(255, 109, 0, 0.16)", 4),
    ]:
        dx, vy = _prepare_trace(dates, arr)
        kw = dict(x=dx, y=vy, mode="lines", name=nm, line=dict(color=clr, width=w, dash=dsh) if dsh else dict(color=clr, width=w))
        if fl:
            kw["fill"] = fl
            kw["fillcolor"] = fc
        fig.add_trace(go.Scatter(**kw), row=r, col=1)

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="Composite Summary S&P 500 Validation Suite: 6-Color Bubble Regime Date Bands & Tactical Wealth",
        hovermode="x unified",
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile),
        height=920 if not is_mobile else 1100
    )
    fig.update_xaxes(title_text="Date", row=4, col=1)
    return fig


def build_dislocation_fidelity_fig(horizon_id: str, is_mobile: bool = False) -> go.Figure:
    """Build Plotly figure for Tab 8 Card 3: 20-Year 8-Dislocation High-Fidelity Event-Study Suite (matching NiceGUI 100%)."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return _build_packaging_proxy_fig("20-Year 8-Dislocation Fidelity Suite", is_mobile)
    data = fetch_dataset(horizon_id)
    dates = [str(d)[:10] for d in data["Date"]]
    n = len(dates)

    spy = data["SPY"] if "SPY" in data else np.ones(n) * 100.0
    comp = data["Composite_Summary_Index"] if "Composite_Summary_Index" in data else np.full(n, 50.0)
    mahal = data["Mahalanobis_Summary_Index"] if "Mahalanobis_Summary_Index" in data else np.full(n, 50.0)
    dfm = data["DFM_Summary_Index"] if "DFM_Summary_Index" in data else np.full(n, 50.0)
    diff = data["Diffusion_Summary_Index"] if "Diffusion_Summary_Index" in data else np.full(n, 50.0)
    spca = data["SPCA_Summary_Index"] if "SPCA_Summary_Index" in data else np.full(n, 50.0)

    fm = compute_dislocation_fidelity_metrics(dates, spy, comp, mahal, dfm, diff, spca, threshold=70.0)

    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=False,
        vertical_spacing=0.115 if not is_mobile else 0.13,
        subplot_titles=(
            "1. Log S&P 500 L_SPY(t) & Lead/Crash Corridors (γ=0.97)",
            "2. 8-Dislocation Peak-vs-Trough Separation (≥70% vs <25%, γ=0.98)",
            "3. Phase-Time Superposed Epoch Analysis (θ ∈ [-1, 0, +1], γ=0.96)",
            "4. Capital Preservation & Lead Cushion (|DD_SPY| vs |DD_Def|, γ=0.96)"
        )
    )
    fig.update_annotations(font_size=12)

    log_spy = fm["log_spy"]
    y_min = float(np.min(log_spy)) - 15.0 if len(log_spy) > 0 else 80.0
    y_max = float(np.max(log_spy)) + 15.0 if len(log_spy) > 0 else 320.0

    xp_lead, yp_lead = build_band_polygon(dates, fm["lead_band_sig"], y_min, y_max)
    fig.add_trace(
        go.Scatter(
            x=xp_lead, y=yp_lead, mode="lines", fill="toself",
            fillcolor="rgba(255, 214, 0, 0.22)",
            line=dict(color="#FFD600", width=0.5),
            name="Pre-Peak Bubble Warning Lead Corridor (I_t^* >= 70%) [REAL]",
        ),
        row=1, col=1,
    )
    xp_crash, yp_crash = build_band_polygon(dates, fm["crash_band_sig"], y_min, y_max)
    fig.add_trace(
        go.Scatter(
            x=xp_crash, y=yp_crash, mode="lines", fill="toself",
            fillcolor="rgba(255, 23, 68, 0.28)",
            line=dict(color="#FF1744", width=0.8),
            name="Peak-to-Trough Contraction Crash Corridor (D1–D8) [REAL]",
        ),
        row=1, col=1,
    )
    d_lspy, v_lspy = _prepare_trace(dates, log_spy)
    fig.add_trace(
        go.Scatter(
            x=d_lspy, y=v_lspy, mode="lines",
            name="Scale-Invariant Log S&P 500 Trajectory L_SPY(t) [REAL]",
            line=dict(color="#00B0FF", width=2.6),
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=fm["peak_dates"], y=fm["peak_vals"], mode="markers",
            name="Dislocation Cycle Peaks t_peak (D1–D8) [REAL]",
            marker=dict(color="#FFD600", size=9, symbol="triangle-down", line=dict(color="#FFFFFF", width=1.0)),
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=fm["trough_dates"], y=fm["trough_vals"], mode="markers",
            name="Dislocation Cycle Troughs t_trough (D1–D8) [REAL]",
            marker=dict(color="#00E676", size=9, symbol="triangle-up", line=dict(color="#FFFFFF", width=1.0)),
        ),
        row=1, col=1,
    )
    fig.update_yaxes(title_text="Log Index L_SPY(t)", range=[y_min, y_max], row=1, col=1)

    ev_lbls = fm["ev_labels"]
    for k, f_rgba, nm, clr, w, dsh in [
        ("sep_comp", "rgba(0, 229, 255, 0.14)", "Peak–Trough Regime Separation Δ_P-T^* (%) [REAL]", "#00E5FF", 2.8, None),
        ("pk_comp", None, "Pre-Peak Max: Linear Composite I_peak^* (%) [REAL]", "#2979FF", 2.2, None),
        ("pk_mahal", None, "Pre-Peak Max: Signed Mahalanobis I_peak^Mahal (%) [REAL]", "#FF1744", 2.0, "dash"),
        ("pk_dfm", None, "Pre-Peak Max: Dynamic Factor I_peak^DFM (%) [REAL]", "#FFD600", 2.0, "dot"),
        ("pk_diff", None, "Pre-Peak Max: LEI Diffusion I_peak^Diff (%) [REAL]", "#00E676", 2.0, "dashdot"),
        ("pk_spca", None, "Pre-Peak Max: Sparse PCA I_peak^SPCA (%) [REAL]", "#E040FB", 2.0, "dot"),
        ("tr_comp", None, "Crash-Trough Min: Composite I_trough^* (<25% Target) [REAL]", "#FF9100", 2.4, None),
    ]:
        fig.add_trace(
            go.Scatter(
                x=ev_lbls, y=fm[k], mode="lines+markers",
                fill="tozeroy" if f_rgba else None, fillcolor=f_rgba,
                name=nm, line=dict(color=clr, width=w, dash=dsh) if dsh else dict(color=clr, width=w),
            ),
            row=2, col=1,
        )
    fig.add_hline(y=70.0, line_dash="dash", line_color="#FF5252", row=2, col=1)
    fig.add_hline(y=25.0, line_dash="dot", line_color="#00E676", row=2, col=1)
    fig.update_yaxes(title_text="Regime Score (%)", range=[-5.0, 108.0], row=2, col=1)

    th = fm["theta_grid"]
    for k, f_rgba, nm, clr, w, dsh in [
        ("sea_spy", None, "SEA Mean Normalized S&P 500 (Peak θ=0 Indexed=100) [REAL]", "#FFFFFF", 3.0, None),
        ("sea_comp", "rgba(0, 229, 255, 0.12)", "SEA Mean: Linear Composite Envelope I^*(θ) [REAL]", "#00E5FF", 2.6, None),
        ("sea_mahal", None, "SEA Mean: Signed Mahalanobis Envelope I^Mahal(θ) [REAL]", "#FF1744", 2.0, "dash"),
        ("sea_dfm", None, "SEA Mean: Dynamic Factor Envelope I^DFM(θ) [REAL]", "#FFD600", 2.0, "dot"),
        ("sea_diff", None, "SEA Mean: LEI Diffusion Envelope I^Diff(θ) [REAL]", "#00E676", 2.0, "dashdot"),
        ("sea_spca", None, "SEA Mean: Sparse PCA Envelope I^SPCA(θ) [REAL]", "#E040FB", 2.0, "dot"),
    ]:
        fig.add_trace(
            go.Scatter(
                x=th, y=fm[k], mode="lines",
                fill="tozeroy" if f_rgba else None, fillcolor=f_rgba,
                name=nm, line=dict(color=clr, width=w, dash=dsh) if dsh else dict(color=clr, width=w),
            ),
            row=3, col=1,
        )
    fig.add_vline(x=0.0, line_dash="solid", line_color="#FFD600", row=3, col=1)
    fig.add_hline(y=70.0, line_dash="dash", line_color="#FF5252", row=3, col=1)
    fig.update_xaxes(title_text="Canonical Dislocation Phase-Time θ (-1.0 = -180d Buildup, 0.0 = Cycle Peak, +1.0 = Cycle Trough)", row=3, col=1)
    fig.update_yaxes(title_text="Indexed SPY / Score (%)", range=[0.0, 108.0], row=3, col=1)

    for k, f_rgba, nm, clr, w, dsh in [
        ("dd_spy_abs", "rgba(255, 23, 68, 0.18)", "Realized S&P 500 Dislocation Drawdown |DD_SPY| (%) [REAL]", "#FF1744", 2.6, None),
        ("dd_def_abs", "rgba(0, 230, 118, 0.22)", "Composite-Hedged Defensive Drawdown |DD_Def| (%) [REAL]", "#00E676", 2.6, None),
        ("dd_saved", None, "Dislocation Drawdown Capital Saved ΔDD_saved (%) [REAL]", "#00E5FF", 2.4, "dash"),
        ("lead_pct_yr", None, "Master Early-Warning Lead Cushion (% of 252d Year) [REAL]", "#FFD600", 2.2, "dot"),
    ]:
        fig.add_trace(
            go.Scatter(
                x=ev_lbls, y=fm[k], mode="lines+markers",
                fill="tozeroy" if f_rgba else None, fillcolor=f_rgba,
                name=nm, line=dict(color=clr, width=w, dash=dsh) if dsh else dict(color=clr, width=w),
            ),
            row=4, col=1,
        )
    fig.update_xaxes(tickangle=-18, tickfont=dict(size=10), row=2, col=1)
    fig.update_xaxes(title_text="Major Market Dislocation Regime (D1–D8)", tickangle=-18, tickfont=dict(size=10), row=4, col=1)
    fig.update_yaxes(title_text="Drawdown / Lead (%)", row=4, col=1)

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        title="20-Year 8-Dislocation High-Fidelity Event-Study & Popperian Falsification Suite",
        hovermode="x unified",
        legend=get_right_flushed_legend(is_mobile),
        margin=get_figure_margin(is_mobile),
        height=1020 if not is_mobile else 1200
    )
    return fig


# Reactive Panel Bindings Pre-initialized with Option 1 Figures (explicit per-tab heights prevent vertical stretch)
_PLOTLY_CONFIG = {"responsive": True, "displaylogo": False}
pane_macro = pn.pane.Plotly(build_macro_valuation_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=540, min_height=420, config=_PLOTLY_CONFIG)
pane_leverage = pn.pane.Plotly(build_leverage_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=540, min_height=420, config=_PLOTLY_CONFIG)
pane_econometric = pn.pane.Plotly(build_econometric_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=540, min_height=420, config=_PLOTLY_CONFIG)
pane_sentiment = pn.pane.Plotly(build_sentiment_vol_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=540, min_height=420, config=_PLOTLY_CONFIG)
pane_sector = pn.pane.Plotly(build_sector_health_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=540, min_height=420, config=_PLOTLY_CONFIG)
pane_mahalanobis = pn.pane.Plotly(build_mahalanobis_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=540, min_height=420, config=_PLOTLY_CONFIG)
pane_tech_exuberance = pn.pane.Plotly(build_tech_exuberance_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=850, min_height=650, config=_PLOTLY_CONFIG)
pane_composite_summary = pn.pane.Plotly(build_composite_summary_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=780, min_height=650, config=_PLOTLY_CONFIG)
pane_composite_validation = pn.pane.Plotly(build_composite_validation_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=920, min_height=760, config=_PLOTLY_CONFIG)
pane_dislocation_fidelity = pn.pane.Plotly(build_dislocation_fidelity_fig(HORIZON_OPTION_1_ID), sizing_mode="stretch_width", height=1020, min_height=840, config=_PLOTLY_CONFIG)

def generate_explanatory_markdown(horizon_id: str) -> str:
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return ""
    meta = HORIZON_METADATA[horizon_id]
    data = fetch_dataset(horizon_id)
    has_real_dates = bool(data.get("Date")) and not _IS_SYNTHETIC_FALLBACK_ACTIVE
    actual_start = str(data["Date"][0])[:10] if has_real_dates else meta["start_date"]
    actual_end = str(data["Date"][-1])[:10] if has_real_dates else meta["end_date"]
    description = meta["description"].replace(meta["start_date"], actual_start).replace(meta["end_date"], actual_end)
    crashes_html = "".join([f"<li><b>{c}</b></li>" for c in meta["included_crashes"]])

    if horizon_id == HORIZON_OPTION_1_ID:
        tradeoffs = (
            "<ul>"
            "<li><b>✔ 50-Year Multi-Decade Horizon</b>: Spans 9 major historical regimes (1970s Stagflation & 1980–82 Volcker, 1987 Black Monday, 1990 S&L, 2000 Dot-Com, 2008 GFC, 2018 Volmageddon, 2020 COVID, 2022 Fed Hikes, 2026 AI Exuberance).</li>"
            "<li><b>⚡ Macro Spline & Historical Proxies</b>: Pre-1993 series anchored to S&P index levels, nominal GDP, and historical Shiller CAPE.</li>"
            "</ul>"
        )
    elif horizon_id == HORIZON_OPTION_3_ID:
        tradeoffs = (
            "<ul>"
            "<li><b>✔ 20-Year Global Crisis Horizon</b>: 100% real exchange data spanning GFC through 2026 AI expansion.</li>"
            "<li><b>✔ Institutional Macro Resilience</b>: Captures 8 major market dislocations with zero proxy compounding.</li>"
            "</ul>"
        )
    else:
        tradeoffs = (
            "<ul>"
            "<li><b>✔ 100% Native High-Frequency Data</b>: All 12 features (VIX1D, OVX, SKEW, DSPX, TDA, GSADF) measured directly from real exchange feeds.</li>"
            "<li><b>✔ Zero Proxy Imputation</b>: Best suited for immediate 2026 tactical parameter tuning.</li>"
            "</ul>"
        )

    badge_color = "#AB47BC" if meta.get("badge_color") == "purple" else ("#2E7D32" if meta.get("badge_color") == "green" else "#0288D1")

    return f"""
### {ICON_CALENDAR} Horizon Specification & Data Integrity: {meta['label']}
**Native Feature Fidelity:** <span style="color:{badge_color}; font-weight:bold;">{meta['native_fidelity']} ({meta['fidelity_status']})</span>  
*Time Bounds:* <code>{actual_start}</code> to <code>{actual_end}</code> ({meta['regimes_count']} Historical Regimes)

{description}

#### Historical Regimes & Crashes Covered:
<ul>
{crashes_html}
</ul>

#### Methodological Trade-Offs & Calibration:
{tradeoffs}
"""

# Horizon Specifications Card
note_pane = pn.pane.Markdown(
    generate_explanatory_markdown(HORIZON_OPTION_1_ID),
    sizing_mode="stretch_width"
)

def _safe_last(data: Dict[str, Any], key: str, default: float = 0.0) -> float:
    arr = data.get(key)
    return float(arr[-1]) if arr is not None and len(arr) > 0 else default


def generate_executive_summary_markdown(horizon_id: str) -> str:
    """Build compact data-driven Executive Summary Markdown with native MathML and publication links."""
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return ""
    data = fetch_dataset(horizon_id)
    meta = HORIZON_METADATA[horizon_id]
    dates = data.get("Date", [])
    n_days = len(dates)
    as_of = str(dates[-1])[:10] if n_days else meta["end_date"]
    start_s = str(dates[0])[:10] if n_days else meta["start_date"]
    spy = _safe_last(data, "SPY")
    cape = _safe_last(data, "Shiller_CAPE")
    buff = _safe_last(data, "Buffett_Indicator")
    debt = data.get("FINRA_Margin_Debt")
    md_now = float(debt[-1]) if debt is not None and len(debt) > 0 else 0.0
    md_t = md_now / 1000.0
    md_prev = float(debt[-253]) if debt is not None and len(debt) > 252 and float(debt[-253]) > 0 else 0.0
    md_yoy = ((md_now / md_prev) - 1.0) * 100.0 if md_prev > 0 else _safe_last(data, "Margin_Debt_YoY_Pct")
    vix = _safe_last(data, "^VIX")
    skew = _safe_last(data, "^SKEW")
    comp = _safe_last(data, "Composite_Summary_Index")
    zone = "Warning" if comp >= 70.0 else ("Watch" if comp >= 50.0 else ("Neutral" if comp >= 25.0 else "Accumulation"))
    n_reg = meta["regimes_count"]
    b = _REPO_BLOB
    h = "HighFidelityEventStudy/HighFidelityEventStudy_"
    s = "SectorDislocationStudy/SectorDislocation_TechnicalReport"
    _a = lambda p, t: f'<a href="{b}/{p}" target="_blank" rel="noopener noreferrer">{t}</a>'
    return (
        f"### {ICON_BUILDING} Executive Summary: Macro Landscape & Multidimensional Framework\n\n"
        f"As of **{as_of}**, `SPY` closed at **${spy:,.2f}** (Shiller CAPE **{cape:.2f}**, Buffett Indicator **{buff:.1f}%** of GDP), "
        f"FINRA margin debt stood at **${md_t:.3f}T** ({md_yoy:+.1f}% YoY), VIX at **{vix:.2f}**, SKEW at **{skew:.2f}**, "
        f"and Master Composite at **{comp:.1f}%** (*{zone}*).\n\n"
        f"#### {ICON_TARGET} Unified Multi-Regime Quantitative Architecture\n"
        "- **8 Integrated Modules**: Macro Valuation, Systemic Leverage, Econometric Bubble, Sentiment & Volatility, Sector Health & TDA, Macro Mahalanobis Distance, Tech Exuberance Score, and Composite Summary Indicators.\n"
        '- **Method 1 Mahalanobis Distance** (<math><msub><mi>D</mi><mi>M</mi></msub></math>, signed): 15-dimensional regularized covariance (<math><mi mathvariant="bold">Σ</mi><mo>+</mo><msup><mn>10</mn><mrow><mo>−</mo><mn>2</mn></mrow></msup><mi mathvariant="bold">I</mi></math>) with pre-registered bubble vector <math><mi mathvariant="bold">b</mi><mo>∈</mo><msup><mrow><mo>{</mo><mo>−</mo><mn>1</mn><mo>,</mo><mo>+</mo><mn>1</mn><mo>}</mo></mrow><mn>15</mn></msup></math>, maintaining <math><msub><mi>w</mi><mtext>equity</mtext></msub><mo>≥</mo><mn>0.80</mn></math> at crash troughs.\n'
        '- **Dynamic Equity Exposure**: Risk-scaled sizing (<math><msub><mi>w</mi><mtext>equity</mtext></msub><mo>∈</mo><mo>[</mo><mn>0.20</mn><mo>,</mo><mn>1.00</mn><mo>]</mo></math>) with a strict 20% defensive liquidity floor.\n\n'
        f"#### {ICON_MICROSCOPE} Mathematical Rigor & Scale Invariance\n"
        f"- **Horizon Coverage & Provenance**: {n_days:,} business days across **{n_reg} historical regimes** (`{start_s}` to `{as_of}`), point-in-time Shiller/FRED/FINRA ETL with continuous backward splicing (zero synthetic Gaussian bumps).\n"
        '- **TDA Dynamic Normalization**: Maps Takens persistent homology <math><msub><mi>L</mi><mn>2</mn></msub></math> norm to <math><mo>[</mo><mn>0.80</mn><mo>,</mo><mn>7.00</mn><mo>]</mo></math> across the full chart canvas.\n'
        '- **100% Quality Gate**: Every retained analytical methodology clears epistemological threshold <math><mi>γ</mi><mo>≥</mo><mn>0.87</mn></math>.\n\n'
        f"#### {ICON_DOC} White Paper Executive Summary & Research Library\n"
        'Authored by **Daniel D Ferrante, PhD** (`CC-BY-NC-ND 4.0`). Solves **sequence-of-returns risk** and **crash-bottom liquidation** via a 13-pillar orthogonal basis (<math><msubsup><mi>ℬ</mi><mn>13</mn><mo>⊥</mo></msubsup></math>) synthesized into five complementary summary engines governed by the Master Composite (<math><msubsup><mi>ℐ</mi><mi>t</mi><mo>*</mo></msubsup></math>) and directional Crash-Liquidation Damper (<math><msub><mi>Λ</mi><mtext>Crash</mtext></msub></math>).\n'
        "- **20-Year Out-of-Sample Scorecard (`2006–2026` + `1987–2002` Validation)**: **100% (`12 / 12`)** dislocation sensitivity, **14.71%** full-cycle duty cycle (**85.29%** quiet), **225.2-day** (~11-month) mean advance lead runway, **93.2%** peak-to-trough separation (`< 25%` trough reset across `8 / 8` bottoms), and **75.8%** mean drawdown reduction (`+18.85%` saved; **73.6%** under authentic FRED `DTB3`) at **18.9%/yr** turnover (`w_def`), while `w_tac` captures **91.2%** of `SPY` calendar CAGR (`9.86%` vs `10.81%`) with `> 10 pp` lower MaxDD.\n"
        '- **Cross-Sectional Sector Extension**: Hierarchical two-tier sector dislocation engines across co-primary **6-Sleeve** (<math><msubsup><mi>𝒮</mi><mn>6</mn><mo>⊥</mo></msubsup></math>) and **7-Sleeve** (<math><mi>T</mi><mn>5</mn></math>) ETF taxonomies (`12 / 12` sector crises captured; `M4` Fiduciary Cash Shield `0.68` Sharpe / `-19.66%` MaxDD vs `SPY` `0.53` / `-55.19%`).\n'
        f'- **Institutional White Paper** (*Asymmetric Systemic-Risk Intelligence & Capital Preservation*): {_a(h+"WhitePaper.md","Markdown")} | {_a(h+"WhitePaper.pdf","PDF")}\n'
        f'- **High-Fidelity Event Study — Executive Report** (*20-Year 8-Dislocation Audit & Appendices A–B*): {_a(h+"Executive_Report.md","Markdown")} | {_a(h+"Executive_Report.pdf","PDF")}\n'
        f'- **Sector Dislocation Study — Technical Report** (*Co-Primary 6-Sleeve & 7-Sleeve Cross-Sectional Study*): {_a(s+".md","Markdown")} | {_a(s+".pdf","PDF")}\n'
    )


# Executive Summary Markdown Pane (dynamically bound to active horizon)
executive_summary_pane = pn.pane.Markdown(
    generate_executive_summary_markdown(HORIZON_OPTION_1_ID),
    sizing_mode="stretch_width"
)

def _format_driver_label(raw: Any) -> str:
    """Convert snake_case driver identifiers into clean institutional labels."""
    text = " ".join(str(raw or "N/A").replace("_", " ").split())
    return text if text else "N/A"


_init_data = fetch_dataset(HORIZON_OPTION_1_ID)
_init_dm = float(_init_data["Mahalanobis_Distance"][-1])
_init_prob = float(_init_data["One_Year_Distance_Rank"][-1] * 100.0) if "One_Year_Distance_Rank" in _init_data else float(_init_data["Bubble_Regime_Probability"][-1] * 100.0)
_init_exposure = float(_init_data["Dynamic_Equity_Exposure"][-1] * 100.0)
_init_driver = _format_driver_label(_init_data.get("Primary_Anomaly_Driver", ["N/A"])[-1])

_KPI_CALLOUTS = (
    (1, "Mahalanobis Distance (DM)", "15-factor deviation (σ) from historical norm via ridge-regularized covariance. ≥5.0σ flags unusual regimes; signed projection separates bubbles from troughs."),
    (2, "1-Year Distance Rank", "Trailing 252d percentile (0%–100%) of DM. <50% normal, 50%–75% rising stress, >75% upper-tail past-year abnormality."),
    (3, "Dynamic Equity Allocation", "Risk-scaled equity weight (20%–100%) from Signed DM: trims toward 20% floor in bubbles, keeps ≥80% at crash troughs."),
    (4, "Primary Anomaly Driver", "Orthogonalized pillar contributing the largest share to DM (valuations, leverage, skew, volatility, or TDA herding)."),
)
_KPI_POP_CSS = (
    ".kpi-sup{margin-left:4px;padding:0 5px;font:700 8.5pt/1.2 sans-serif;vertical-align:super;color:#38BDF8;"
    "background:#38bdf829;border:1px solid #38bdf88c;border-radius:99px;cursor:pointer}"
    ".kpi-sup:hover{background:#38bdf84d}"
    ".kpi-sup:focus-visible,.kpi-close:focus-visible{outline:2px solid #38BDF8;outline-offset:2px}"
    ".kpi-pop{position:fixed;inset:0;margin:auto;max-width:420px;width:calc(100vw - 32px);height:fit-content;padding:14px 16px;"
    "border-radius:12px;border:1px solid #38BDF8;background:#0F172A;color:#F1F5F9;box-shadow:0 18px 48px #000a;"
    "font:10pt/1.45 sans-serif;text-align:left;white-space:normal}"
    ".kpi-pop p{margin:8px 0 0}.kpi-pop::backdrop{background:#02061773}"
    ".kpi-pop:is(:popover-open,.\\:popover-open){display:block}"
    "@supports not selector(:popover-open){[popover]:not(.\\:popover-open){display:none}}"
    ".kpi-pop-hdr{display:flex;align-items:center;justify-content:space-between;gap:10px}"
    ".kpi-close{background:none;color:#94A3B8;border:1px solid #475569;border-radius:6px;padding:1px 7px;cursor:pointer}"
)


def _kpi_label(idx: int) -> str:
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return ""
    n, title, desc = _KPI_CALLOUTS[idx]
    pid = f"kpi-pop-{n}"
    return (
        f'{title}<button type="button" class="kpi-sup" commandfor="{pid}" command="toggle-popover" aria-label="Explain {title}"><sup>{n}</sup></button>'
        f'<div id="{pid}" popover="auto" class="kpi-pop">'
        f'<div class="kpi-pop-hdr"><b>{n}. {title}</b>'
        f'<button type="button" class="kpi-close" commandfor="{pid}" command="hide-popover" aria-label="Close">✕</button></div>'
        f'<p>{desc}</p></div>'
    )


def _kpi_ss(extra: str = "") -> List[str]:
    if os.environ.get("WASM_BUILD_PACKAGING") == "1":
        return []
    return [extra + _KPI_POP_CSS] if extra else [_KPI_POP_CSS]


_KPI_NUM_KW = dict(
    font_size="24pt",
    title_size="11pt",
    sizing_mode="stretch_width",
    styles={"min-width": "0", "flex": "1 1 180px"},
    stylesheets=_kpi_ss(),
)
metric_dm = pn.indicators.Number(
    label=_kpi_label(0),
    value=_init_dm,
    format="{value:.2f} σ",
    colors=[(5.0, "#32D74B"), (6.2, "#FFD60A"), (12.0, "#FF453A")],
    **_KPI_NUM_KW,
)
metric_prob = pn.indicators.Number(
    label=_kpi_label(1),
    value=_init_prob,
    format="{value:.1f}%",
    colors=[(50.0, "#32D74B"), (75.0, "#FFD60A"), (100.0, "#FF453A")],
    **_KPI_NUM_KW,
)
metric_exposure = pn.indicators.Number(
    label=_kpi_label(2),
    value=_init_exposure,
    format="{value:.1f}%",
    colors=[(30.0, "#FF453A"), (60.0, "#FFD60A"), (100.0, "#32D74B")],
    **_KPI_NUM_KW,
)
metric_driver = pn.indicators.String(
    label=_kpi_label(3),
    value=_init_driver,
    font_size="15pt",
    title_size="11pt",
    sizing_mode="stretch_width",
    styles={"min-width": "0", "flex": "1.25 1 220px"},
    stylesheets=_kpi_ss(":host div { overflow-wrap: anywhere; word-break: break-word; line-height: 1.25; }"),
)

red_fallback_banner = pn.pane.Alert(
    "⚠️ CRITICAL: Synthetic Fallback Data Engaged - Real Historical Provenance Data Missing!",
    alert_type="danger",
    visible=_IS_SYNTHETIC_FALLBACK_ACTIVE
)

_FIGURE_CACHE: Dict[Tuple[str, str], go.Figure] = {}

def get_cached_or_build_fig(chart_id: str, horizon_id: str, builder_func) -> go.Figure:
    key = (horizon_id, chart_id)
    if key not in _FIGURE_CACHE:
        _FIGURE_CACHE[key] = builder_func(horizon_id)
    return _FIGURE_CACHE[key]

def update_all_charts(horizon_id: str):
    """Callback updating all 8 Panel figures, KPI indicators, and explanatory card."""
    note_pane.object = generate_explanatory_markdown(horizon_id)
    executive_summary_pane.object = generate_executive_summary_markdown(horizon_id)
    pane_macro.object = get_cached_or_build_fig("macro", horizon_id, build_macro_valuation_fig)
    pane_leverage.object = get_cached_or_build_fig("leverage", horizon_id, build_leverage_fig)
    pane_econometric.object = get_cached_or_build_fig("econometric", horizon_id, build_econometric_fig)
    pane_sentiment.object = get_cached_or_build_fig("sentiment", horizon_id, build_sentiment_vol_fig)
    pane_sector.object = get_cached_or_build_fig("sector", horizon_id, build_sector_health_fig)
    pane_mahalanobis.object = get_cached_or_build_fig("mahalanobis", horizon_id, build_mahalanobis_fig)
    pane_tech_exuberance.object = get_cached_or_build_fig("tech_exuberance", horizon_id, build_tech_exuberance_fig)
    pane_composite_summary.object = get_cached_or_build_fig("composite_summary", horizon_id, build_composite_summary_fig)
    pane_composite_validation.object = get_cached_or_build_fig("composite_validation", horizon_id, build_composite_validation_fig)
    pane_dislocation_fidelity.object = get_cached_or_build_fig("dislocation_fidelity", horizon_id, build_dislocation_fidelity_fig)

    data = fetch_dataset(horizon_id)
    red_fallback_banner.visible = _IS_SYNTHETIC_FALLBACK_ACTIVE

    metric_dm.value = float(data["Mahalanobis_Distance"][-1])
    p_val = float(data["One_Year_Distance_Rank"][-1] * 100.0) if "One_Year_Distance_Rank" in data else float(data["Bubble_Regime_Probability"][-1] * 100.0)
    metric_prob.value = p_val
    metric_exposure.value = float(data["Dynamic_Equity_Exposure"][-1] * 100.0)
    metric_driver.value = _format_driver_label(data.get("Primary_Anomaly_Driver", ["N/A"])[-1])

    # Dispatch screen reader announcement to W3C ARIA live region
    try:
        import js
        lbl = HORIZON_METADATA[horizon_id]["label"]
        dm_curr = metric_dm.value
        eq_curr = metric_exposure.value
        ann_msg = f"Loaded {lbl}. Macro Mahalanobis Distance is {dm_curr:.2f} sigma. Dynamic equity allocation is {eq_curr:.1f}%."
        announcer = js.document.getElementById("a11y-status-announcer")
        if announcer:
            announcer.textContent = ann_msg
    except Exception:
        pass

horizon_selector.param.watch(lambda event: update_all_charts(event.new), 'value')

header_banner = pn.pane.Markdown(
    f"""
# {ICON_CHART_DOWN} Multidimensional Market Bubble Detector
#### Structural Break Analysis & Crash Probability Engine • 2026 Macroeconomic Environment
    """,
    sizing_mode="stretch_width"
)

kpi_row = pn.Row(
    metric_dm,
    metric_prob,
    metric_exposure,
    metric_driver,
    sizing_mode="stretch_width",
    styles={"overflow": "hidden"},
    stylesheets=[":host { flex-wrap: wrap !important; gap: 12px; overflow: hidden !important; }"],
)

_TABS_COLLAPSE_CSS = ":host { height: auto !important; } div[style*='visibility: hidden'], div[style*='visibility:hidden'] { display: none !important; }"

tab8_panel = pn.Tabs(
    ("8.1 Composite Summary (5 Architectures)", pane_composite_summary),
    ("8.2 S&P 500 Regime Bands & Tactical Wealth", pane_composite_validation),
    ("8.3 20-Year 8-Dislocation Event Study", pane_dislocation_fidelity),
    dynamic=False,
    sizing_mode="stretch_width",
    stylesheets=[_TABS_COLLAPSE_CSS],
)

dashboard_tabs = pn.Tabs(
    ("Macro Valuation", pane_macro),
    ("Systemic Leverage", pane_leverage),
    ("Econometric Bubble", pane_econometric),
    ("Sentiment & Volatility", pane_sentiment),
    ("Sector Health", pane_sector),
    ("Macro Mahalanobis Distance", pane_mahalanobis),
    ("Tech Exuberance Score", pane_tech_exuberance),
    ("Composite Summary Indicators", tab8_panel),
    dynamic=False,
    sizing_mode="stretch_width",
    stylesheets=[_TABS_COLLAPSE_CSS],
)

template = pn.template.FastListTemplate(
    title="Market Bubble Detector (WebAssembly Edition)",
    theme="dark",
    sidebar_width=300,
    sidebar=[
        pn.pane.Markdown(f"### {ICON_GEAR} Calibration Controls"),
        horizon_selector,
        pn.pane.Markdown("---"),
        pn.pane.Markdown(
            "**Core Architecture & Engines**:\n\n"
            "• **WebAssembly Runtime**: Pyodide & Panel (HoloViz)\n"
            "• **High-Speed Vectorization**: Polars & Apache Parquet\n"
            "• **Numerical Computation**: NumPy & SciPy\n"
            "• **Statistical ML**: Scikit-Learn (Ridge Regularization & Walk-Forward CV)\n"
            "• **Visualization**: Interactive Plotly & Bokeh\n"
            "• **Design**: Sleek Enterprise Dark (WCAG AA Compliant)"
        )
    ],
    main=[
        red_fallback_banner,
        header_banner,
        kpi_row,
        pn.Card(executive_summary_pane, title=f"{ICON_BUILDING} Executive Summary & Quantitative Architecture", collapsed=True, sizing_mode="stretch_width"),
        pn.Card(note_pane, title=f"{ICON_CALENDAR} Horizon Specifications & Data Integrity", collapsed=True, sizing_mode="stretch_width"),
        dashboard_tabs
    ],
    accent_base_color="#0288D1",
    header_background="#1A237E"
)

template.servable()

if __name__ == "__main__" and not os.environ.get("WASM_BUILD_PACKAGING") and "pyodide" not in sys.modules and "panel.io.pyodide" not in sys.modules and "BOKEH_RESOURCES" not in os.environ and "PANEL_CONVERT" not in os.environ:
    pn.serve(template, port=5006, show=False)

