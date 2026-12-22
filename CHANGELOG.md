# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.9.3] - 2026-12-22

### Updated (2026-12-21 Close-of-Business Data & Documentation Cycle + WASM Visual Polish)
- **Full Provenance & Sector Data Refresh Through `2026-12-21` (Monday Close-of-Business)**:
  - Advanced date anchors in `date_horizons.py`, `etl_fred.py`, `etl_vxo.py`, `postprocess_wasm.py`, `stage_sector_data.py`, and `run_full_sector_study.py`; refreshed FRED, FINRA (`815` rows, latest `$1,360.71B`), Shiller, `gspc_raw.parquet` (`14,365` rows, `^GSPC = 7,349.16`), `yf_quotes_raw.parquet` (`SPY = $731.48`, `XLK = $168.59`, `VIX = 17.00`), and `SectorDislocationStudy` (`XLRE` seam `0.8274%`, `XLC` seam `0.5781% < 3%`).
  - Precompiled `market_data_50yr` (`N = 13,045`), `market_data_20yr` (`N = 5,471` / `5,275` NYSE sessions), and `market_data_modern` (`N = 3,123`) across `data/provenance/`, `build/`, and `dist/` (`0.0` cross-horizon terminal diff).
  - Live `2026-12-21` Master Composite `I* = 29.18%` (`29.2%`, Neutral `25%–50%`, `Λ_Crash = 100.0%`, `0/5` engines `≥ 70%`, `TR wealth = $860.5`); `T5-S1` Compute = `9.7%`, `T5-S2` Consumer `XLY` = `26.5%`.
- **Regenerated 30 4K Study Plots, Reports & Compiled PDFs**:
  - Rebuilt all 12 4K HXGA (`4096×3072`) event-study PNGs, all 18 4K HUXGA (`6400×4800`) sector PNGs, all active Markdown reports (`HighFidelityEventStudy/00..07`, `HighFidelityEventStudy_Executive_Report.md`, `HighFidelityEventStudy/README.md`, `HighFidelityEventStudy_WhitePaper.md`, `SectorDislocation_TechnicalReport.md`, `README.md`), and all 3 institutional Typst PDFs.
- **WASM Visual Polish (`v3.9.3` Release)**:
  - Collapsed inactive Shadow-DOM tab panels (`Tabs` host `590 px <= 640 px` on Tabs 1 & 6), fixed KPI row wrapping & humanized `Primary Anomaly Driver` (`TDA Persistence L2 Norm`), cleared Tab 7 & Tab 8.3 overlaps (mirrored in NiceGUI), ignored `.solomd-sync/`, and pruned 17 unused Bokeh JSON `defs` (`dist/index.html` = `117.32 KB` local / `117.37 KB` CI).

## [3.9.2] - 2026-12-22

### Fixed & Improved (WASM Vertical Aspect-Ratio Fix, Tab 8 Sub-Tabs, Shadow-DOM Responsive Legends & Dual-UI Parity)
- **Eliminated 4.28× Vertical Plot Distortion Across Tabs 1–7 (`bubble_detector/ui/panel_dashboard.py`)**:
  - Switched `dashboard_tabs` and nested `tab8_panel` to `dynamic=True` + `sizing_mode="stretch_width"`, and replaced `sizing_mode="stretch_both"` on all 10 `pn.pane.Plotly` containers with `sizing_mode="stretch_width"` and calibrated explicit heights (`540 px` Tabs 1–6, `850 px` Tab 7, `780 / 920 / 960 px` Tab 8) plus `config={'responsive': True, 'displaylogo': False}`.
  - Converted Tab 8 (`Composite Summary Indicators`) from a `2,660 px` vertical stack into a clean nested 3-sub-tab bar (`8.1 Composite Summary`, `8.2 S&P 500 Regime Bands & Tactical Wealth`, `8.3 20-Year 8-Dislocation Event Study`).
- **Institutional UI/UX & Dual-UI Parity (`panel_dashboard.py`, `dashboard.py`, `postprocess_wasm.py`)**:
  - Defaulted both `Executive Summary` and `Horizon Specifications` cards to `collapsed=True` so the KPI strip and charts appear immediately above the fold, reduced desktop `sidebar_width` to `280 px`, and anchored standalone `Time Bounds` to the true staged dataset terminal date (`2026-11-23`) instead of `datetime.date.today()`.
  - Added unified crosshair tooltips (`hovermode="x unified"`) across all 10 charts and one-click Plotly `rangeselector` quick-zoom buttons (`1Y`, `3Y`, `5Y`, `10Y`, `20Y`, `All`) on single-panel Tabs 1–6 across both NiceGUI (`dashboard.py`) and WASM (`panel_dashboard.py`).
  - Upgraded `handleResponsiveLegends()` and `initHashRouting()` in `postprocess_wasm.py` to recursively pierce open Bokeh/FAST `shadowRoot` trees, trigger `Plotly.Plots.resize` on tab switches / sidebar toggles / resizes, and switch legends to bottom-horizontal whenever actual plot container width `< 820 px`.
- **Expanded Verification & Geometry E2E Gate**:
  - Added unit tests asserting dynamic tabs, nested Tab 8 sub-tabs, exact per-tab heights, `hovermode="x unified"`, `rangeselector`, collapsed cards, and `280 px` sidebar width, and extended `scripts/verify_wasm_e2e.py` to verify live rendered bounding-box heights across Tabs 1, 6, 7, and 8 (`8.1`–`8.3`) in headless Chromium.

## [3.9.1] - 2026-12-22

### Fixed & Hardened (WebAssembly Boot Outage Remediation, Closed Wheel Manifest & HPC Vectorization)
- **P0 Outage Remediation (`bokeh>=3.10.0` vs `bokeh==3.9.2` `micropip` conflict)**:
  - Root cause: `panel==1.9.4` declares unbounded `panel-material-ui>=0.10.0`; non-backtracking `micropip 0.11.0` in Pyodide `v0.29.3` greedily resolved `panel-material-ui==0.18.0` (requiring `bokeh>=3.10.0`).
  - Introduced `bubble_detector/ui/wasm_manifest.py` as the single source of truth for the closed WASM dependency DAG: 24 verified native Pyodide `v0.29.3` packages loaded via a single `pyodide.loadPackage([...])` batch + 11 SHA-256-verified pure-Python wheels (using slim `0.94 MB` Bokeh & `1.14 MB` Panel CDN wheels, cutting wheel download ~74% from `46.8 MB` to `~11.8 MB` and omitting unused `panel-material-ui`) installed via `micropip.install([...], deps=False)` with zero runtime PyPI resolution.
  - Staged same-origin `dist/wheels/*.whl` (`.gitignore`d, synced to `build/wheels/`) with immutable CDN `.whl` fallback (`deps=False`) and explicit post-install import verification.
- **Security, F-String Integrity, Cache Architecture & Boot UX**:
  - Eliminated both `innerHTML` DOM XSS / traceback-corruption sinks in `postprocess_wasm.py` and replaced `js.eval(...)` in `panel_dashboard.py` with direct DOM `textContent` updates.
  - Fixed live Python 3.12+ f-string operator-space corruption in `postprocess_wasm.py` (`tokenize.FSTRING_START`/`FSTRING_END` tracking).
  - Split `sw.js` into two caches (`CACHE_NAME` for app shell + `?d=` JSONs, `CDN_CACHE_NAME` for immutable `.wasm`/`.whl` assets) with aligned `PRECACHE_ASSETS` query strings and clean root template stamping.
  - Deduplicated `<head>` `<script>`/`<link>` tags, removed unused `maplibre-gl.css`, replaced 404 `./favicon.ico` with an inline SVG data URI, fixed Step 2 splash label, added `"Clear Cache & Hard Reload"` recovery button, and replaced silent `except Exception: pass` blocks with explicit error assertions.
- **HPC Vectorization & Parallel Boot**:
  - Added exact $O(N)$ Van Herk / Gil-Werman `van_herk_rolling_max` and `van_herk_forward_min` (`84×–106×` speedup, `0.0` IEEE-754 error) and finite-guarded prefix-sum `lttb_downsample` (`3.3×` speedup, exact parity) across `utils.py`, `composite_summary.py`, and `panel_dashboard.py`.
  - Overlapped `Promise.all` MEMFS JSON prefetch concurrently with `loadPyodide()` and package initialization.
- **Environment Sync, CI Gate & Weekly Canary**:
  - Synced local `.venv` and pins to `panel==1.9.4`, `bokeh==3.9.2`, `plotly==6.9.0`, and `panel-material-ui==0.16.7`.
  - Added `scripts/verify_wasm_e2e.py` (Playwright headless Chromium with `**/pypi.org/**` hard-aborted), wired `pytest` + Playwright E2E into `.github/workflows/deploy.yml`, added weekly `.github/workflows/wasm_canary.yml`, and added `tests/test_wasm_manifest_integrity.py`.

## [3.9.0] - 2026-11-18

### Added
- **Cross-Sectional Sector Dislocation Technical Report (`SectorDislocationStudy/SectorDislocation_TechnicalReport.md` & `.pdf`, `v1.1.0`, 34 Pages)**:
  - Authored and typeset *"Cross-Sectional Sector Dislocation Intelligence: Co-Primary 6-Sleeve & 7-Sleeve Orthogonal Taxonomies, Bifurcated Signal Synthesis & Fiduciary Mapping Mechanics (2006–2026)"* by **Daniel D Ferrante, PhD** under `CC-BY-NC-ND 4.0` Confidential IP protection, enforcing the strict $\gamma \ge 0.87$ epistemological confidence and non-redundancy gate (`96 / 96` orthogonal sleeve/sector pillars passing $\tau_{k,j} \in [0.9258, 0.9963] \ge 0.87$).
  - Established and benchmarked **two co-primary orthogonal sleeve taxonomies** head-to-head across `2006-01-02` to `2026-11-13` ($N = 5,445$ business sessions; `1999-01-01` causal warm-up, $N = 7,271$):
    1. **`S_6^⊥` (Structurally-Anchored Orthogonal 6-Sleeve, $\gamma = 0.96$ — Parsimony & Bear-Rally Defense Leader):** Achieves $R_{1\text{d}}^2 = 0.9272$, $R_{21\text{d}}^2 = 0.9357$, $R_{\text{DD}}^2 = 0.9744$, $\tau_{\min}^{\perp} = 0.9953$, $\eta_{\text{spec}}^{\perp} = 0.9982$, `0` sign flips; `M4` Decoupled Cash Shield delivers **`0.70` Sharpe**, **`0.95` Sortino**, **`9.18%` CAGR (`9.67%` at `4%` cash)**, and **`-19.66%` MaxDD** (`+35.53%` saved vs. `SPY`, Calmar `0.47`), while `M3` Core-Satellite Active Tilt delivers **`10.27%` CAGR (`10.48%` at `4%` cash)** and **`0.63` Sharpe**.
    2. **`T5 / S_7^⊥` (Granular Factor 7-Sleeve Splitting Standalone `XLY`, $\gamma = 0.94$ — Spanning & Attribution Leader):** Splits `S1` into `T5-S1 Compute & Digital (XLK/XLC, 26%)` and `T5-S2 Consumer Discretionary (XLY, 10%)`, lifting spanning to $R_{1\text{d}}^2 = 0.9421$, $R_{21\text{d}}^2 = 0.9516$, and **$R_{\text{DD}}^2 = 0.9820$** ($\tau_{\min} = 0.9694 / 0.9681$), capturing Q4-2021 `XLY` stimulus mania (`97.5%` $\to$ `-36.3%` in 2022) and live Nov 2026 divergence (`Compute 45.3%` vs. `Consumer 61.8%`), while achieving **`0.67` Sharpe** (`-25.11%` MaxDD) on `M4` and **`10.04%` CAGR (`0.61` Sharpe)** on `M3`.
  - Validated `12 / 12` (`100%`) sector dislocation detection (`SD01`–`SD12`, `91.1%` pre-peak mean, `0.25%` trough mean, `90.8%` separation, `217.8d` lead), 2022 `XLE` (`+64.3%`) anti-bubble exemption (`40.3%` Q4-2021 mean `< 70%`), 11-ETF vs. 46-single-stock granularity falsification (`P7` Breadth reworking), and added **`Appendix B: Executive Compendium of Selected Indicators, 20-Year Empirical Performance & Structural Intuition`**.
- **18 Ultra-High-Resolution 4K HUXGA (`6400 × 4800`, 4:3 Aspect Ratio) Visual Artifacts**:
  - Generated and verified `9` white-theme + `9` black-theme `6400 × 4800` PNGs (`01` Taxonomy Pareto Frontier, `02` Multi-Sector Trajectories, `03` 12-Event Popperian Matrix, `04` ETFs vs. Single Stocks, `05` Dual-Taxonomy Portfolio Wealth & Drawdowns, `06` 8-Pillar Coalition Anatomy, `07` Sector Homotopic Phase-Time SEA, `08` `S_6^⊥` vs. `T5` `XLY` Diagnostic, and `09` 20-Year Cross-Sectional Regime Thermogram & Indicator Scorecard).

## [3.8.0] - 2026-11-17

### Added
- **Institutional White Paper for Family Offices, Wealth Managers & Strategic Partners (`HighFidelityEventStudy_WhitePaper.md` & `HighFidelityEventStudy_WhitePaper.pdf`)**:
  - Authored and typeset a 38-page publication-ready institutional White Paper (*"Asymmetric Systemic-Risk Intelligence & Capital Preservation: A 20-Year Out-of-Sample Dislocation Study for Family Offices, Wealth Managers & Strategic Partners (2006–2026)"*) by **Daniel D Ferrante, PhD** under `CC-BY-NC-ND 4.0` Confidential IP protection.
  - Structured in a **crescendo of specialization** across dedicated Title, Executive Abstract, Table of Contents, nine self-contained Sections (`Sections 1–9`, each starting on a new page with concrete fiduciary/portfolio illustrations), and a dedicated final **Confidentiality, Intellectual Property Boundary & Attribution Colophon** page.
  - Automated PDF typesetting via `HighFidelityEventStudy/generate_whitepaper_pdf.py` (Pandoc + Typst institutional pipeline).
- **Institutional Due-Diligence Q&A Appendix (`07_Appendix_B_Third_Party_Inquiries_QA.md`) & 4 Additional 4K HXGA (`4096 × 3072`) Plots**:
  - Added **Appendix B: Institutional Due-Diligence & Third-Party Technical Q&A** to `HighFidelityEventStudy_Executive_Report.md` and `HighFidelityEventStudy_Executive_Report.pdf`, addressing false-alarm duty cycles (`14.86%` across `5,445` sessions), 66 de-clustered crossings (`C01–C66`), causal trailing supremum warning envelope mechanics, QE-cushioned intermediate pullbacks (`I1–I3`), lead-time horizons (`180d`, `252d`, uncapped), historical 3-month Treasury Bill (`DTB3`) backtest reruns, pre-2006 historical crisis validation (`1987`, `1990`, `1998`, `2000–02`, achieving `12 / 12` crises captured), Crash-Liquidation Damper ($\Lambda_{\text{Crash}}$) ablation proofs, and 2D parameter sensitivity grids.
  - Generated 4 new 4K HXGA (`4096 × 3072`) visualizations (`05_Log_Growth_vs_Master_Composite_{white,black}.png` and `06_Multi_Threshold_Warning_Corridors_75_80_85_{white,black}.png`, bringing the 4K visual suite to 12 PNGs).

## [3.7.0] - 2026-11-15

### Fixed & Enhanced (Red Team Remediation Release `RT-CRIT-01` – `RT-LOW-28`)
- **Cross-Horizon Date Invariance & Zero-Null Pre-1976 Causal Warm-Up (`RT-CRIT-03`, `RT-CRIT-04`, `RT-CRIT-05`)**:
  - Updated `stage_provenance.py` (`precompile_wasm_parquet_datasets`) to compute the causal feature/model pipeline once on a unified master timeline (`1975-01-01` to `end_date`) with calendar-date-anchored deterministic RNG (`_date_seeded_normals`), slicing `market_data_50yr`, `market_data_20yr`, and `market_data_modern` from the master DataFrame.
  - Guaranteed 100% bitwise cross-horizon date invariance across all 99 columns and zero warm-up nulls on row 0 (`1976-11-15`, `2006-01-02`, `2015-01-01`).
  - Added automatic weekend (`Saturday`/`Sunday`) and offline terminal trading-day (`2026-11-13`) clamping in `bubble_detector/data/date_horizons.py`.
- **Mathematical & Econometric Precision Fixes (`RT-CRIT-01`, `RT-CRIT-02`, `RT-HIGH-06` – `RT-HIGH-13`)**:
  - Fixed `MacroMahalanobisDetector` (`bubble_detector/models/regime_mahalanobis.py`) so directional decomposition $\mathbf{u}_t = \max(\mathbf{b} \odot (\mathbf{z}_t - \boldsymbol{\mu}_t), \mathbf{0})$ and $\mathbf{v}_t = \max(-\mathbf{b} \odot (\mathbf{z}_t - \boldsymbol{\mu}_t), \mathbf{0})$ evaluates quadratic forms under the polarity-conjugated precision matrix $\mathbf{P}_{\mathbf{b}} = \operatorname{diag}(\mathbf{b})\,\mathbf{\Sigma}_{\text{reg}}^{-1}\,\operatorname{diag}(\mathbf{b})$ and vectorized precision solves via `np.linalg.cholesky` (`4.2x` speedup).
  - Enforced strictly causal 1-day execution lag (`weights[t - 1]` applied to day $t$ return) in `PortfolioBacktestEngine._simulate_strategy` (`bubble_detector/backtest/engine.py`) and replaced hardcoded false-alarm rate in `HistoricalPeakValidator` (`bubble_detector/backtest/validation_table.py`) with empirical event-onset cluster computation.
  - Fixed `StructuralBreakPredictor` (`bubble_detector/models/structural_breaks.py`) isotonic probability calibration to fit strictly on purged validation out-of-fold predictions (`val_idx`) rather than training in-sample predictions (`train_idx`).
  - Fixed `CausalRollingStandardizer.fit_transform` (`bubble_detector/features/utils.py`) O(N) rolling mean/variance drift via periodic exact anchor resynchronization and replaced `pd.Series.rolling.apply` in `technicals.py` and `leverage.py` with vectorized `sliding_window_view` kernels.
  - Vectorized `compute_gsadf_gpt_decomposition` (`bubble_detector/features/econometric.py`) via exact in-window cointegration OLS + batch ADF (`30x` speedup) and vectorized `LPPLSModel` design matrices (`bubble_detector/features/lppls_model.py`).
  - Updated `CompositeSummaryEngine` (`bubble_detector/models/composite_summary.py`) sequential Gram-Schmidt orthogonalization for `LPPLS_Orthogonal` so all 13 basis pillars achieve $\tau_j = 1/\text{VIF}_j \in [0.8949, 0.9968] \ge 0.87$, and added explicit exception logging across all silent `except Exception` blocks.
- **Dual-UI & WebAssembly Parity Hardening (`RT-MED-16` – `RT-LOW-28`)**:
  - Synchronized NiceGUI (`dashboard.py`) and HoloViz Panel WebAssembly (`panel_dashboard.py`) Tab 1–8 trace layouts and dynamic horizon badge dates, added dynamic Service Worker versioning (`bubble-detector-wasm-v3.7.0`), regenerated all 8 4K HXGA (`4096 × 3072`) PNGs and the `HighFidelityEventStudy` Executive PDF (`v1.1.0`), and expanded the automated test suite to **135 passed tests (100% pass rate)**.

## [3.6.0] - 2026-11-14

### Added
- **High-Fidelity 20-Year Dislocation Event Study (`HighFidelityEventStudy` v1.0.0)**:
  - Added 8 ultra-high-resolution 4K HXGA (`4096 × 3072`, 4:3 aspect ratio) PNG visualizations (white and black backgrounds) for the 4 flagship Tab 8 event-study plots, modular Markdown sections (`00`–`06`), collated `HighFidelityEventStudy_Executive_Report.md`, and typeset `HighFidelityEventStudy_Executive_Report.pdf` under `CC-BY-NC-ND 4.0` Confidential IP protection.

## [3.5.0] - 2026-11-05

### Added
- **Tab 8 20-Year 8-Dislocation High-Fidelity Event-Study & Popperian Falsification Suite (`DISLOCATIONS_8_20YR`, `compute_dislocation_fidelity_metrics`, `build_dislocation_fidelity_chart`, `build_dislocation_fidelity_fig`)**:
  - Added a 4-subplot, 22-trace event-study figure to **Tab 8 ("Composite Summary Indicators")** directly below the existing plots across both NiceGUI (`bubble_detector/ui/dashboard.py`) and HoloViz Panel WebAssembly (`bubble_detector/ui/panel_dashboard.py`) with 100% numerical and visual parity:
    1. **Subplot 1 — Log-Normalized S&P 500 Trajectory ($L_{\text{SPY}}(t) = 100[1 + \ln(\text{SPY}_t/\text{SPY}_0)]$), Master Composite ($\mathcal{I}_t^*$), and Dual-Phase Dislocation Anatomy ($\gamma = 0.97$)**: Overlays pre-peak warning windows $\mathcal{W}_k^{\text{lead}}$ (Amber Gold), peak-to-trough liquidation spans $\mathcal{W}_k^{\text{crash}}$ (Crimson Red), and exact peak ($\blacktriangledown$) / trough ($\blacktriangle$) markers across all 8 major market dislocations (`D1`–`D8`, `2007–2025`).
    2. **Subplot 2 — Event-by-Event Pre-Peak Maximum vs. Crash-Trough Minimum & Peak–Trough Separation ($\Delta_{\text{P-T}, k}^*$, $\gamma = 0.98$)**: Demonstrates a 100% (8/8) pre-peak warning hit rate (mean $\mathcal{I}_{\text{peak}, k}^* = 95.9\%$) and crash-trough relaxation (mean $\mathcal{I}_{\text{trough}, k}^* = 5.7\%$, mean separation $+90.2\%$).
    3. **Subplot 3 — Phase-Time Rescaled Superposed Epoch Analysis ($\theta \in [-1.0, +1.0]$, $\gamma = 0.96$)**: Aligns all 8 dislocations onto canonical phase time $\theta \in [-1, +1]$ (81-point grid), proving universal pre-peak elevation ($>85\%$) and rapid post-peak relaxation across all 5 summary indicators.
    4. **Subplot 4 — Popperian Falsification Audit: Event-Specific Max Drawdown Abatement & Warning Lead Horizon ($\gamma = 0.96$)**: Demonstrates that causal defensive de-risking reduces average dislocation drawdown from $-24.85\%$ to $-5.45\%$ ($+19.41\%$ saved per dislocation) with a mean warning lead of $235.9$ trading days.
- **WebAssembly Bundle Optimization & Test Suite Expansion**:
  - Enhanced AST docstring/operator minification (with UTF-8-safe ASCII backslash-escape decoding) and duplicate Bokeh stylesheet pruning in `bubble_detector/ui/postprocess_wasm.py`, keeping `dist/index.html` strictly `< 120.0 KB` (`118.77 KB`), and expanded the automated test suite to **130 passed tests (100% pass rate)**.

## [3.4.0] - 2026-11-05

### Added
- **Tab 8 S&P 500 Historical Bubble Regime Validation Suite (`build_composite_validation_chart` & `build_composite_validation_fig`)**:
  - Added a synchronized 4-subplot validation figure to **Tab 8 ("Composite Summary Indicators")** across both the NiceGUI server dashboard (`bubble_detector/ui/dashboard.py`) and the HoloViz Panel WebAssembly dashboard (`bubble_detector/ui/panel_dashboard.py`) with 100% numerical and visual parity:
    1. **Subplot 1 — 20-Year S&P 500 Trajectory & 6-Color Composite Bubble Regime Date Bands**: Plots the S&P 500 (`SPY`) benchmark trajectory overlaid on 5 distinct transparent vertical date bands (`rgba(0,229,255,0.24)`, `rgba(255,23,68,0.24)`, `rgba(255,214,0,0.24)`, `rgba(0,230,118,0.24)`, `rgba(224,64,251,0.24)`) across 5 stratified vertical background tiers ($[0.0, 0.2], \dots, [0.8, 1.0]$) for each individual Composite Summary Indicator ($\ge 70\%$), plus a **6th full-height ($[0.0, 1.0]$) transparent Flame Orange-Red consensus band (`rgba(255,109,0,0.40)`)** indicating when **ALL 5 Composite Summary Indicators are simultaneously ON** ($\mathcal{S}_{\text{ALL}}(t) = 1$).
    2. **Subplot 2 — S&P 500 Underwater Drawdown (%) & Forward 63-Day Max Drawdown vs. Active Bubble Consensus Count**: Demonstrates that multi-indicator bubble activations precede major S&P 500 drawdowns while dropping to $0/5$ during crash liquidation troughs.
    3. **Subplot 3 — Cost-Inclusive `$100` Cumulative Wealth Validation (Net of 15 bps Turnover Friction & 4.0% Cash Yield)**: Compares the Dynamic Consensus Tactical Overlay (`$1,030.3` on the 20-year horizon, `-47.4%` MaxDD) and the Unanimous `ALL 5 ON` Shield against passive Buy-and-Hold S&P 500 (`$883.6`, `-55.2%` MaxDD).
    4. **Subplot 4 — Dynamic Tactical Equity Allocation Weight (%) & Ensemble Bubble Consensus Breadth (%)**: Tracks real-time causal equity sizing ($w_{\text{eq}} \in [20\%, 125\%]$) and the fraction of active summary architectures.
- **Unified 70.0% Systemic Bubble Threshold Calibration (`bubble_detector/models/composite_summary.py`)**:
  - Standardized the signed Riemannian projection $z_{\text{eff}, t} = (s_t + 0.45(d_{B,t} - d_{C,t}) - 0.85) / 1.45$ in `Mahalanobis_Summary_Index` and calibrated the Bayesian log-odds intercept (`+0.55`) in `Composite_Summary_Index` so all 5 summary indicators share a unified equilibrium baseline and `70.0%` Systemic Bubble Warning Threshold.
  - Added `build_band_polygon` and `compute_composite_validation_metrics` (expanded verification suite to **125 passed tests**).

## [3.3.0] - 2026-11-05

### Added
- **Authoritative 13-Indicator Information-Maximizing Orthogonal Basis ($\mathcal{B}_{13}^{\perp}$, 20-Year Regime Horizon)**:
  - Audited all 32 candidate indicators across Tabs 1–7 on the 20-year regime horizon (`2006-01-02` to `2026-11-03`, $N = 5,437$ trading days) under the strict $0.87$ Confidence & Unconditional Orthogonal Tolerance Gate ($\tau_j = 1/\text{VIF}_j \ge 0.87$).
  - Discarded redundant/collinear series (`P_CAPE`, `Real_Earnings_Yield`, `Buffett_Indicator`, `Leverage_Exhaustion_Gap`, `Margin_Exhaustion_Score`, `^VIX`, `DSPX`, `COR3M`, `TDA_Persistence_L2_Norm`, `Wavelet_Complexity_Score`) and reworked five cross-tab series via strictly causal 252-day Ridge-stabilized OLS Gram-Schmidt orthogonalization ($\mathcal{P}_{\perp}^{(252)}$), achieving $\text{erank}(\mathbf{R}) = 12.6620/13$ ($\eta_{\text{spec}} = 0.9740 \ge 0.87$), $\det(\mathbf{R}) = 0.7079$, and $\tau_j \in [0.9042, 0.9990] \ge 0.87$ across all 13 indicators.
- **Two-Stage Strictly Causal Stationarity ($I(0)$) & Unit-Variance ($\mu=0, \sigma^2=1$) Preprocessing Protocol**:
  - Enforced zero look-ahead filtration ($\mathcal{F}_t$), verified $I(0)$ stationarity across all 13 indicators ($t_{\text{ADF}} \in [-5.27, -49.52], p \le 1.4 \times 10^{-4}$), and proved Perron–Frobenius positive upper-orthant orientation eliminates the $554$ eigenvector sign flips and negative Peak–Trough inversions ($-23.92$ and $-24.48$) that afflict unconstrained symmetric DFM and Sparse PCA.
- **Comparative Mathematical & Empirical Evaluation of the 5 Best Summary Indicator Architectures ($\ge 0.87$ Gate)**:
  - **1. `Composite_Summary_Index` ($\mathcal{I}_t^*, \gamma = 0.96$)**: Master Log-Odds Bayesian Meta-Synthesis combining all 4 structural paradigms with Purged-Embargo GBDT drawdown probability and Crash-Bottom Liquidation Damper $\Lambda_{\text{Crash}}(t)$ ($100\%$ 8/8 hit rate, $126.0\text{d}$ median lead, $+25.48$ Peak–Trough separation).
  - **2. `Mahalanobis_Summary_Index` ($\mathcal{I}_t^{\text{Mahal}}, \gamma = 0.95$)**: Asymmetric Precision Riemannian Distance ($100\%$ 8/8 hit rate, $126.0\text{d}$ median lead, $+39.47$ Peak–Trough separation).
  - **3. `DFM_Summary_Index` ($\mathcal{I}_t^{\text{DFM}}, \gamma = 0.94$)**: Federal Reserve / Central Bank Causal Conic AR(2) Kalman Filter Nowcast extracting the persistent common bubble state $\hat{f}_{t \mid t}$ ($100\%$ 8/8 hit rate, $122.5\text{d}$ median lead, $+26.92$ Peak–Trough separation).
  - **4. `Diffusion_Summary_Index` ($\mathcal{I}_t^{\text{Diffusion}}, \gamma = 0.93$)**: Conference Board Single-Window Gaussian Copula Rank & 63-Day Symmetric Momentum Breadth Index ($100\%$ 8/8 hit rate, $126.0\text{d}$ median lead, $+24.04$ Peak–Trough separation).
  - **5. `SPCA_Summary_Index` ($\mathcal{I}_t^{\text{SPCA}}, \gamma = 0.92$)**: Zou–Hastie–Tibshirani (2006) Causal Conic Elastic-Net Sparse PCA ($\gamma_{\ell_1} = 0.25$, $\bar{k}_{\text{active}} = 4.58/13$ active pillars), achieving the highest pre-peak Mutual Information ($MI_{\text{peak}} = 0.0129\text{ nats}$, $100\%$ 8/8 hit rate, $+23.70$ Peak–Trough separation).
- **Tab 8 ("Composite Summary Indicators") Architectural Blueprint**:
  - Documented full specification across `MarketBubble_DDFv100.md`, `agvi_TechnicalSpecification_DDFv100.md`, and `README.md` for dual-runtime implementation across NiceGUI (`dashboard.py`) and HoloViz Panel WebAssembly (`panel_dashboard.py`).

## [3.2.0] - 2026-11-03

### Added
- **Option 3 Regime Horizon (20-Year Global Crisis Horizon, 2006–2026)** (`bubble_detector/data/date_horizons.py`):
  - Added standalone calendar-anchored 20-year horizon starting January 1, 2006, encompassing 8 major historical regimes and crises:
    - 2007-2009 Subprime Housing Crisis & Great Financial Crisis Crash
    - 2010 European Sovereign Debt Crisis & Flash Crash
    - 2011 U.S. Debt Downgrade & Debt Ceiling Crisis
    - 2015-2016 Global Growth Slowdown & Energy Crash
    - 2018 Volmageddon & Q4 QT Liquidity Compression
    - 2020 COVID-19 Flash Crash (VIX 82.7 Spike)
    - 2022 Fed Rate Tightening & Tech Drawdown
    - 2024-2026 AI CapEx Mega-Cap Rally (CAPE 41.37)
  - Registered institutional purple badge token (`#9C27B0`), full crash annotations, and metadata across `HORIZON_METADATA`.
- **Pre-Compiled 20-Year Data Provenance Artifacts** (`stage_provenance.py`):
  - Generated `market_data_20yr.parquet` (827 KB) and `market_data_20yr.json` (1.3 MB) with adaptive decimal precision (6 decimals for sensitive topological/volatility features, 4 decimals for price/indicator series).
  - Staged across `data/provenance/`, `dist/`, and `build/`.
- **Automated Dual-Directory Build & Cache Synchronization** (`bubble_detector/ui/postprocess_wasm.py`):
  - Implemented `sync_wasm_build_directories()` ensuring identical, up-to-date postprocessed bundles, datasets, and service workers across both `dist/` and `build/`.
  - Upgraded Service Worker cache version to `bubble-detector-wasm-v3.2.0` in `sw.js`, `dist/sw.js`, and `build/sw.js` for automatic cache invalidation and instantaneous asset refresh on client browsers.
  - Injected Pyodide MEMFS pre-loader routines for `market_data_20yr.json` and deep-link URL hash routing (`#horizon=option_3`).
- **Comprehensive Cross-Runtime Indicator & Trace Parity Suite**:
  - `tests/test_full_indicator_parity.py`: Validated 100% numerical and visual parity across all 3 horizons (Option 1, Option 2, Option 3) and all 7 tabs between NiceGUI and HoloViz Panel WebAssembly.
  - `tests/test_wasm_parquet_parity.py`: Confirmed identical data column signatures and values loaded by the WASM data engine.
  - Full automated test suite expanded to **116 passed tests (100% pass rate)**.

### Changed
- **Dynamic Multi-Horizon Dashboard Architecture**:
  - Replaced legacy binary toggle logic (`is_50yr`) with dynamic horizon registry mapping in `bubble_detector/ui/dashboard.py` and `bubble_detector/ui/panel_dashboard.py`.
  - Synchronized dropdown selectors dynamically from `HORIZON_METADATA` with seamless reactive data updating across all 7 tabs.

## [3.1.0] - 2026-10-05

### Added
- **Global Liquidity & Central Bank ETL Engine** (`bubble_detector/data/etl_fred.py`):
  - Point-in-time FRED ingestion of U.S. M2 Money Stock (`M2SL`, +10 calendar days publication lag) and Federal Reserve Total Assets (`WALCL`, +1 calendar day reporting lag).
  - Historical Monetary Base (`BOGMBASE`, +10 calendar days lag) seamlessly spliced into Fed Assets pre-2002 using continuous backward return compounding with zero transition seam cliffs.
  - Continuous derived series: `Global_Liquidity_Index` ($ Trillion USD), `M2_YoY_Growth` (%), `CentralBank_YoY_Growth` (%), and `Liquidity_Momentum` without warmup NaNs.
- **Log-Periodic Power Law Singularity (LPPLS) Engine** (`bubble_detector/features/lppls_model.py`):
  - Pure-NumPy/SciPy implementation of the Filimonov & Sornette (2013) linear-nonlinear subordination algorithm.
  - Closed-form Ordinary Least Squares projection via normal equations for linear parameters $(A, B, C_1, C_2)$.
  - Bounded multi-start L-BFGS-B optimization over nonlinear parameters $(t_c, m, \omega)$.
  - Verification of canonical Sornette 5 filtering constraints ($0.1 \le m \le 0.9$, $4.8 \le \omega \le 13.0$, $B < 0$, damping condition $D \ge 0.8$, and $R^2 \ge 0.60$).
  - Rolling multi-scale LPPLS Bubble Confidence Indicator $CI(t) \in [0, 1]$ across lookback windows $\{60, 90, 125, 180, 250\}$ trading days and continuous 90th percentile threshold `LPPLS_90th_Percentile`.
- **Dual-Condition Tech Exuberance Engine** (`bubble_detector/features/tech_exuberance.py`):
  - Ratio tracking of Technology ETF vs S&P 500 (`XLK_SPY_Ratio`).
  - Condition 1 (Macro Decoupling): M2 YoY growth deceleration / negative liquidity momentum concurrent with tech outperformance expansion.
  - Condition 2 (Statistical Singularity): BSADF or LPPLS confidence entering extreme historical quintiles ($\ge 90\text{th}$ percentile).
  - Conjoint `Tech_Exuberance_Signal` and contiguous span extractor `compute_exuberance_spans` for visual highlight rendering.
- **Tab 7 ("Tech Exuberance Score") in Dual Dashboard Runtimes**:
  - NiceGUI server-side dashboard (`bubble_detector/ui/dashboard.py`): Option A layout with 4 synchronized stacked subplots, dynamic theme-reactive styling, and semi-transparent glowing highlight spans (`rgba(255, 69, 58, 0.20)`).
  - HoloViz Panel WebAssembly dashboard (`bubble_detector/ui/panel_dashboard.py`): 100% numerical and visual parity running purely in-browser under Pyodide with LTTB decimation and responsive right-flushed vertical legends.
- **WebAssembly Client-Side Dataset Pre-Compilation** (`stage_provenance.py`):
  - Pre-compilation of 35-column datasets (`market_data_50yr` and `market_data_modern`) in both Apache Arrow Parquet and compact JSON formats.
  - Payload compression with compact JSON separators and integer casting, meeting strict payload budget (< 5.0 MB uncompressed, < 600 KB gzipped).
- **Unit & Integration Test Rigor**:
  - `tests/test_global_liquidity.py`: Verified schema, publication lags, splicing continuity, and bounded growth rates.
  - `tests/test_bsadf_rigor.py`: Verified explosive root sensitivity, dynamic AIC lag selection, expanding supremum grid, and wild bootstrap critical values.
  - `tests/test_tda_wavelet_rigor.py`: Verified Takens delay embedding, Bubenik $L_2$ norms, persistence entropy, and continuous Morlet wavelet spectral Shannon entropy.
  - `tests/test_lppls_rigor.py`: Verified subordination parameter recovery, Sornette filtering bounds, and rolling multi-scale pipeline.
  - `tests/test_tech_exuberance_tab.py`: Verified dual condition boolean logic, threshold floors, and highlight span generation.
  - `tests/test_wasm_tech_exuberance.py`: Verified 4-subplot Figure construction, responsive legends, and WebAssembly tab binding.

### Changed
- **Econometric & PSY 2015 BSADF Engine** (`bubble_detector/features/econometric.py`):
  - Refactored `calculate_adf_stat` to implement dynamic lag selection ($k \in \{0, 1\}$) via Akaike Information Criterion (AIC) and exact OLS standard error formulas.
  - Implemented true recursive backward expanding supremum search over continuous window grid $w \in [15, 60]$ trading days: $BSADF_t = \max_{w \in \mathcal{W}} ADF(y_{t-w:t})$.
  - Generated continuous rolling percentile series `BSADF_90th_Percentile` and preserved wild bootstrap critical value lines (1.45, 2.05).
- **Topological Data Analysis & Wavelet Transforms** (`bubble_detector/features/topology.py`):
  - Implemented exact Bubenik (2015) persistence landscape $L_2$ norm $\|\lambda\|_{L_2} = \sqrt{\frac{1}{3} \sum (d_j - b_j)^3}$.
  - Added persistence entropy $E(D) = -\sum p_j \ln p_j$.
  - Re-implemented Continuous Morlet Wavelet Transform in pure NumPy to compute scaleogram power distribution and Wavelet Shannon Spectral Entropy across scales $s \in [2, 64]$ without deprecated `scipy.signal.cwt`.
- **Data Lineage & Test Suite Staging** (`bubble_detector/data/etl_vxo.py`):
  - Fixed fallback copying of raw parquet datasets when isolated temporary directories are utilized in testing environments.

## [3.0.0] - 2026-09-03
- Multi-decade 50-year date horizon anchoring (1976–2026, 13,045 trading days).
- Signed Riemannian Mahalanobis distance with pre-registered direction vector $\mathbf{b} \in \{-1, +1\}^{15}$.
- Purged-embargo walk-forward cross-validation with zero target leakage.
- WebAssembly client-side execution under Pyodide and HoloViz Panel with MEMFS staging.
- Zero synthetic Gaussian bump enforcement across all data ingestors.
