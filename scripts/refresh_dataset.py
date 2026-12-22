"""
End-to-End Dataset & Artifacts Refresh Orchestrator (`make dataset`).
====================================================================

Executes the full update cycle deterministically in order:
  1. Anchor terminal trading date in `date_horizons.py` and `postprocess_wasm.py` (if `--date` given).
  2. Refresh core provenance (`stage_provenance.py --refresh`) & precompile 50yr/20yr/modern datasets.
  3. Recompute Appendix B.3 / Section 2.4 uniform FRED DTB3 backtest (`appendix_b3_results.json`).
  4. Regenerate 12 High-Fidelity 4K HXGA study plots.
  5. Refresh Sector Dislocation data, empirical study JSON, and 18 4K HUXGA study plots.
  6. Re-concatenate `HighFidelityEventStudy_Executive_Report.md` / `README.md` and compile all 3 Typst PDFs.
  7. Rebuild & postprocess Panel Pyodide WebAssembly bundle (`dist/` & `build/`).
  8. Synchronize `graphify` knowledge graph and print a live terminal telemetry digest.
"""

from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import polars as pl

ROOT_DIR = Path(__file__).resolve().parent.parent


def _run(cmd: list[str], label: str) -> None:
    print(f"\n==> {label}", flush=True)
    env_cmd = cmd
    subprocess.run(env_cmd, cwd=ROOT_DIR, check=True)


def _clamp_weekday(dt: datetime.date) -> datetime.date:
    if dt.weekday() == 5:
        return dt - datetime.timedelta(days=1)
    if dt.weekday() == 6:
        return dt - datetime.timedelta(days=2)
    return dt


def _anchor_terminal_date(target: datetime.date) -> None:
    dh_path = ROOT_DIR / "bubble_detector" / "data" / "date_horizons.py"
    dh_txt = dh_path.read_text(encoding="utf-8")
    new_dh, n1 = re.subn(
        r"_STAGED_TERMINAL_TRADING_DATE\s*=\s*datetime\.date\(\d{4},\s*\d{1,2},\s*\d{1,2}\)",
        f"_STAGED_TERMINAL_TRADING_DATE = datetime.date({target.year}, {target.month}, {target.day})",
        dh_txt,
        count=1,
    )
    if n1 != 1:
        raise RuntimeError(f"Expected 1 _STAGED_TERMINAL_TRADING_DATE assignment in date_horizons.py, got {n1}")
    dh_path.write_text(new_dh, encoding="utf-8")

    pw_path = ROOT_DIR / "bubble_detector" / "ui" / "postprocess_wasm.py"
    pw_txt = pw_path.read_text(encoding="utf-8")
    new_pw, n2 = re.subn(
        r'(except ImportError:\s+return\s+")\d{4}-\d{2}-\d{2}(")',
        rf"\g<1>{target.isoformat()}\g<2>",
        pw_txt,
        count=1,
    )
    if n2 != 1:
        raise RuntimeError(f"Expected 1 fallback date stamp in postprocess_wasm.py, got {n2}")
    pw_path.write_text(new_pw, encoding="utf-8")
    print(f"  Anchored terminal trading date -> {target.isoformat()}")


def _concatenate_executive_report() -> None:
    base = ROOT_DIR / "HighFidelityEventStudy"
    files = sorted(base.glob("0*.md"))
    joined = "\n\n---\n\n".join(f.read_text(encoding="utf-8").strip() for f in files) + "\n"
    (base / "HighFidelityEventStudy_Executive_Report.md").write_text(joined, encoding="utf-8")
    (base / "README.md").write_text(joined, encoding="utf-8")
    print(f"  Re-concatenated {len(files)} sections -> Executive Report & README.md ({len(joined):,} chars)")


def _rebuild_wasm(py: str) -> None:
    dist_dir = ROOT_DIR / "dist"
    build_dir = ROOT_DIR / "build"
    dist_dir.mkdir(parents=True, exist_ok=True)
    build_dir.mkdir(parents=True, exist_ok=True)
    panel_bin = str(Path(py).parent / "panel")
    env = dict(**__import__("os").environ, WASM_BUILD_PACKAGING="1", PYTHONPATH=".")
    subprocess.run(
        [
            panel_bin, "convert", "bubble_detector/ui/panel_dashboard.py",
            "--to", "pyodide", "--requirements", "panel", "bokeh", "plotly", "numpy",
            "--out", "dist/",
        ],
        cwd=ROOT_DIR,
        env=env,
        check=True,
    )
    shutil.move(str(dist_dir / "panel_dashboard.html"), str(dist_dir / "index.html"))
    prov = ROOT_DIR / "data" / "provenance"
    for ext in ("*.parquet", "*.json"):
        for src in prov.glob(ext):
            shutil.copy2(src, dist_dir / src.name)
    subprocess.run([py, "bubble_detector/ui/postprocess_wasm.py"], cwd=ROOT_DIR, env=dict(**__import__("os").environ, PYTHONPATH="."), check=True)
    shutil.copy2(dist_dir / "index.html", build_dir / "index.html")
    shutil.copy2(dist_dir / "sw.js", build_dir / "sw.js")
    size_kb = (dist_dir / "index.html").stat().st_size / 1024.0
    print(f"  WASM bundle ready: dist/index.html ({size_kb:.2f} KB)")


def _print_digest() -> None:
    df20 = pl.read_parquet(ROOT_DIR / "data" / "provenance" / "market_data_20yr.parquet")
    b3 = json.loads((ROOT_DIR / "HighFidelityEventStudy" / "appendix_b3_results.json").read_text(encoding="utf-8"))
    print("\n================ TERMINAL TELEMETRY DIGEST ================")
    print(f"Date:               {str(df20['Date'][-1])[:10]} (20yr N={len(df20):,})")
    print(f"SPY / CAPE / Buff:  ${float(df20['SPY'][-1]):,.2f} / {float(df20['Shiller_CAPE'][-1]):.2f} / {float(df20['Buffett_Indicator'][-1]):.2f}%")
    print(f"FINRA / VIX / SKEW: ${float(df20['FINRA_Margin_Debt'][-1]):,.2f}B / {float(df20['^VIX'][-1]):.2f} / {float(df20['^SKEW'][-1]):.2f}")
    print(f"I* / DM / Driver:   {float(df20['Composite_Summary_Index'][-1]):.2f}% / {float(df20['Mahalanobis_Distance'][-1]):.2f}σ / {df20['Primary_Anomaly_Driver'][-1]}")
    t1 = b3["table_b3a"]["1_spy_bh_dtb3"]
    t4 = b3["table_b3a"]["4b_w_def_dtb3"]
    print(f"B.3a SPY (DTB3):    ${t1['final_wealth']:.1f} | {t1['cagr_pct']:.2f}% CAGR | SR {t1['sharpe']:.2f}")
    print(f"B.3a w_def (DTB3):  ${t4['final_wealth']:.1f} | {t4['cagr_pct']:.2f}% CAGR | SR {t4['sharpe']:.2f} | Turn {t4['ann_turnover_pct']:.1f}%")
    mb = b3["table_b3b"]["mean"]
    print(f"B.3b Mean (DTB3):   SPY {mb['dd_spy_pct']:.2f}% -> Def {mb['dd_def_dtb3']:.2f}% (Saved +{mb['saved_dtb3']:.2f}%, {mb['dd_reduction_dtb3']:.1f}%)")
    print("===========================================================")


def main() -> int:
    parser = argparse.ArgumentParser(description="Refresh all Bubble Detector datasets, plots, PDFs, WASM & graph.")
    parser.add_argument("--date", type=str, default=None, help="Target cutoff date YYYY-MM-DD (clamped to weekday).")
    parser.add_argument("--no-refresh", action="store_true", help="Skip upstream network downloads; rebuild from staged provenance.")
    parser.add_argument("--skip-plots", action="store_true", help="Skip regenerating 4K study plots.")
    parser.add_argument("--skip-pdfs", action="store_true", help="Skip recompiling Typst PDFs.")
    parser.add_argument("--skip-wasm", action="store_true", help="Skip rebuilding Panel Pyodide WASM bundle.")
    parser.add_argument("--skip-graph", action="store_true", help="Skip graphify update.")
    args = parser.parse_args()

    py = sys.executable
    env_py = [py]

    print("[STEP 1/8] Terminal Date Anchor", flush=True)
    if args.date:
        target = _clamp_weekday(datetime.date.fromisoformat(args.date))
        _anchor_terminal_date(target)
    elif not args.no_refresh:
        target = _clamp_weekday(datetime.date.today())
        _anchor_terminal_date(target)
    else:
        print("  Retaining existing staged terminal date (--no-refresh)")

    prov_cmd = env_py + ["stage_provenance.py"] + ([] if args.no_refresh else ["--refresh"])
    _run(prov_cmd, "[STEP 2/8] Provenance ETL & Precompiled Horizons")

    _run(env_py + ["HighFidelityEventStudy/compute_appendix_b3_backtest.py"], "[STEP 3/8] Appendix B.3 / Section 2.4 FRED DTB3 Backtest")

    if not args.skip_plots:
        _run(env_py + ["HighFidelityEventStudy/generate_high_fidelity_plots.py"], "[STEP 4/8] High-Fidelity 4K HXGA Plots (12 PNGs)")
    else:
        print("\n==> [STEP 4/8] Skipped (--skip-plots)")

    if not args.no_refresh:
        _run(env_py + ["SectorDislocationStudy/scripts/stage_sector_data.py"], "[STEP 5a/8] Sector Dislocation Data Staging")
    _run(env_py + ["SectorDislocationStudy/scripts/run_full_sector_study.py"], "[STEP 5b/8] Sector Dislocation Empirical Study")
    if not args.skip_plots:
        _run(env_py + ["SectorDislocationStudy/scripts/generate_sector_4k_plots.py"], "[STEP 5c/8] Sector Dislocation 4K HUXGA Plots (18 PNGs)")

    print("\n==> [STEP 6/8] Re-Concatenate Reports & Compile PDFs", flush=True)
    _concatenate_executive_report()
    if not args.skip_pdfs:
        _run(env_py + ["HighFidelityEventStudy/generate_executive_pdf.py"], "[STEP 6a/8] Executive Report PDF")
        _run(env_py + ["HighFidelityEventStudy/generate_whitepaper_pdf.py"], "[STEP 6b/8] White Paper PDF")
        _run(env_py + ["SectorDislocationStudy/scripts/generate_sector_pdf.py"], "[STEP 6c/8] Sector Dislocation PDF")
    else:
        print("  Skipped PDF compilation (--skip-pdfs)")

    if not args.skip_wasm:
        print("\n==> [STEP 7/8] Rebuild Panel Pyodide WebAssembly Bundle", flush=True)
        _rebuild_wasm(py)
    else:
        print("\n==> [STEP 7/8] Skipped (--skip-wasm)")

    if not args.skip_graph and shutil.which("graphify"):
        _run(["graphify", "update", "."], "[STEP 8/8] Knowledge Graph Sync")
    else:
        print("\n==> [STEP 8/8] Skipped graphify update")

    _print_digest()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
