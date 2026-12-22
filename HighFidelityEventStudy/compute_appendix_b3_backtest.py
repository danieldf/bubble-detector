"""
Single-Source Generator for Appendix B.3 / White Paper Section 2.4 Backtest Tables.
==================================================================================

Computes Table B.3a / Table 2.1 (all 8 portfolio rows: 1, 2a, 2b, 3a, 3b, 4a, 4b, 5)
and Table B.3b / Table 2.2 (episode-by-episode D1-D8 + 8-event ensemble mean) directly
from `data/provenance/market_data_20yr.parquet` and authentic FRED 3-Month Treasury Bill
rates (`data/provenance/fred_dtb3.csv`).

Uniform Methodological Convention (Option 1A):
- Horizon span: Calendar years `T_cal = (Date_end - Date_start).days / 365.25`.
- CAGR: `(V_end / 100.0) ** (1.0 / T_cal) - 1.0`.
- Annualized Volatility: `std(r_p[1:]) * sqrt(252.0)`.
- Annualized Turnover (%/yr): `(sum(|delta_w|) / T_cal) * 100.0`.
- Sharpe Ratio: Daily arithmetic excess-return Sharpe
  `(mean(r_p[1:] - r_f[1:]) / std(r_p[1:] - r_f[1:])) * sqrt(252.0)`.
- Maximum Drawdown: Running-peak max drawdown `min((V - cummax(V)) / cummax(V))`.
- Friction & Lag: Strict 1-day execution lag, 15 bps turnover cost (`0.0015`), 2% rebalance
  deadband for `w_mahal` and Naive CAPE (reusing `compute_composite_validation_metrics`
  and `compute_dislocation_fidelity_metrics` directly with zero duplicated signal formulas).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import polars as pl

from bubble_detector.config import BASE_DIR, PROVENANCE_DIR
from bubble_detector.data.etl_fred import load_fred_dtb3_series
from bubble_detector.models.composite_summary import (
    DISLOCATIONS_8_20YR,
    causal_ffill_clean,
    compute_composite_validation_metrics,
    compute_dislocation_fidelity_metrics,
    van_herk_rolling_max,
)


def _evaluate_strategy(
    ret_spy: np.ndarray,
    weights: np.ndarray,
    cash_daily: np.ndarray,
    t_cal: float,
    *,
    deadband: float,
    cost_rate: float = 0.0015,
    pre_lagged: bool = False,
) -> Dict[str, float]:
    """Pure-NumPy simulation returning uniform Option 1A performance metrics."""
    n = len(ret_spy)
    val = np.full(n, 100.0, dtype=np.float64)
    port_r = np.zeros(n, dtype=np.float64)
    total_turnover = 0.0
    curr_w = float(weights[0])

    for t in range(1, n):
        target_w = float(weights[t] if pre_lagged else weights[t - 1])
        if abs(target_w - curr_w) >= deadband:
            turn = abs(target_w - curr_w)
            curr_w = target_w
        else:
            turn = 0.0
        total_turnover += turn
        r_t = curr_w * ret_spy[t] + (1.0 - curr_w) * cash_daily[t] - turn * cost_rate
        port_r[t] = r_t
        val[t] = val[t - 1] * (1.0 + r_t)

    cagr = (val[-1] / 100.0) ** (1.0 / t_cal) - 1.0
    ann_vol = float(np.std(port_r[1:]) * np.sqrt(252.0))
    excess = port_r[1:] - cash_daily[1:]
    ex_std = float(np.std(excess))
    sharpe = float((np.mean(excess) / ex_std) * np.sqrt(252.0)) if ex_std > 1e-12 else 0.0
    run_max = np.maximum.accumulate(val)
    max_dd = float(np.min((val - run_max) / run_max) * 100.0)
    ann_turn = (total_turnover / t_cal) * 100.0

    return {
        "final_wealth": round(float(val[-1]), 1),
        "cagr_pct": round(float(cagr * 100.0), 2),
        "ann_vol_pct": round(ann_vol * 100.0, 2),
        "max_dd_pct": round(max_dd, 2),
        "sharpe": round(sharpe, 2),
        "ann_turnover_pct": round(float(ann_turn), 1),
    }


def _compute_w_def(spy: np.ndarray, comp: np.ndarray, threshold: float = 70.0) -> np.ndarray:
    """Exact defensive envelope rule matching compute_dislocation_fidelity_metrics."""
    n = len(spy)
    c_arr = np.clip(causal_ffill_clean(comp.astype(np.float64), 50.0), 0.0, 100.0)
    env180 = van_herk_rolling_max(c_arr, 181)
    cs_spy = np.cumsum(np.insert(spy, 0, 0.0))
    idx_e = np.arange(1, n + 1)
    s50 = np.maximum(0, idx_e - 50)
    ma50 = (cs_spy[idx_e] - cs_spy[s50]) / np.maximum(idx_e - s50, 1)

    w_def = np.ones(n, dtype=np.float64)
    for t in range(1, n):
        if spy[t - 1] < ma50[t - 1] or env180[t - 1] >= threshold:
            w_def[t] = float(np.clip(1.0 - 0.80 * (env180[t - 1] / 100.0), 0.20, 1.00))
    return w_def


def _episode_dd_def(
    w_def: np.ndarray,
    ret_spy: np.ndarray,
    cash_daily: np.ndarray,
    i_pk: int,
    i_tr: int,
) -> float:
    """Exact intra-episode running-peak drawdown matching compute_dislocation_fidelity_metrics."""
    if i_tr <= i_pk:
        return 0.0
    w_seg = 100.0 * np.cumprod(
        1.0
        + w_def[i_pk + 1 : i_tr + 1] * ret_spy[i_pk + 1 : i_tr + 1]
        + (1.0 - w_def[i_pk + 1 : i_tr + 1]) * cash_daily[i_pk + 1 : i_tr + 1]
    )
    w_path = np.insert(w_seg, 0, 100.0)
    run_max = np.maximum.accumulate(w_path)
    return abs(float(np.min((w_path - run_max) / run_max) * 100.0))


def compute_b3_tables(
    df_20yr: pl.DataFrame,
    dtb3_df: pd.DataFrame,
    *,
    cost_rate: float = 0.0015,
    flat_cash_ann: float = 0.04,
) -> Dict[str, Any]:
    """Compute Table B.3a and Table B.3b cleanly from staged 20yr data and FRED DTB3."""
    dates = [str(d)[:10] for d in df_20yr["Date"].to_list()]
    dt_index = pd.to_datetime(dates)
    n = len(dates)
    t_cal = float((dt_index[-1] - dt_index[0]).days / 365.25)

    spy = df_20yr["SPY"].to_numpy().astype(np.float64)
    ret_spy = np.zeros(n, dtype=np.float64)
    ret_spy[1:] = (spy[1:] - spy[:-1]) / spy[:-1]

    # Causal backward as-of merge for authentic FRED DTB3
    aligned_dtb = pd.merge_asof(
        pd.DataFrame({"Date": dt_index}),
        dtb3_df[["Date", "DTB3_Pct"]].sort_values("Date"),
        on="Date",
        direction="backward",
    )
    dtb3_pct = aligned_dtb["DTB3_Pct"].bfill().ffill().to_numpy(dtype=np.float64)
    flat4_daily = np.full(n, flat_cash_ann / 252.0, dtype=np.float64)
    dtb3_daily = (dtb3_pct / 100.0) / 252.0

    # Reuse live Tab 8 Card 2 engine for w_tac
    cv = compute_composite_validation_metrics(
        spy,
        df_20yr["Composite_Summary_Index"].to_numpy(),
        df_20yr["Mahalanobis_Summary_Index"].to_numpy(),
        df_20yr["DFM_Summary_Index"].to_numpy(),
        df_20yr["Diffusion_Summary_Index"].to_numpy(),
        df_20yr["SPCA_Summary_Index"].to_numpy(),
        df_20yr["Crash_Liquidation_Damper"].to_numpy(),
    )
    w_tac = cv["w_eq_pct"] / 100.0

    # Reuse live Tab 6 weights for w_mahal
    w_mahal = df_20yr["Dynamic_Equity_Exposure"].to_numpy().astype(np.float64)

    # Reuse exact Tab 8 Card 3 defensive envelope rule for w_def
    w_def = _compute_w_def(spy, df_20yr["Composite_Summary_Index"].to_numpy().astype(np.float64))

    # Naive CAPE > 30 Cash, < 20 Buy benchmark (matching PortfolioBacktestEngine)
    cape = df_20yr["Shiller_CAPE"].to_numpy().astype(np.float64)
    w_naive = np.ones(n, dtype=np.float64)
    state = 1.0
    for i in range(n):
        if cape[i] > 30.0:
            state = 0.0
        elif cape[i] < 20.0:
            state = 1.0
        w_naive[i] = state

    bh_4 = _evaluate_strategy(ret_spy, np.ones(n), flat4_daily, t_cal, deadband=0.0, cost_rate=cost_rate)
    bh_dtb = _evaluate_strategy(ret_spy, np.ones(n), dtb3_daily, t_cal, deadband=0.0, cost_rate=cost_rate)
    tac_4 = _evaluate_strategy(ret_spy, w_tac, flat4_daily, t_cal, deadband=0.0, cost_rate=cost_rate, pre_lagged=True)
    tac_dtb = _evaluate_strategy(ret_spy, w_tac, dtb3_daily, t_cal, deadband=0.0, cost_rate=cost_rate, pre_lagged=True)
    mahal_4 = _evaluate_strategy(ret_spy, w_mahal, flat4_daily, t_cal, deadband=0.02, cost_rate=cost_rate)
    mahal_dtb = _evaluate_strategy(ret_spy, w_mahal, dtb3_daily, t_cal, deadband=0.02, cost_rate=cost_rate)
    def_4 = _evaluate_strategy(ret_spy, w_def, flat4_daily, t_cal, deadband=0.0, cost_rate=cost_rate, pre_lagged=True)
    def_dtb = _evaluate_strategy(ret_spy, w_def, dtb3_daily, t_cal, deadband=0.0, cost_rate=cost_rate, pre_lagged=True)
    naive_dtb = _evaluate_strategy(ret_spy, w_naive, dtb3_daily, t_cal, deadband=0.02, cost_rate=cost_rate)

    # Parity assertions against live Tab 8 Card 2 and Card 3 engines
    assert abs(tac_4["final_wealth"] - round(float(cv["wealth_tac"][-1]), 1)) <= 0.1, (
        f"w_tac mismatch: {tac_4['final_wealth']} vs {cv['wealth_tac'][-1]:.2f}"
    )

    fid = compute_dislocation_fidelity_metrics(
        dates,
        spy,
        df_20yr["Composite_Summary_Index"].to_numpy(),
        df_20yr["Mahalanobis_Summary_Index"].to_numpy(),
        df_20yr["DFM_Summary_Index"].to_numpy(),
        df_20yr["Diffusion_Summary_Index"].to_numpy(),
        df_20yr["SPCA_Summary_Index"].to_numpy(),
    )

    episodes: List[Dict[str, Any]] = []
    for idx, ev in enumerate(DISLOCATIONS_8_20YR):
        i_pk = next(i for i, d in enumerate(dates) if d >= ev["peak_date"])
        i_tr = next(i for i, d in enumerate(dates) if d >= ev["trough_date"])
        dd_spy = abs((spy[i_tr] - spy[i_pk]) / spy[i_pk] * 100.0)
        dd_4 = _episode_dd_def(w_def, ret_spy, flat4_daily, i_pk, i_tr)
        dd_dtb = _episode_dd_def(w_def, ret_spy, dtb3_daily, i_pk, i_tr)
        assert abs(dd_4 - float(fid["dd_def_abs"][idx])) < 1e-6, (
            f"Episode {ev['id']} flat-4% DD mismatch: {dd_4} vs {fid['dd_def_abs'][idx]}"
        )
        ep_dtb = dtb3_pct[i_pk : i_tr + 1]
        episodes.append({
            "id": ev["id"],
            "name": ev["name"],
            "peak_date": ev["peak_date"],
            "trough_date": ev["trough_date"],
            "dd_spy_pct": round(float(dd_spy), 2),
            "dtb3_mean_pct": round(float(np.mean(ep_dtb)), 2),
            "dtb3_start_pct": round(float(ep_dtb[0]), 2),
            "dtb3_end_pct": round(float(ep_dtb[-1]), 2),
            "dd_def_4pct": round(float(dd_4), 2),
            "dd_def_dtb3": round(float(dd_dtb), 2),
            "saved_4pct": round(float(dd_spy - dd_4), 2),
            "saved_dtb3": round(float(dd_spy - dd_dtb), 2),
        })

    mean_spy = float(np.mean([e["dd_spy_pct"] for e in episodes]))
    mean_d4 = float(np.mean([e["dd_def_4pct"] for e in episodes]))
    mean_dt = float(np.mean([e["dd_def_dtb3"] for e in episodes]))
    mean_s4 = float(np.mean([e["saved_4pct"] for e in episodes]))
    mean_st = float(np.mean([e["saved_dtb3"] for e in episodes]))

    return {
        "metadata": {
            "start_date": dates[0],
            "end_date": dates[-1],
            "n_rows": n,
            "t_cal_years": round(t_cal, 4),
            "cost_bps": 15.0,
            "execution_lag_days": 1,
            "deadband_pct": 2.0,
            "cash_source": "FRED DTB3 (data/provenance/fred_dtb3.csv)",
            "dtb3_20yr_mean_pct": round(float(np.mean(dtb3_pct)), 2),
            "dtb3_latest_date": str(dtb3_df["Date"].iloc[-1])[:10],
            "dtb3_latest_pct": round(float(dtb3_df["DTB3_Pct"].iloc[-1]), 2),
            "annualization_convention": "Calendar years (days / 365.25)",
            "sharpe_convention": "Daily arithmetic excess-return Sharpe * sqrt(252)",
        },
        "table_b3a": {
            "1_spy_bh_4pct": bh_4,
            "1_spy_bh_dtb3": bh_dtb,
            "2a_w_tac_4pct": tac_4,
            "2b_w_tac_dtb3": tac_dtb,
            "3a_w_mahal_4pct": mahal_4,
            "3b_w_mahal_dtb3": mahal_dtb,
            "4a_w_def_4pct": def_4,
            "4b_w_def_dtb3": def_dtb,
            "5_naive_cape_dtb3": naive_dtb,
        },
        "table_b3b": {
            "episodes": episodes,
            "mean": {
                "dd_spy_pct": round(mean_spy, 2),
                "dtb3_20yr_mean_pct": round(float(np.mean(dtb3_pct)), 2),
                "dd_def_4pct": round(mean_d4, 2),
                "dd_def_dtb3": round(mean_dt, 2),
                "saved_4pct": round(mean_s4, 2),
                "saved_dtb3": round(mean_st, 2),
                "dd_reduction_4pct": round((mean_s4 / mean_spy) * 100.0, 1),
                "dd_reduction_dtb3": round((mean_st / mean_spy) * 100.0, 1),
                "dtb3_vs_4pct_delta_pp": round(mean_dt - mean_d4, 2),
            },
        },
    }


def main() -> None:
    parquet_path = PROVENANCE_DIR / "market_data_20yr.parquet"
    out_path = BASE_DIR / "HighFidelityEventStudy" / "appendix_b3_results.json"

    df_20yr = pl.read_parquet(parquet_path)
    dtb3_df = load_fred_dtb3_series(PROVENANCE_DIR)
    results = compute_b3_tables(df_20yr, dtb3_df)

    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
