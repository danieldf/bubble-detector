PYTHON := ./.venv/bin/python
PYTEST := ./.venv/bin/pytest
PANEL  := ./.venv/bin/panel
DATE   ?=
LIVE_URL := https://danieldf.github.io/bubble-detector/

.PHONY: help dataset dataset-offline provenance studies plots pdfs wasm test e2e e2e-live verify graph nicegui

help: ## Show available make targets
	@grep -E '^[a-zA-Z0-9_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

dataset: ## Full online update cycle: provenance, studies, 30 4K plots, 3 PDFs, WASM & graph (opt: DATE=YYYY-MM-DD)
	PYTHONPATH=. $(PYTHON) scripts/refresh_dataset.py $(if $(DATE),--date $(DATE),)

dataset-offline: ## Rebuild studies, plots, PDFs, WASM & graph from existing staged provenance (no network)
	PYTHONPATH=. $(PYTHON) scripts/refresh_dataset.py --no-refresh

provenance: ## Refresh upstream FRED/Shiller/FINRA/Yahoo provenance and precompile horizons
	PYTHONPATH=. $(PYTHON) stage_provenance.py --refresh

studies: ## Recompute Appendix B.3 (FRED DTB3) and Sector Dislocation empirical JSON results
	PYTHONPATH=. $(PYTHON) HighFidelityEventStudy/compute_appendix_b3_backtest.py
	PYTHONPATH=. $(PYTHON) SectorDislocationStudy/scripts/run_full_sector_study.py

plots: ## Regenerate all 30 4K PNG plots (12 HXGA + 18 HUXGA)
	PYTHONPATH=. $(PYTHON) HighFidelityEventStudy/generate_high_fidelity_plots.py
	PYTHONPATH=. $(PYTHON) SectorDislocationStudy/scripts/generate_sector_4k_plots.py

pdfs: ## Compile all 3 Typst PDF reports
	PYTHONPATH=. $(PYTHON) HighFidelityEventStudy/generate_executive_pdf.py
	PYTHONPATH=. $(PYTHON) HighFidelityEventStudy/generate_whitepaper_pdf.py
	PYTHONPATH=. $(PYTHON) SectorDislocationStudy/scripts/generate_sector_pdf.py

wasm: ## Build and postprocess Panel Pyodide WASM bundle (dist/ & build/)
	mkdir -p dist build
	WASM_BUILD_PACKAGING=1 PYTHONPATH=. $(PANEL) convert bubble_detector/ui/panel_dashboard.py --to pyodide --requirements panel bokeh plotly numpy --out dist/
	mv dist/panel_dashboard.html dist/index.html
	cp data/provenance/*.parquet dist/
	cp data/provenance/*.json dist/
	PYTHONPATH=. $(PYTHON) bubble_detector/ui/postprocess_wasm.py
	cp dist/index.html build/index.html
	cp dist/sw.js build/sw.js

test: ## Run full pytest verification suite
	PYTHONPATH=. $(PYTEST) tests/ -q

e2e: ## Run local 1440x900 Playwright Chromium E2E against dist/
	PYTHONPATH=. $(PYTHON) scripts/verify_wasm_e2e.py --dir dist --timeout 180

e2e-live: ## Run 1440x900 Playwright Chromium canary E2E against GitHub Pages
	PYTHONPATH=. $(PYTHON) scripts/verify_wasm_e2e.py --url $(LIVE_URL) --timeout 180

verify: test e2e ## Run full local verification (pytest + Playwright E2E)

graph: ## Synchronize graphify knowledge graph
	graphify update .

nicegui: ## Launch NiceGUI server-side dashboard
	PYTHONPATH=. $(PYTHON) bubble_detector/ui/dashboard.py
