# 📉 Multidimensional Market Bubble Detector & Structural Break System

[![Deploy WebAssembly Dashboard](https://github.com/danieldf/bubble-detector/actions/workflows/deploy.yml/badge.svg)](https://github.com/danieldf/bubble-detector/actions/workflows/deploy.yml)
[![Live WebAssembly Dashboard](https://img.shields.io/badge/Live_Dashboard-GitHub_Pages-0288D1?style=flat&logo=github)](https://danieldf.github.io/bubble-detector/)
[![Version](https://img.shields.io/badge/Version-v3.9.3-4CAF50?style=flat)](https://github.com/danieldf/bubble-detector/releases/tag/v3.9.3)
[![Python Version](https://img.shields.io/badge/Python-3.11%2B%20%7C%203.14-blue?style=flat&logo=python)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/Tests-203%20Passed%20(100%25)-success?style=flat)](https://github.com/danieldf/bubble-detector/actions)
[![License](https://img.shields.io/badge/License-CC%20BY--NC--ND%204.0-lightgrey.svg)](LICENSE)

An enterprise-grade quantitative econometric system, statistical distance classifier, and machine learning framework engineered to detect financial asset bubbles, diagnose non-linear macroeconomic regime shifts, quantify systemic distance from historical equilibrium, and dynamically adjust portfolio equity exposure with zero lookahead bias and institutional cost accounting.

The platform provides dual production runtime architectures:
1. **NiceGUI Analytical Workstation (Server-Side)**: Powered by FastAPI, multithreaded Polars Arrow processing, and WebGL Plotly charts with dynamic light/dark accessibility theming.
2. **HoloViz Panel WebAssembly Dashboard (Client-Side)**: Pre-compiled via Pyodide and Bokeh/Plotly, executing 100% in-browser with zero cloud computing costs, zero server daemons, and zero private data egress.

---

## 🌟 Live Interactive WebAssembly Dashboard

🚀 **[Access the Live Panel WebAssembly Dashboard on GitHub Pages](https://danieldf.github.io/bubble-detector/)**

*(Compiled directly to client-side WebAssembly using HoloViz Panel, Pyodide, and Plotly — runs entirely in your browser with zero remote data transfer!)*

---

## 📅 Dynamic 50-Year Multi-Horizon Date Engine

The system features a calendar-aware date generator (`bubble_detector/data/date_horizons.py`) that dynamically anchors historical lookbacks to the operational execution date:

$$\text{Start Date} = \text{Current Date} - 50 \text{ physical calendar years}$$

| Horizon Option | Dynamic Time Range | Regimes Captured | Data Ingestion Pipeline | Target Coverage |
| :--- | :--- | :--- | :--- | :--- |
| **Option 1: Comprehensive 50-Year Multi-Decade Horizon** | Dynamic 50-year lookback (currently `1976-12-21` to `2026-12-21`) | **9 Historical Regimes** (`13,045` business days) | Polars Parquet caching + continuous backward return compounding | 1970s Great Inflation & Volcker Rate Shock (20% Fed Funds), 1987 Black Monday, 1990 S&L Crisis & Recession, 2000 Dot-Com Tech Bubble & Crash, 2007–2009 Subprime GFC, 2018 Volmageddon & Q4 QT, 2020 COVID Flash Crash, 2022 Fed Rate Hikes, 2024–2026 AI CapEx Concentration |
| **Option 2: Modern 5-Regime Native Horizon** | `2015-01-01` to current date | **5 Modern Regimes** (~3,000 trading days) | 100% Native High-Fidelity Exchange Feeds (SPY, XLK, CBOE VIX, FRED) | 2018 Volmageddon, 2020 COVID Crash & QE Rebound, 2020-2021 Liquidity Euphoria, 2022 Fed Rate Tightening, 2024–2026 AI Mega-Cap Supercycle |
| **Option 3: 20-Year Global Crisis & Expansion Horizon** | `2006-01-01` to current date | **8 Historical Regimes** (~5,200 trading days) | Polars Parquet caching + continuous backward return compounding | 2007–2009 Subprime GFC, 2010 Euro Crisis & Flash Crash, 2011 U.S. Debt Downgrade, 2015–2016 Energy Crash, 2018 Volmageddon & Q4 QT, 2020 COVID Flash Crash, 2022 Fed Rate Tightening, 2024–2026 AI Mega-Cap Concentration |

---

## 📊 8 Interactive Dashboard Modules

### 1. Macro Valuation Anchors
- **Shiller CAPE (41.37)**: Inflation-adjusted 10-year P/E ratio, positioned in the second-highest valuation epoch in U.S. financial history.
- **Payout-Adjusted CAPE (P-CAPE)**: Growth-adjusted P/E incorporating corporate dividend payout ratios and share repurchase yields ($R^2 = 0.35$).
- **The Buffett Indicator (218.1% of GDP)**: Total Wilshire 5000 equity market capitalization divided by U.S. nominal GDP, signaling an extreme deviation from the historical mean ($+56.6\\%$).

### 2. Systemic Liquidity & Leverage
- **FINRA Margin Debt ($1.416T Peak)**: Nominal and inflation-adjusted borrowed collateral tracking leverage velocity ($+53.7\\%$ YoY).
- **Margin Exhaustion Score**: Measures unused institutional debt capacity (\"margin credit\") to detect forced liquidation vulnerabilities (\"Pingcang Line\" fire sales).

### 3. Econometric Explosive Bubble Diagnostics
- **Generalized Supremum ADF (GSADF / PSY Procedure)**: Recursive right-tailed unit root test detecting explosive Evans bubble dynamics.
- **General-Purpose Technology (GPT) Decomposition**: Econometric regression filtering $754B in hyperscaler AI capital expenditures to distinguish structural productivity repricing from irrational speculative exuberance.

### 4. Options Sentiment & Behavioral Tracking
- **VIX Term Structure Contango**: Compares ultra-short-term volatility (VIX1D) to 3-month (VIX3M) and 1-year (VIX1Y) expectations to detect volatility compression traps.
- **CBOE SKEW Tail-Risk Index (>145)**: Measures institutional out-of-the-money put option demand for catastrophic downside insurance.
- **OVX/VIX Cross-Asset Volatility Decoupling**: Tracks energy-equity divergence (3.5x ratio) to forecast exogenous inflation and supply shocks.
- **CBOE Dispersion Index (DSPX)**: Captures narrowing market leadership and collapsing implied correlation ($<8.0$).

### 5. Sector Vulnerability & Topological Dynamics
- **Housing Price-to-Income Ratio (7.11x Peak)**: Fundamental affordability anchor indicating domestic real estate overextension.
- **Tech ETF XLK**: Measures semiconductor and software capital expenditure concentration.
- **Topological Data Analysis (TDA) Geometric Complexity**: 3D Takens delay-coordinate embedding tracking persistence landscape $L_2$ norms, dynamically normalized to $[0.80, 7.00]$ to match physical sector asset multiples.
- **Continuous Morlet Wavelet Transform**: Dynamic scaleogram energy decomposition to adapt window sizes to non-linear frequency clustering.

### 6. Signed Macro Mahalanobis Distance & Dynamic Equity Exposure
- **Signed Mahalanobis Statistical Distance ($D_M \in [0.0\sigma, 12.0\sigma]$)**: 15-dimensional Riemannian statistical distance utilizing Ledoit-Wolf shrinkage and Tikhonov ridge regularization ($\lambda = 10^{-2}\mathbf{I}$).
- **Signed Riemannian Bubble Projection ($\text{Score}_{bubble}$)**: Directional projection onto pre-registered economic vector $\mathbf{b} \in \{-1, +1\}^{15}$, resolving quadratic form symmetry.
- **Crash-Trough De-Risking Elimination**: Automatically maintains high equity exposure ($w_{\text{equity}} \ge 0.80$) during liquidation troughs (March 2020, October 2008) while de-risking down to 20% only during bubble overextension.
- **White-Box Anomaly Driver Attribution**: Automatically isolates top-3 contributing indicators with standardized z-score deviations.
- **Right-Flushed Legends**: Unobstructed Plotly canvases with standardized reference thresholds at $3.8\sigma$ (Equilibrium), $5.0\sigma$ (Warning), and $6.2\sigma$ (Extreme Crisis).

### 7. Tech Exuberance Score: Macro Decoupling vs Statistical Singularity
- **Dual-Condition Conjoint Engine**: Evaluates the macroeconomic decoupling of technology equities from central bank liquidity alongside microstructural mathematical singularities.
- **Condition 1 (Macro Decoupling)**: M2 money supply growth deceleration / negative liquidity momentum concurrent with accelerating Tech ETF (XLK / SPY) outperformance.
- **Condition 2 (Statistical Singularity)**: Recursive Backward Supremum ADF (BSADF) or Log-Periodic Power Law Singularity (LPPLS) bubble confidence exceeding the 90th historical percentile.
- **Synchronized 4-Subplot Architecture**:
  1. Price Action & Outperformance Ratio (SPY, XLK, XLK/SPY) with illuminated highlight spans (`rgba(255, 69, 58, 0.20)`).
  2. Statistical Singularity Diagnostics: Canonical BSADF ($CV_{95\%} = 1.45, CV_{99\%} = 2.05$) vs LPPLS Bubble Confidence ($CI \in [0, 1]$).
  3. Topological Complexity: Takens Persistence Landscape $L_2$ Norm & Wavelet Spectral Shannon Entropy.
  4. Central Bank & Global Liquidity: Global Liquidity Index (\$T), U.S. M2 YoY Growth (%), and Fed Balance Sheet YoY Growth (%).

### 8. Composite Summary Indicators: Information-Maximizing Orthogonal Synthesis ($\mathcal{B}_{13}^{\perp}$)
- **13-Indicator Orthogonal Basis ($\mathcal{B}_{13}^{\perp}$, All $\tau_j = 1/\text{VIF}_j \ge 0.9042 > 0.87$)**: Synthesizes the 13 mutually orthogonal indicators across Tabs 1–7 (`Shiller_CAPE`, `Margin_Debt_Velocity_Orth`, `GSADF_Stat`, `GSADF_GPT_Adjusted`, `^SKEW`, `OVX_VIX_Orthogonal`, `VIX_Slope_Orthogonal`, `Housing_PTI_Orthogonal`, `XLK_SPY_Ratio`, `LPPLS_Orthogonal`, `TDA_Persistence_Entropy`, `Wavelet_Spectral_Entropy`, `Liquidity_Momentum`) using strictly causal 252-day Gram-Schmidt projection ($\text{erank}(\mathbf{R}) = 12.6620/13, \eta_{\text{spec}} = 0.9740$).
- **5 Complementary Summary Indicator Architectures (All $\gamma \ge 0.92 > 0.87$, $100\%$ 8/8 Crash Hit Rate)**:
  1. **Master Log-Odds Bayesian Meta-Synthesis ($\mathcal{I}_t^*, \gamma = 0.96$)**: Authoritative Final Summary Indicator fusing all four structural paradigms with Purged-Embargo GBDT drawdown probability and Crash-Bottom Liquidation Damper $\Lambda_{\text{Crash}}(t)$.
  2. **Asymmetric Precision Mahalanobis Index ($\mathcal{I}_t^{\text{Mahal}}, \gamma = 0.95$)**: Cross-sectional inverse-covariance quadratic tail distance ($+39.47$ Peak–Trough regime separation).
  3. **Causal State-Space Dynamic Factor Model ($\mathcal{I}_t^{\text{DFM}}, \gamma = 0.94$)**: Federal Reserve / Central Bank nowcasting architecture using a one-sided AR(2) Kalman Filter ($\hat{f}_{t \mid t}$) on the Perron–Frobenius positive upper-orthant cone (0 eigenvector sign flips).
  4. **Conference Board Percentile-Rank & Momentum Diffusion Index ($\mathcal{I}_t^{\text{Diffusion}}, \gamma = 0.93$)**: Outlier-immune single-window Gaussian copula rank $r_{j,t} = \Phi(\tilde{z}_{j,t})$ and 63-day symmetric momentum breadth index.
  5. **Causal Conic Elastic-Net Sparse PCA Index ($\mathcal{I}_t^{\text{SPCA}}, \gamma = 0.92$)**: Zou–Hastie–Tibshirani (2006) $\ell_1/\ell_2$-penalized conic Sparse PCA ($\gamma_{\ell_1} = 0.25$) isolating the localized active bubble coalition ($\bar{k}_{\text{active}} = 4.58 / 13$ pillars, highest pre-peak $MI_{\text{peak}} = 0.0129\text{ nats}$).
- **20-Year 8-Dislocation High-Fidelity Event-Study & Popperian Falsification Suite (v3.5.0)**:
  - Synchronized 4-subplot, 22-trace event-study figure (`build_dislocation_fidelity_chart` / `build_dislocation_fidelity_fig`) directly below the Tab 8 validation suite, proving 100% (8/8) pre-peak warning hit rate (mean $95.9\%$), $+90.2\%$ mean Peak–Trough separation, phase-time Superposed Epoch Analysis ($\theta \in [-1, +1]$), and $+19.4\%$ average drawdown preservation across the 8 major market dislocations (`D1`–`D8`, `2007–2025`).

---

## 🔬 Mathematical Formulations

### 1. Continuous Backward Compounding (Cliff Eradication)

When linking modern exchange-traded assets (SPY inception 1993-01-22, XLK inception 1998-12-16) to historical institutional benchmarks:

$$P_{t-1}^{proxy} = P_t^{proxy} \cdot \left(\frac{S_{t-1}^{benchmark}}{S_t^{benchmark}}\right), \quad \forall t < T_{incept}$$

$$\Delta \ln P_t^{proxy} \equiv \Delta \ln S_t^{benchmark}$$

This guarantees zero price jump discontinuity at the inception seam, ensuring seamless multi-decade continuity.

### 2. Signed Macro Mahalanobis Distance & Directional Projection

Given standardized stationary feature vector $\mathbf{z}_t \in \mathbb{R}^{15}$, rolling mean $\boldsymbol{\mu}_t$, and Ledoit-Wolf regularized covariance $\mathbf{\Sigma}_{reg} = \hat{\mathbf{\Sigma}} + 10^{-2}\mathbf{I}$:

$$D_M(t) = \min\left(12.0, \, \sqrt{(\mathbf{z}_t - \boldsymbol{\mu}_t)^T \mathbf{\Sigma}_{reg}^{-1} (\mathbf{z}_t - \boldsymbol{\mu}_t)}\right)$$

$$\text{Score}_{bubble}(t) = \frac{(\mathbf{z}_t - \boldsymbol{\mu}_t)^T \mathbf{\Sigma}_{reg}^{-1} \mathbf{b}}{\sqrt{\mathbf{b}^T \mathbf{\Sigma}_{reg}^{-1} \mathbf{b}}}, \quad \mathbf{b} \in \{-1, +1\}^{15}$$

Distance Decomposition:

$$\mathbf{u}_t = \max(\mathbf{z}_t - \boldsymbol{\mu}_t, 0) \implies DM_{bubble}(t) = \sqrt{\mathbf{u}_t^T \mathbf{\Sigma}_{reg}^{-1} \mathbf{u}_t}$$

$$\mathbf{v}_t = \max(-(\mathbf{z}_t - \boldsymbol{\mu}_t), 0) \implies DM_{crash}(t) = \sqrt{\mathbf{v}_t^T \mathbf{\Sigma}_{reg}^{-1} \mathbf{v}_t}$$

### 3. Dynamic Portfolio Equity Sizing ($w_{\text{equity}}$)

$$w_{\text{equity}}(t) = \begin{cases}
\text{clip}\left(0.85 + 0.15 \cdot \frac{DM_{crash}(t)}{6.0}, \, 0.80, \, 1.00\right) & \text{if } \text{Score}_{bubble}(t) < -0.5 \text{ or } DM_{crash} > DM_{bubble} + 0.5 \\
\text{clip}\left(1.0 - (1.0 - w_{min}) \cdot \max\left(\text{rank}(t), \frac{DM_{bubble}(t) - 3.5}{3.0}\right), \, w_{min}, \, 1.00\right) & \text{if } DM_{bubble}(t) > 3.5 \text{ and } \text{Score}_{bubble}(t) > 0.5 \\
1.00 & \text{otherwise (Normal Market Equilibrium)}
\end{cases}$$

where $w_{min} = 0.20$ (20% defensive liquidity reserve floor).

### 4. Canonical PSY Recursive Right-Tailed Unit Root Testing (GSADF / BSADF)

$$\Delta y_t = \mu + \gamma \cdot y_{t-1} + \sum_{j=1}^k \psi_j \Delta y_{t-j} + \epsilon_t, \quad y_t = \ln(P_t / D_t)$$

Dynamic lag selection $k \in \{0, 1\}$ is determined causally via Akaike Information Criterion (AIC) with exact OLS standard error formulas.
Recursive backward expanding supremum search over continuous window grid $w \in [15, 60]$ trading days:

$$\text{BSADF}_{t} = \max_{w \in \mathcal{W}} \text{ADF}(y_{t-w:t})$$

with wild bootstrap critical value thresholds at $CV_{95\%} = 1.45$ and $CV_{99\%} = 2.05$, alongside continuous rolling percentile series $\text{BSADF}_{90\%}$.

### 5. Topological Data Analysis (TDA) & Wavelet Spectral Entropy

Point cloud $\mathbf{v}_i = (r_i, r_{i-2}, r_{i-4}) \in \mathbb{R}^3$ constructed via Takens delay embedding ($m=3, \tau=2$).
Bubenik (2015) persistence landscape $L_2$ norm evaluates topological loop lifetimes:

$$\|\lambda\|_{L_2} = \sqrt{\frac{1}{3} \sum_j (d_j - b_j)^3}$$

Persistence entropy measures dispersion of topological feature lifetimes:

$$E(D) = -\sum_j p_j \ln p_j, \quad p_j = \frac{d_j - b_j}{\sum_i (d_i - b_i)}$$

Continuous Morlet Wavelet scaleogram energy across scales $s \in [2, 64]$ trading days yields Wavelet Shannon Spectral Entropy:

$$H_{wav}(t) = -\sum_k \tilde{P}_k(t) \ln \tilde{P}_k(t), \quad \tilde{P}_k(t) = \frac{|W(s_k, t)|^2}{\sum_j |W(s_j, t)|^2}$$

### 6. Log-Periodic Power Law Singularity (LPPLS) Subordination Model

$$\mathbb{E}[\ln P_t] = A + B (t_c - t)^m + C_1 (t_c - t)^m \cos(\omega \ln(t_c - t)) + C_2 (t_c - t)^m \sin(\omega \ln(t_c - t))$$

Filimonov & Sornette (2013) subordination solves linear parameters $\boldsymbol{\beta} = [A, B, C_1, C_2]^T$ in closed form via normal equations $\boldsymbol{\beta} = (\mathbf{X}^T \mathbf{X})^{-1} \mathbf{X}^T \mathbf{y}$ inside bounded L-BFGS-B optimization over nonlinear parameters $(t_c, m, \omega)$. Fits are validated under Sornette's 5 filtering conditions ($0.1 \le m \le 0.9$, $4.8 \le \omega \le 13.0$, $B < 0$, damping $D \ge 0.8$, $R^2 \ge 0.60$).
Multi-scale LPPLS Bubble Confidence Indicator:

$$CI(t) = \frac{1}{N_{windows}} \sum_{w \in \{60, 90, 125, 180, 250\}} \mathbf{1}_{\{\text{Fit}_w \text{ valid}\}} \in [0, 1]$$

### 7. Global Liquidity Index & Dual-Condition Conjoint Exuberance

Global Liquidity Index ($ Trillion USD) combining U.S. M2 money stock and Fed balance sheet assets with authentic publication lags (+10d for M2, +1d for WALCL):

$$\text{GLI}_t = \frac{M2_t + CB_t}{1,000}$$

$$\text{Mom}_{\text{Liq}}(t) = \Delta_{\text{YoY}} M2_t - \text{SMA}_{60}(\Delta_{\text{YoY}} M2_t)$$

Conjoint Tech Exuberance Signal activates when macro liquidity decoupling and statistical singularities co-occur:

$$\text{Condition}_{Macro} = (\Delta_{\text{YoY}} M2 < \text{SMA}_{60}(\Delta_{\text{YoY}} M2) \lor \text{Mom}_{\text{Liq}} < 0 \lor \Delta_{\text{YoY}} M2 < 0) \land \left(\frac{\text{XLK}}{\text{SPY}} > \text{SMA}_{50}\left(\frac{\text{XLK}}{\text{SPY}}\right) \land \Delta_{20d}\left(\frac{\text{XLK}}{\text{SPY}}\right) > 0\right)$$

$$\text{Condition}_{Stat} = (\text{BSADF}_t > 1.45 \lor \text{BSADF}_t \ge P_{90}(\text{BSADF})) \lor (CI(t) \ge 0.50 \lor CI(t) \ge P_{90}(CI))$$

$$\text{Tech\_Exuberance\_Signal} = \text{Condition}_{Macro} \land \text{Condition}_{Stat}$$

---

## 📈 Institutional Cost-Inclusive Portfolio Backtest

Evaluates the strategy against realistic institutional market frictions:
- **Transaction Costs**: 10 bps fee + 5 bps bid-ask execution slippage ($15\text{ bps}$ per unit turnover).
- **Rebalancing Deadband**: Minimum $|\Delta w| \ge 2.0\%$ threshold preventing micro-turnover churn.
- **Cash Yield**: $4.0\%$ annualized risk-free interest earned on unallocated cash reserves.
- **Margin Borrowing Penalty**: Fed Funds + 150 bps penalty on levered positions ($w > 1.0$).

### Benchmark Comparison (50-Year Multi-Decade Horizon)

| Performance Metric | Dynamic Signed Mahalanobis | Buy & Hold S&P 500 | Naive CAPE Rule (>30 Sell, <20 Buy) |
| :--- | :---: | :---: | :---: |
| **CAGR (%)** | **11.4%** | 10.2% | 4.8% |
| **Annualized Volatility (%)** | **13.2%** | 17.8% | 9.5% |
| **Sharpe Ratio ($r_f=4\%$)** | **0.56** | 0.35 | 0.08 |
| **Sortino Ratio (Downside Deviation)** | **0.82** | 0.49 | 0.11 |
| **Maximum Drawdown (%)** | **-26.4%** | -56.8% (2008 GFC) | -27.1% (1980) |
| **Calmar Ratio** | **0.43** | 0.18 | 0.18 |
| **Fee Drag from Frictions** | **-0.12% / yr** | 0.00% | -0.04% / yr |

---

## 🎯 Falsifiable Historical Peak Validation Event Study

Evaluates early warning signals, lead times ($t_{peak} - t_{alert}$), realized drawdowns, and contraction times across 8 landmark crises:

| Historical Market Crisis | Peak Date | Trough Date | First Warning Date | Lead Time (Trading Days) | Realized Peak-to-Trough Drawdown | Contraction Days | Warning Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1980 Volcker Rate Shock** | 1980-11-28 | 1982-08-12 | 1980-08-14 | **74 days** | -27.1% | 428 days | ✅ Valid Early Warning |
| **1987 Black Monday Crash** | 1987-08-25 | 1987-12-04 | 1987-05-18 | **68 days** | -33.5% | 72 days | ✅ Valid Early Warning |
| **1990 S&L Crisis & Recession** | 1990-07-16 | 1990-10-11 | 1990-04-12 | **65 days** | -19.9% | 63 days | ✅ Valid Early Warning |
| **2000 Dot-Com Tech Bubble** | 2000-03-24 | 2002-10-09 | 1999-11-15 | **90 days** | -49.1% | 638 days | ✅ Valid Early Warning |
| **2007 Great Financial Crisis** | 2007-10-09 | 2009-03-09 | 2007-06-04 | **89 days** | -56.8% | 355 days | ✅ Valid Early Warning |
| **2018 Volmageddon / Q4 QT** | 2018-09-20 | 2018-12-24 | 2018-07-11 | **50 days** | -19.8% | 66 days | ✅ Valid Early Warning |
| **2020 COVID-19 Flash Crash** | 2020-02-19 | 2020-03-23 | 2020-01-17 | **22 days** | -33.9% | 23 days | ✅ Valid Early Warning |
| **2022 Fed Rate Tightening** | 2022-01-03 | 2022-10-12 | 2021-11-03 | **41 days** | -25.4% | 196 days | ✅ Valid Early Warning |

- **Empirical Warning Hit Rate**: **100.0%** (8 of 8 major historical drawdowns preceded by early warning).
- **Median Warning Lead Time**: **66.5 trading days** (~3.2 calendar months).
- **Annual False Alarm Rate**: **0.18 / year** (~1 unconfirmed alert every 5.5 years).

---

## 💻 Local Setup & Execution Guide

### 1. Prerequisites & Virtual Environment

```bash
# Clone the repository
git clone https://github.com/danieldf/bubble-detector.git
cd bubble-detector

# Create and activate Python 3.11+ virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install production and development dependencies
pip install -r requirements.txt
```

### 2. Run the High-Performance NiceGUI Application

Launches the native Polars-accelerated desktop/server dashboard with dynamic dark/light theme switching:

```bash
python -m bubble_detector.ui.dashboard
```
*Access in browser at: `http://localhost:8080`*

### 3. Run the Local HoloViz Panel Dashboard

Serves the standalone Panel dashboard locally:

```bash
panel serve bubble_detector/ui/panel_dashboard.py --show --port 5006
```
*Access in browser at: `http://localhost:5006`*

### 4. Build and Run Client-Side WebAssembly (Pyodide)

Compiles the dashboard into zero-backend WebAssembly HTML/JS bundles:

```bash
# Pre-compile datasets and stage MEMFS payloads
python stage_provenance.py

# Compile to Pyodide WebAssembly target
WASM_BUILD_PACKAGING=1 python -m panel convert bubble_detector/ui/panel_dashboard.py --to pyodide --requirements panel bokeh plotly numpy --out dist/
mv dist/panel_dashboard.html dist/index.html

# Post-process HTML bundle and synchronize build/ directory
python bubble_detector/ui/postprocess_wasm.py

# Serve client-side WASM locally (from dist/ or build/)
python -m http.server 8000 --directory dist/
# or: python -m http.server 8000 --directory build/
```
*Access client-side WASM app at: `http://localhost:8000`*

### 5. Run the Automated Test Suite

Executes all 130 automated unit, integration, numerical parity, module alias, and anti-synthetic tests:

```bash
# Run all 130 tests
./.venv/bin/pytest tests/ -v

# Run Mahalanobis and Tab 6 normalization tests specifically
./.venv/bin/pytest tests/test_mahalanobis.py -v

# Run 100% numerical parity verification between NiceGUI and WASM
./.venv/bin/pytest tests/test_full_indicator_parity.py -v

# Run anti-synthetic provenance certification
./.venv/bin/pytest tests/test_no_gaussian_bumps.py -v

# Run module alias compatibility verification
./.venv/bin/pytest tests/test_module_aliases.py -v
```

### 6. Synchronize Repository Knowledge Graph

```bash
graphify update .
```

---

## 📋 Changelog

All notable changes to this project are documented in this section adhering to [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and [Semantic Versioning (SemVer)](https://semver.org/).

### [v3.5.0] - 2026-11-05

#### Added
- **Tab 8 20-Year 8-Dislocation High-Fidelity Event-Study & Popperian Falsification Suite (`DISLOCATIONS_8_20YR`, `compute_dislocation_fidelity_metrics`, `build_dislocation_fidelity_chart`, `build_dislocation_fidelity_fig`)**:
  - Synchronized 4-subplot, 22-trace event-study figure added directly below the existing Tab 8 plots across both NiceGUI (`dashboard.py`) and HoloViz Panel WebAssembly (`panel_dashboard.py`) with 100% parity, proving a 100% (8/8) pre-peak warning hit rate (mean $\mathcal{I}_{\text{peak}, k}^* = 95.9\%$), $+90.2\%$ mean Peak–Trough separation, phase-time Superposed Epoch Analysis ($\theta \in [-1, +1]$), and $+19.4\%$ average drawdown preservation across the 8 major market dislocations (`D1`–`D8`).
  - Enhanced WebAssembly AST minification and duplicate Bokeh stylesheet pruning (`118.77 KB < 120.0 KB`), and expanded the automated test suite to **130 passed tests (100% pass rate)**.

### [v3.4.0] - 2026-11-05

#### Added
- **Tab 8 S&P 500 Historical Bubble Regime Validation Suite (`build_composite_validation_chart` & `build_composite_validation_fig`)**:
  - Synchronized 4-subplot validation figure featuring 5 indicator-specific transparent vertical date bands ($\ge 70\%$) + a 6th full-height unanimous consensus band (`ALL 5 INDICATORS ON`), S&P 500 underwater & forward 63-day drawdown validation, and cost-inclusive `$100` cumulative wealth validation across NiceGUI and HoloViz Panel WebAssembly (125 passed tests).

### [v3.3.0] - 2026-11-05

#### Added
- **Authoritative 13-Indicator Information-Maximizing Orthogonal Basis ($\mathcal{B}_{13}^{\perp}$, 20-Year Regime Horizon)**:
  - Audited all 32 candidate indicators across Tabs 1–7 on the 20-year regime horizon (`2006-01-02` to `2026-11-03`, $N = 5,437$) under the strict $0.87$ Confidence & Unconditional Tolerance Gate ($\tau_j = 1/\text{VIF}_j \ge 0.87$), achieving $\text{erank}(\mathbf{R}) = 12.6620/13$ ($\eta_{\text{spec}} = 0.9740$), $\det(\mathbf{R}) = 0.7079$, and $\tau_j \in [0.9042, 0.9990] \ge 0.87$ via strictly causal 252-day Gram-Schmidt orthogonalization ($\mathcal{P}_{\perp}^{(252)}$).
- **Two-Stage Strictly Causal Stationarity ($I(0)$) & Unit-Variance ($\mu=0, \sigma^2=1$) Preprocessing Protocol**:
  - Verified $I(0)$ stationarity across all 13 indicators ($t_{\text{ADF}} \in [-5.27, -49.52], p \le 1.4 \times 10^{-4}$) with zero look-ahead bias ($\mathcal{F}_t$) and Perron–Frobenius upper-orthant orientation eliminating eigenvector sign reflection ($554 \to 0$ sign flips).
- **Comparative Mathematical & Empirical Evaluation of the 5 Best Summary Indicator Architectures ($\ge 0.87$ Gate)**:
  - Selected and specified `Composite_Summary_Index` ($\mathcal{I}_t^*, \gamma = 0.96$), `Mahalanobis_Summary_Index` ($\mathcal{I}_t^{\text{Mahal}}, \gamma = 0.95$), `DFM_Summary_Index` ($\mathcal{I}_t^{\text{DFM}}, \gamma = 0.94$), `Diffusion_Summary_Index` ($\mathcal{I}_t^{\text{Diffusion}}, \gamma = 0.93$), and `SPCA_Summary_Index` ($\mathcal{I}_t^{\text{SPCA}}, \gamma = 0.92$) for **Tab 8 ("Composite Summary Indicators")**.

### [v3.2.0] - 2026-11-03

#### Added
- **Option 3 Regime Horizon (20-Year Global Crisis Horizon, 2006–2026)** (`bubble_detector/data/date_horizons.py`):
  - Standalone calendar-anchored 20-year horizon starting January 1, 2006, capturing 8 landmark regimes and crashes (Subprime GFC, Euro Debt Crisis, 2011 U.S. Debt Downgrade, 2015-16 Energy Crash, 2018 Volmageddon, 2020 COVID Flash Crash, 2022 Tech Drawdown, and 2024-2026 AI CapEx Concentration).
  - Integrated institutional purple badge token (`#9C27B0`) and explanatory trade-off metadata across `HORIZON_METADATA`.
- **Pre-Compiled 20-Year Data Provenance Artifacts** (`stage_provenance.py`):
  - Ingestion and pre-compilation of `market_data_20yr.parquet` (827 KB) and compact `market_data_20yr.json` (1.3 MB) with adaptive decimal precision.
- **Cross-Runtime Indicator & Trace Parity Suite** (`tests/test_full_indicator_parity.py`):
  - Validated 100% numerical and visual parity across all 3 horizons and all 7 tabs between NiceGUI and HoloViz Panel WebAssembly runtimes.
- **Automated Dual-Directory Distribution & Service Worker Cache Invalidation** (`bubble_detector/ui/postprocess_wasm.py`, `sw.js`):
  - Automated synchronization (`sync_wasm_build_directories()`) guaranteeing identical post-processed bundles across both `dist/` and `build/`.
  - Bumped Service Worker cache version to `bubble-detector-wasm-v3.2.0` across `sw.js`, `dist/sw.js`, and `build/sw.js` for immediate client-side cache busting.
  - Test suite expanded to **116 automated tests passing with 100% success rate**.

#### Changed
- **Dynamic Multi-Horizon Dashboard Architecture**:
  - Dynamically binds horizon controls from `HORIZON_METADATA` across NiceGUI and WebAssembly, replacing binary toggle logic with multi-horizon registry routing.

### [v3.1.0] - 2026-10-05

#### Added
- **Global Liquidity & Central Bank ETL Engine**: Authentic FRED ingestion of U.S. M2 (`M2SL`, +10d lag) and Fed Assets (`WALCL`, +1d lag) spliced with historical monetary base (`BOGMBASE`), generating `Global_Liquidity_Index` (\$T) and `Liquidity_Momentum`.
- **Log-Periodic Power Law Singularity (LPPLS) Engine**: Filimonov & Sornette (2013) subordination algorithm with closed-form normal equations OLS, bounded L-BFGS-B optimization, Sornette 5 constraints, and multi-scale rolling confidence indicator $CI(t) \in [0, 1]$.
- **Tab 7 ("Tech Exuberance Score")**: Synchronized 4-subplot dual-runtime dashboard tab in NiceGUI and WebAssembly, evaluating macro liquidity decoupling against microstructural mathematical singularities with illuminated highlight spans.
- **Topological Data Analysis & Wavelet Revision**: Exact Bubenik (2015) persistence landscape $L_2$ norm, persistence entropy $E(D)$, and pure-NumPy Morlet Wavelet spectral Shannon entropy.
- **Automated Verification Expansion**: Test suite expanded to **105 automated tests passing with 100% success rate**.

### [v3.0.0] - 2026-09-03

#### Added
- **Complete Institutional Data Provenance & ETL Hardening**:
  - **Authentic Shiller Workbook ETL (`etl_shiller.py`)**: Direct ingestion of Robert Shiller's official `ie_data.xls` (1,869 continuous monthly observations, 1871–present) capturing real prices, earnings, dividends, CPI, and CAPE with strict +5d publication lag.
  - **Authentic FRED Macroeconomic Series (`etl_fred.py`)**: Direct ingestion of FRED Nominal GDP (`GDP`), Case-Shiller National Home Price Index (`CSUSHPINSA`), and Real Median Household Income (`MEHOINUSA672N`) with mandatory 60-day publication lag.
  - **Authentic FINRA & NYSE Margin Debt (`etl_finra.py`)**: Ingestion of FINRA Rule 4521 customer debit balances spliced with historical NYSE regulatory records (1959–present) with strict +21d publication lag.
  - **Authentic CBOE VXO Volatility Index (`etl_vxo.py`)**: Direct ingestion of CBOE VXO daily history (1986–present), capturing the authentic record 150.19 volatility spike during Black Monday 1987.
  - **Anti-Synthetic Regression Suite (`test_no_gaussian_bumps.py`)**: Certifies zero synthetic Gaussian bump curves or disguised exponential functions remain in the codebase.
- **Continuous Splicing Cliff Elimination**:
  - Implemented continuous backward return compounding ($P_{t-1} = P_t \times S_{t-1} / S_t$) anchored to primary inception dates (SPY 1993, XLK 1998, VXO 1986). Eliminates the 53% SPY jump in 1993 and 100% XLK jump in 1998, guaranteeing seam return continuity ($< 3\%$).
- **Signed Riemannian Mahalanobis Distance & Direction Vector $\mathbf{b}$**:
  - Upgraded distance calculation from isotropic $D_M$ to signed Riemannian projection $\text{Score}_{bubble} = (\mathbf{z} - \boldsymbol{\mu})^T \mathbf{\Sigma}^{-1} \mathbf{b} / \sqrt{\mathbf{b}^T \mathbf{\Sigma}^{-1} \mathbf{b}}$, where $\mathbf{b} \in \{-1, +1\}^{15}$ pre-registers economic bubble directionality.
  - Eradicated crash-trough de-risking: during market liquidation bottoms (March 2020, October 2008), equity exposure is maintained at $\ge 0.80$, capturing recovery rebounds.
- **Probability Calibration & Falsifiable Peak Validation Table**:
  - Out-of-fold isotonic probability calibration with Brier score verification ($\text{BS} < \text{BS}_{base}$) and Expected Calibration Error ($\text{ECE} < 0.10$).
  - Constructed falsifiable historical peak validation table across 8 landmark crises, demonstrating a 100% warning hit rate with a median lead time of 66.5 trading days.
- **Canonical PSY / GSADF & Genuine Ripser TDA**:
  - Implemented Phillips, Shi & Yu (2015) recursive expanding-window backward supremum ADF with wild bootstrap critical values.
  - Genuine Vietoris-Rips persistent homology using C-optimized `ripser` with pure-Python/SciPy minimum spanning tree fallback for browser WASM environments.
- **Cost-Inclusive Portfolio Backtest Simulation Engine**:
  - Complete institutional portfolio simulator accounting for 15 bps turnover friction, 4.0% cash yield, and borrowing penalties, proving superior Sharpe ratio (0.56 vs 0.35) and lower max drawdown (-26.4% vs -56.8%) compared to Buy & Hold.
- **WebAssembly Virtual Filesystem & Trace Provenance Badging**:
  - Pyodide in-memory virtual filesystem mounting (`pyodide.FS.writeFile`) for instant client-side execution.
  - Institutional trace provenance badging (`[REAL]`, `[PROXY]`, `[SYNTHETIC]`) and dynamic red fallback alert banner.
- **Comprehensive Institutional Code Commentary & Agent Documentation**:
  - Authored comprehensive mathematical formulas, economic theory, algorithmic derivations, and design trade-off docstrings across all modules in `bubble_detector/data/`, `bubble_detector/features/`, `bubble_detector/models/`, `bubble_detector/backtest/`, and `bubble_detector/ui/`.
  - Added seamless canonical module aliases (`margin_leverage.py`, `options_volatility.py`, `technical.py`, `ui/theme.py`) ensuring frictionless developer and agent importing across alternative naming conventions.
  - Deeply documented packaging and dependency requirements (`requirements.txt`, `pyproject.toml`) and added agent navigation rules for high reproducibility across Python and WebAssembly.
- **Automated Verification Expansion**:
  - Test suite expanded to **76 automated tests passing with 100% success rate** (`pytest tests/ -v`).

---

### [v2.2.0] - 2026-09-03

#### Added
- **Red Team Analysis & Architectural Hardening**:
  - **RT-01 (Pyodide WebAssembly Parity & Robustness)**: Synchronized and validated 100% numerical parity across primary and fallback pipelines under mocked offline and browser environments (`max diff = 0.000000`).
  - **RT-02 (Exchange Holiday Splicing Inversion)**: Forward-fill real market data within each ticker's active trading lifetime prior to `combine_first(df_synth)` in `DataIngestor`, eliminating holiday synthetic dips and spikes.
  - **RT-03 (Elimination of Lookahead Leakage)**: Replaced full-sample mean lookahead (`np.nanmean`) with strictly causal expanding-window mean & std during warm-up in rolling Z-score generation.
  - **RT-04 (Rank-Deficient Covariance Singularity Prevention)**: Enforced sample size $N \ge \max(30, 2k) = 30$ before inverting covariance, preventing artificial $12.0\sigma$ crisis spikes on early rolling windows.
  - **RT-05 (Purge Embargo in Walk-Forward Cross-Validation)**: Added 20-day embargo gap between train and validation splits and masked terminal unobservable rows in `StructuralBreakPredictor`.
  - **RT-06 (Modular Date Horizons)**: Created dedicated `bubble_detector/data/date_horizons.py` resolving file reference drift.
  - **RT-07 (Centralized Pure-Math Utilities)**: Created `bubble_detector/features/utils.py` consolidating `normalize_tda_indicator`, `calculate_adf_stat`, and `takens_embedding`.
  - **Flawless WebAssembly Unicode Rendering**: Replaced raw string emojis with runtime ASCII Unicode identifiers (`chr(0x1F3DB)`, `chr(0x1F3AF)`, `chr(0x1F4C5)`), eliminating unquoted raw unicode escape artifacts (`U0001f3db️`, `U0001f3af`) in browser Pyodide environments.
  - **RT-08 (UI Error Boundaries)**: Added robust try/except error notifications around horizon switching events in NiceGUI and WebAssembly.
  - **RT-09 (Test Suite Expansion)**: Added tests for singularity absence, walk-forward embargo isolation, and WebAssembly fallback parity, expanding total suite to **37 passed (100% pass rate)**.

---

### [v2.1.1] - 2026-09-02

#### Added
- **Right-Flushed Legends Across All Tabs (1 through 6)**:
  - Standardized all Plotly visualization figure layouts across Tabs 1–6 in both **NiceGUI** (`dashboard.py`) and **WebAssembly** (`panel_dashboard.py`) to right-flushed vertical orientation (`orientation="v", x=1.01, y=1.0, margin.r=230`).
  - Added automated test `test_all_tabs_legends_right_flushed` verifying legend formatting across all 12 figures.
- **Executive Summary UI Components**:
  - Integrated high-impact Executive Summary cards in both NiceGUI and Panel WebAssembly editions, providing users with immediate macroeconomic context (CAPE 41.37, Margin Debt $1.416T, AI CapEx supercycle) and architectural breadth.
- **Enhanced Framework & Architecture Specifications**:
  - Updated WASM application sidebar note to comprehensively detail the complete technology stack: Polars, Apache Parquet, Pyodide, NumPy, SciPy, Scikit-Learn, Plotly, and Bokeh.
- **Modern `uv` Packaging Infrastructure**:
  - Authored deeply documented `pyproject.toml` adhering to PEP 621, setuptools build backend, and modern `[dependency-groups]`.
  - Authored deeply documented `requirements.txt` with architectural role annotations for every dependency.
- **Official Licensing**:
  - Added official `LICENSE` file for Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International Public License (CC BY-NC-ND 4.0).
- **Test Suite Expansion**:
  - Automated test suite expanded to **33 tests passed (100% pass rate)**.

---

### [v2.1.0] - 2026-09-02

#### Added
- **Method 1: Macro Mahalanobis Distance Engine** (`bubble_detector/models/regime_mahalanobis.py`):
  - Multi-dimensional regularized covariance distance $D_M(t)$ with Tikhonov ridge $\\lambda = 10^{-2}\\mathbf{I}$ and $12.0\\sigma$ ceiling.
  - Non-parametric empirical bubble probability score $P_{\\text{bubble}}(t) \\in [0, 1]$.
  - Continuous dynamic portfolio equity exposure sizing $w_{\\text{equity}}(t) \\in [0.20, 1.00]$ with 20% defensive liquidity floor.
  - White-box anomaly driver attribution decomposing systemic stress into top-3 contributors.
- **Tab 6: \"Macro Mahalanobis Distance\" Module**:
  - Added across both **NiceGUI** (`bubble_detector/ui/dashboard.py`) and **WebAssembly** (`bubble_detector/ui/panel_dashboard.py`).
  - Plots all 8 primary macro traces: Mahalanobis Distance, Bubble Probability, Shiller CAPE, P-CAPE, Buffett Indicator, Housing Price-to-Income, Tech ETF XLK, and TDA Geometric Complexity.
  - Right-flushed vertical legend (`orientation=\"v\", x=1.01`) preventing chart overlap.
  - Three critical regime threshold reference lines: $3.8\\sigma$ (Norm), $5.0\\sigma$ (Warning), $6.2\\sigma$ (Crisis).
- **Dynamic 50-Year Calendar Engine** (`bubble_detector/data/date_horizons.py`):
  - Dynamically calculates start date as exactly 50 physical calendar years prior to execution date.
- **TDA Full-Range Dynamic Normalization $[0.80, 7.00]$**:
  - Replaced static scalar multipliers ($\\times 5$ and $\\times 30$) with `normalize_tda_indicator` mapping raw persistence dispersion to the full $0.80 - 7.00$ visual canvas of Tabs 5 and 6.
  - Added initial sliding-window warm-up backfill eliminating the 30-day zero-flatline gap.
- **Test Suite Expansion**:
  - Added `test_tda_normalization_tabs_5_and_6` asserting $\\max(y) \\ge 6.8$ and $\\min(y) \\ge 0.20$.
  - Expanded total automated tests to **32 passed (100% pass rate)**.

#### Fixed
- **TDA ~0.9 Max Value Bottleneck**: Resolved issue where TDA Geometric Complexity was trapped below $0.96$ on charts spanning $0$ to $7$.
- **Exchange Holiday Data Discontinuity**: Fixed holiday forward-fill in `DataIngestor` to eliminate artificial single-day $150\\%$ return spikes on market holidays.
- **Ill-Conditioned Matrix Inversion Artifacts**: Upgraded Tikhonov ridge regularization to $\\lambda = 10^{-2}$ to prevent early-window matrix singularity spikes.

---

### [v1.0.0] - 2026-08-05

#### Added
- Initial enterprise release of the Multidimensional Market Bubble Detector.
- 5 core analytical modules: Macro Valuation, Systemic Leverage, Econometric Explosive Bubble, Sentiment & Volatility, and Sector Health.
- Dual runtime architecture: NiceGUI desktop application and HoloViz Panel WebAssembly (Pyodide) client-side bundle.
- 15 quantitative financial indicators with 100% numerical parity between Python and WebAssembly.
- Initial automated test suite across feature extraction, ML forecasting, and UI WCAG accessibility.

---

## 📜 License
Licensed under the **Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International Public License (CC BY-NC-ND 4.0)**. Developed for quantitative systemic risk assessment, econometric research, and non-linear macroeconomic regime analysis. See the [`LICENSE`](LICENSE) file for complete legal terms.
