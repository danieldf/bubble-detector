"""
Post-Processing Utility for Panel WebAssembly Compiled Artifacts (`dist/index.html`).
===================================================================================

WebAssembly Compilation & Virtual Filesystem Architecture:
----------------------------------------------------------
When compiling interactive Python dashboards to client-side WebAssembly via HoloViz Panel
(`panel convert bubble_detector/ui/panel_dashboard.py --to pyodide --out dist/`),
the resulting static HTML file requires targeted post-processing to function deterministically
and securely in sandboxed browser runtimes:

1. Closed Two-Phase Deterministic Package Loader (Zero Runtime PyPI Resolution):
   - Phase 1 loads all 24 native Pyodide v0.29.3 lockfile packages in one parallel
     `pyodide.loadPackage([...])` batch.
   - Phase 2 installs all 11 SHA-256-verified pure-Python wheels (slim HoloViz CDN wheels
     for Bokeh & Panel; `panel-material-ui` excluded) via `micropip.install([...], deps=False)`
     from same-origin `./wheels/*.whl`, with automatic fallback to immutable CDN `.whl` URLs
     (`deps=False`). Zero PyPI Simple API metadata resolution occurs at runtime.
2. Overlapped In-Memory Virtual Filesystem (MEMFS) Pre-Loading:
   Fetches pre-staged JSON datasets concurrently (`Promise.all`) starting at t=0, overlapping
   network transfer with `loadPyodide()` and wheel installation, then mounts each into MEMFS
   via `pyodide.FS.writeFile(ds, t)`.
3. Asset Hygiene & Unicode Integrity:
   Deduplicates `<script src>` / `<link href>` tags, removes unused `maplibre-gl.css`, replaces
   404 `./favicon.ico` with an inline SVG data URI, and decodes escaped 32-bit Unicode emojis.
4. XSS-Safe Error Boundary & Recovery UX:
   Renders runtime errors exclusively via `.textContent` (never `.innerHTML`), logs diagnostics
   to `console.error`, and offers both Retry and Clear Cache & Hard Reload controls.
5. F-String-Safe AST & Token Minification (< 120 KB HTML Ceiling):
   Strips docstrings, annotations, and dead host/build-only branches while preserving Python 3.12+
   f-string token spacing via `FSTRING_START`/`FSTRING_END` depth tracking.
"""

from __future__ import annotations

import ast
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tokenize

_ROOT_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)

from bubble_detector.ui.wasm_manifest import (
    BOKEH_VERSION,
    PANEL_VERSION,
    PURE_PYTHON_WHEELS,
    PYODIDE_NATIVE_PACKAGES,
    PYODIDE_VERSION,
    REQUIRED_RUNTIME_IMPORTS,
    cdn_wheel_urls,
    manifest_lock_hash,
    stage_wasm_wheels,
)

# Inline vector favicon eliminating HTTP 404 on ./favicon.ico
_INLINE_FAVICON_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
    "%3Crect width='32' height='32' rx='6' fill='%231A237E'/%3E"
    "%3Cpath d='M5 23L11 16L16 19L22 10L27 13' fill='none' stroke='%2300E5FF' "
    "stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E"
)

_MAX_HTML_BYTES = 120 * 1024


def _dedupe_head_assets(content: str) -> str:
    """Remove unused maplibre-gl CSS, duplicate pn-loading styles, and duplicate external <script>/<link> tags."""
    # Remove unused maplibre-gl stylesheet (no map traces in dashboard)
    content = re.sub(
        r'<link\b[^>]*maplibre-gl[^>]*>\s*',
        '',
        content,
        flags=re.IGNORECASE,
    )

    # Replace missing ./favicon.ico link with inline SVG data URI
    content = re.sub(
        r'<link\b[^>]*rel=["\']icon["\'][^>]*href=["\']\.?/?favicon\.ico["\'][^>]*>',
        f'<link rel="icon" type="image/svg+xml" href="{_INLINE_FAVICON_URI}">',
        content,
        flags=re.IGNORECASE,
    )

    # Strip HTML template comments & collapse redundant whitespace inside <style> blocks
    content = re.sub(r"<!--.*?-->\s*", "", content, flags=re.DOTALL)
    content = re.sub(
        r"(<style\b[^>]*>)(.*?)(</style>)",
        lambda m: m.group(1) + re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", m.group(2), flags=re.DOTALL)).strip() + m.group(3),
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # Deduplicate identical :host(.pn-loading):before <style> blocks (keep first)
    seen_pn_style = False

    def _dedupe_pn_style(m: re.Match[str]) -> str:
        nonlocal seen_pn_style
        block = m.group(0)
        if ":host(.pn-loading):before" in block and "mask-size" in block:
            if seen_pn_style:
                return ""
            seen_pn_style = True
        return block

    content = re.sub(r"<style\b[^>]*>.*?</style>\s*", _dedupe_pn_style, content, flags=re.DOTALL | re.IGNORECASE)

    # Deduplicate <link ... href="..."> keeping first occurrence (never strip bokeh-mathjax)
    seen_hrefs: set[str] = set()

    def _dedupe_link(m: re.Match[str]) -> str:
        tag = m.group(0)
        mh = re.search(r'\bhref=["\']([^"\']+)["\']', tag, flags=re.IGNORECASE)
        if not mh:
            return tag
        href = mh.group(1)
        if href in seen_hrefs:
            return ""
        seen_hrefs.add(href)
        return tag

    content = re.sub(r"<link\b[^>]*>\s*", _dedupe_link, content, flags=re.IGNORECASE)

    # Deduplicate external <script ... src="..."> keeping first occurrence (never touch inline scripts)
    seen_srcs: set[str] = set()

    def _dedupe_script(m: re.Match[str]) -> str:
        tag = m.group(0)
        ms = re.search(r'\bsrc=["\']([^"\']+)["\']', tag, flags=re.IGNORECASE)
        if not ms:
            return tag
        src = ms.group(1)
        if src in seen_srcs:
            return ""
        seen_srcs.add(src)
        return tag

    content = re.sub(r"<script\b[^>]*\bsrc=[^>]*></script>\s*", _dedupe_script, content, flags=re.IGNORECASE)
    return content


def _build_runtime_enhancements_js() -> str:
    """Compact client-side boot checklist, XSS-safe error boundary, a11y, legend resize, hash routing & SW hook."""
    # Minified single-line-ish JS keeping dist/index.html comfortably < 120 KB while preserving full functionality.
    return (
        '<script id="wasm-runtime-enhancements">'
        "function updateProgressChecklist(s,t,l){"
        "const i=document.getElementById('step-'+s);if(!i)return;"
        "const ic=i.querySelector('.checklist-icon'),sp=i.querySelector('span:last-child');"
        "if(l&&sp)sp.textContent=l;"
        "i.classList.remove('active','done');"
        "if(t==='active'){i.classList.add('active');if(ic)ic.textContent='⏳';}"
        "else if(t==='done'){i.classList.add('done');if(ic)ic.textContent='🟩';}"
        "const st=document.getElementById('boot-status');if(st&&l)st.textContent=l;}"
        "function dismissSplashScreen(){"
        "const sp=document.getElementById('wasm-splash-overlay');"
        "if(sp){sp.style.opacity='0';sp.style.pointerEvents='none';"
        "setTimeout(()=>{sp.remove();document.body.classList.remove('pn-loading');},400);}"
        "else{document.body.classList.remove('pn-loading');}}"
        "async function clearCacheAndReload(){"
        "try{if('caches' in window){const ks=await caches.keys();await Promise.all(ks.map(k=>caches.delete(k)));}"
        "if('serviceWorker' in navigator){const rs=await navigator.serviceWorker.getRegistrations();await Promise.all(rs.map(r=>r.unregister()));}}"
        "catch(e){console.warn('Cache reset warning:',e);}"
        "window.location.reload();}"
        "function showFatalErrorUI(err){"
        "console.error('[WASM Fatal]',err);"
        "dismissSplashScreen();document.body.classList.remove('pn-loading');"
        "if(document.getElementById('wasm-fatal-error'))return;"
        "const el=document.createElement('div');el.id='wasm-fatal-error';el.setAttribute('role','alert');"
        "el.style.cssText='margin:2rem;padding:1.5rem;background:#2A1515;border:1px solid #FF5252;color:#FFF;border-radius:8px;font-family:monospace;white-space:pre-wrap;';"
        "const h=document.createElement('h3');h.textContent='⚠️ WebAssembly Initialization Error';"
        "const p=document.createElement('p');p.textContent=String(err&&err.message?err.stack||err.message:err);"
        "const row=document.createElement('div');row.style.cssText='display:flex;gap:10px;flex-wrap:wrap;margin-top:12px;';"
        "const b1=document.createElement('button');b1.textContent='Retry Application';"
        "b1.style.cssText='background:#0288D1;color:#fff;border:none;padding:8px 16px;border-radius:6px;cursor:pointer;font-weight:600;';"
        "b1.addEventListener('click',()=>window.location.reload());"
        "const b2=document.createElement('button');b2.textContent='Clear Cache & Hard Reload';"
        "b2.style.cssText='background:#334155;color:#fff;border:1px solid #64748B;padding:8px 16px;border-radius:6px;cursor:pointer;font-weight:600;';"
        "b2.addEventListener('click',clearCacheAndReload);"
        "row.append(b1,b2);el.append(h,p,row);document.body.prepend(el);}"
        "function initKeyboardAccessibility(){"
        "const sb=document.getElementById('sidebar-button');"
        "if(sb){sb.setAttribute('tabindex','0');sb.setAttribute('role', 'button');sb.setAttribute('aria-label','Toggle sidebar calibration controls');"
        "sb.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();sb.click();}});}"
        "document.querySelectorAll('.fullscreen-button').forEach(b=>{"
        "b.setAttribute('tabindex','0');b.setAttribute('role', 'button');b.setAttribute('aria-label','Toggle fullscreen view');"
        "b.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();b.click();}});});"
        "const hd=document.querySelector('header,.header,#header,.fast-header');if(hd)hd.setAttribute('role', 'banner');"
        "const nv=document.querySelector('nav,#sidebar,.sidebar,.fast-sidebar');if(nv)nv.setAttribute('role', 'navigation');"
        "const mn=document.querySelector('main,#main,.main,#content');if(mn)mn.setAttribute('role', 'main');"
        "if(!document.getElementById('a11y-status-announcer')){"
        "const a=document.createElement('div');a.id='a11y-status-announcer';a.setAttribute('aria-live', 'polite');a.setAttribute('aria-atomic','true');a.className='sr-only';document.body.appendChild(a);}}"
        "function _qAll(sel,root=document){const out=[];(function w(n){if(!n)return;if(n.nodeType===1){if(n.matches&&n.matches(sel))out.push(n);if(n.shadowRoot)w(n.shadowRoot);}const ch=n.childNodes;if(ch)for(let i=0;i<ch.length;i++)w(ch[i]);})(root);return out;}"
        "let _rlTimer=null;function scheduleLegendReflow(ms=180){clearTimeout(_rlTimer);_rlTimer=setTimeout(handleResponsiveLegends,ms);}"
        "function handleResponsiveLegends(){"
        "if(!window.Plotly)return;"
        "_qAll('.js-plotly-plot').forEach(el=>{"
        "if(!el._fullLayout)return;"
        "const w=(el.parentElement?el.parentElement.getBoundingClientRect().width:0)||el.getBoundingClientRect().width||window.innerWidth;"
        "if(w<=0)return;"
        "const nar=w<820||window.innerWidth<1024;"
        "Plotly.relayout(el,nar?"
        "{'legend.orientation':'h','legend.x':0,'legend.y':-0.22,'legend.xanchor':'left','legend.yanchor':'top','margin.l':45,'margin.r':20,'margin.t':60,'margin.b':90}:"
        "{'legend.orientation':'v','legend.x':1.01,'legend.y':1,'legend.xanchor':'left','legend.yanchor':'top','margin.l':40,'margin.r':230,'margin.t':60,'margin.b':40});"
        "try{Plotly.Plots.resize(el);}catch(_){}});"
        "}"
        "window.addEventListener('resize',()=>scheduleLegendReflow(120));"
        "function initHashRouting(){"
        "const slug=t=>(t||'').toLowerCase().trim().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'');"
        "const parse=()=>{const q=new URLSearchParams(window.location.hash.replace(/^#/,''));return{tab:q.get('tab'),horizon:q.get('horizon')};};"
        "const curTab=()=>{const a=_qAll('.bk-tab.bk-active,[role=\"tab\"][aria-selected=\"true\"],.tab.active')[0];return a&&a.textContent?slug(a.textContent):null;};"
        "const curH=()=>{const s=_qAll('#sidebar select,.sidenav select,select.bk-input')[0];const v=s&&s.value||'';return v.includes('Option 3')||v==='option_3'?'option_3':v.includes('Option 2')||v==='option_2'?'option_2':'option_1';};"
        "const setH=(t,h)=>{const nh='#tab='+(t||curTab()||'macro-valuation')+'&horizon='+(h||curH()||'option_1');if(window.location.hash!==nh)history.pushState(null,'',nh);};"
        "const _r=()=>requestAnimationFrame(handleResponsiveLegends);"
        "const sync=()=>{const st=parse();if(st.tab)_qAll('.bk-tab,[role=\"tab\"],.tab').forEach(b=>{if(b.textContent&&slug(b.textContent).includes(slug(st.tab)))b.click();});"
        "if(st.horizon)_qAll('#sidebar select,.sidenav select,select.bk-input').forEach(s=>{for(const o of s.options){if(o.value===st.horizon||(st.horizon==='option_3'&&o.text.includes('Option 3'))||(st.horizon==='option_2'&&o.text.includes('Option 2'))||(st.horizon==='option_1'&&o.text.includes('Option 1'))){if(s.value!==o.value){s.value=o.value;s.dispatchEvent(new Event('change',{bubbles:true,composed:true}));}}}});_r();scheduleLegendReflow(220);};"
        "const bind=()=>{_qAll('.bk-tab,[role=\"tab\"],.tab').forEach(b=>{if(!b.dataset.hashBound){b.dataset.hashBound='true';b.addEventListener('click',()=>{_r();setTimeout(()=>{const sg=b.textContent?slug(b.textContent):null;if(sg)setH(sg,null);},180);scheduleLegendReflow(220);setTimeout(bind,400);});}});"
        "_qAll('#sidebar select,.sidenav select,select.bk-input').forEach(s=>{if(!s.dataset.hashBound){s.dataset.hashBound='true';s.addEventListener('change',()=>{const v=s.value||'';setH(null,v.includes('Option 3')||v==='option_3'?'option_3':v.includes('Option 2')||v==='option_2'?'option_2':'option_1');scheduleLegendReflow(260);});}});"
        "const sb=document.getElementById('sidebar-button');if(sb&&!sb.dataset.rlBound){sb.dataset.rlBound='true';sb.addEventListener('click',()=>scheduleLegendReflow(240));}};"
        "window.addEventListener('popstate',sync);window.addEventListener('hashchange',sync);"
        "try{new MutationObserver(()=>scheduleLegendReflow(220)).observe(document.body,{childList:true,subtree:true});}catch(_){}"
        "let c=0;const tm=setInterval(()=>{bind();c++;if(c===3)sync();if(c>=16)clearInterval(tm);},500);}"
        "function _bindPopFocus(){document.addEventListener('click',e=>{const p=e.composedPath?e.composedPath():[];const b=p.find(n=>n&&n.classList&&n.classList.contains('kpi-close'));if(b){const id=b.getAttribute('commandfor');const r=b.getRootNode?b.getRootNode():document;setTimeout(()=>{const t=id&&r.querySelector?r.querySelector('button.kpi-sup[commandfor=\"'+id+'\"]'):null;if(t)t.focus();},0);}},true);}"
        "_bindPopFocus();"
        "initHashRouting();"
        "if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(e=>console.warn('SW registration failed:',e));"
        "if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',initKeyboardAccessibility);else initKeyboardAccessibility();"
        "</script>"
    )


def _strip_wasm_python(raw_py: str) -> str:
    """AST-prune dead host/build-only code and minify Python without corrupting f-strings."""
    tree = compile(raw_py, "<wasm>", "exec", flags=ast.PyCF_ONLY_AST | ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)

    class _StripWasmAST(ast.NodeTransformer):
        def visit_FunctionDef(self, node: ast.FunctionDef):
            # Drop server-only precompile & packaging proxy helpers (never called inside Pyodide)
            if node.name in ("precompile_wasm_parquet_datasets", "_build_packaging_proxy_fig"):
                return None
            self.generic_visit(node)
            node.returns = None
            for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                a.annotation = None
            if node.args.vararg:
                node.args.vararg.annotation = None
            if node.args.kwarg:
                node.args.kwarg.annotation = None
            return node

        def visit_If(self, node: ast.If):
            # Drop dead `if os.environ.get('WASM_BUILD_PACKAGING') == '1': ...` and server-only `pn.serve` guards
            try:
                test_src = ast.unparse(node.test)
            except Exception:
                test_src = ""
            if "__name__" in test_src and "PANEL_CONVERT" in test_src:
                return None
            if "WASM_BUILD_PACKAGING" in test_src and "==" in test_src and "__name__" not in test_src:
                if node.orelse:
                    visited_else = [self.visit(s) for s in node.orelse]
                    visited_else = [s for s in visited_else if s is not None]
                    return visited_else if visited_else else None
                return None
            self.generic_visit(node)
            return node

        def visit_Assign(self, node: ast.Assign):
            # Drop dead parquet_candidates list & replace WASM_BUILD_PACKAGING ternary for PLOTLY_TEMPLATE
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                tname = node.targets[0].id
                if tname == "parquet_candidates":
                    return None
                if tname == "PLOTLY_TEMPLATE" and isinstance(node.value, ast.IfExp):
                    return ast.Assign(targets=node.targets, value=node.value.orelse, lineno=getattr(node, "lineno", 1))
            self.generic_visit(node)
            return node

        def visit_AnnAssign(self, node: ast.AnnAssign):
            self.generic_visit(node)
            if node.value is not None:
                return ast.Assign(targets=[node.target], value=node.value, lineno=getattr(node, "lineno", 1))
            return None

        def visit_Try(self, node: ast.Try):
            self.generic_visit(node)
            unparsed_try = ast.unparse(ast.Module(body=node.body, type_ignores=[]))
            if ("import polars" in unparsed_try or "from bubble_detector" in unparsed_try) and node.handlers:
                hb = node.handlers[0].body
                if len(hb) == 1 and isinstance(hb[0], ast.Pass):
                    return None
                return hb
            return node

    tree = _StripWasmAST().visit(tree)
    ast.fix_missing_locations(tree)

    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            stmts = getattr(node, field, None)
            if isinstance(stmts, list) and len(stmts) > 1:
                new_stmts = [
                    s for s in stmts
                    if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str))
                ]
                if not new_stmts:
                    new_stmts = [stmts[0]]
                setattr(node, field, new_stmts)

    min_py = ast.unparse(tree)
    min_py = re.sub(r"(?m)^(    )+", lambda m: " " * (len(m.group(0)) // 4), min_py)

    # Strip spaces around operators ONLY OUTSIDE f-strings (prevents Python 3.12+ `{`/`}` OP corruption!)
    fstart_tok = getattr(tokenize, "FSTRING_START", None)
    fend_tok = getattr(tokenize, "FSTRING_END", None)
    fmiddle_tok = getattr(tokenize, "FSTRING_MIDDLE", None)

    lines = min_py.splitlines(keepends=True)
    tokens = list(tokenize.generate_tokens(io.StringIO(min_py).readline))
    line_ops: list[list[tuple[int, int]]] = [[] for _ in range(len(lines) + 1)]
    fstring_depth = 0
    for tok in tokens:
        ttype, tstr, (srow, scol), (erow, ecol), _ = tok
        if fstart_tok is not None and ttype == fstart_tok:
            fstring_depth += 1
            continue
        if fend_tok is not None and ttype == fend_tok:
            fstring_depth = max(0, fstring_depth - 1)
            continue
        if fmiddle_tok is not None and ttype == fmiddle_tok:
            continue
        if fstring_depth > 0:
            continue
        if ttype == tokenize.OP and srow == erow and tstr not in ("{", "}"):
            line_ops[srow].append((scol, ecol))

    new_lines: list[str] = []
    for idx_l, line in enumerate(lines, start=1):
        ops = line_ops[idx_l]
        if ops:
            ind_len = len(line) - len(line.lstrip(" "))
            chars = list(line)
            for scol, ecol in reversed(ops):
                while ecol < len(chars) and chars[ecol] == " ":
                    del chars[ecol]
                while scol > ind_len and chars[scol - 1] == " ":
                    del chars[scol - 1]
                    scol -= 1
            line = "".join(chars)
        new_lines.append(line)
    return "".join(new_lines)


def _prune_unused_bokeh_defs(doc: dict) -> None:
    """Losslessly prune Bokeh model definitions in doc['defs'] unreachable from doc['roots']."""
    defs = doc.get("defs")
    roots = doc.get("roots")
    if not isinstance(defs, list) or roots is None:
        return

    def _collect_strings(obj, out: set[str]) -> None:
        if isinstance(obj, str):
            out.add(obj)
        elif isinstance(obj, dict):
            for v in obj.values():
                _collect_strings(v, out)
        elif isinstance(obj, list):
            for item in obj:
                _collect_strings(item, out)

    reachable: set[str] = set()
    _collect_strings(roots, reachable)

    changed = True
    while changed:
        changed = False
        for d in defs:
            if not isinstance(d, dict):
                continue
            name = d.get("name")
            if isinstance(name, str) and name in reachable:
                before = len(reachable)
                _collect_strings(d, reachable)
                if len(reachable) > before:
                    changed = True

    doc["defs"] = [d for d in defs if isinstance(d, dict) and d.get("name") in reachable]


def _get_data_stamp() -> str:
    try:
        from bubble_detector.data.date_horizons import _STAGED_TERMINAL_TRADING_DATE
        return _STAGED_TERMINAL_TRADING_DATE.isoformat()
    except ImportError:
        return "2026-12-21"


def postprocess_wasm_content(content: str) -> str:
    """
    Apply post-processing transformations to the HTML content string.
    Pure transformation with zero disk I/O, completely idempotent.
    """
    already_processed = "Pre-loaded MEMFS dataset:" in content

    # 0. Detect embedded Panel and Bokeh JavaScript bundle versions from <head>
    m_panel = re.search(r"https://cdn\.holoviz\.org/panel/([0-9.]+)/dist/panel(?:\.min)?\.js", content)
    panel_ver = m_panel.group(1) if m_panel else PANEL_VERSION

    m_bokeh = re.search(r"https://cdn\.bokeh\.org/bokeh/release/bokeh-([0-9.]+)(?:\.min)?\.js", content)
    bokeh_ver = m_bokeh.group(1) if m_bokeh else BOKEH_VERSION

    # 1. Normalize raw panel convert wheel URLs ONLY on first pass (never mutate injected locked wheels)
    if not already_processed:
        content = re.sub(r"'https://cdn\.holoviz\.org/panel/wheels/bokeh-[^']+\.whl'", f"'bokeh=={bokeh_ver}'", content)
        content = re.sub(r"'https://cdn\.holoviz\.org/panel/[^']+/panel-[^']+\.whl'", f"'panel=={panel_ver}'", content)
        content = re.sub(
            r"micropip\.install\(\[\s*['\"]bokeh(?:==[^'\"]+)?['\"]\s*,\s*['\"]panel(?:==[^'\"]+)?['\"]",
            f"micropip.install(['bokeh=={bokeh_ver}', 'panel=={panel_ver}'",
            content,
        )

    # 2. Generic regex decoding for unicode escape sequences
    content = re.sub(r"\\+U0001([0-9a-fA-F]{4})", lambda m: chr(int("0001" + m.group(1), 16)), content)
    content = re.sub(r"U0001([0-9a-fA-F]{4})", lambda m: chr(int("0001" + m.group(1), 16)), content)

    # 3. Explicit emoji replacements
    replacements = {
        "U0001f3db": "🏛️",
        "\\U0001f3db": "🏛️",
        "U0001f3af": "🎯",
        "\\U0001f3af": "🎯",
        "U0001f52c": "🔬",
        "\\U0001f52c": "🔬",
        "U0001f4c5": "📅",
        "\\U0001f4c5": "📅",
        "U0001f4c9": "📉",
        "\\U0001f4c9": "📉",
        "U0001f680": "🚀",
        "\\U0001f680": "🚀",
        "U0001f319": "🌙",
        "\\U0001f319": "🌙",
        "U0001f917": "🤗",
        "\\U0001f917": "🤗",
    }
    for k, v in replacements.items():
        content = content.replace(k, v)

    # 3b. De-duplicate redundant Plotly layout templates in embedded Bokeh JSON (<120KB ceiling)
    m_bokeh_json = re.search(r'(<script type="application/json" id="[^"]+">\s*)(.*?)(\s*</script>)', content, re.DOTALL)
    if m_bokeh_json:
        try:
            raw_json = m_bokeh_json.group(2)
            data = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Failed to parse embedded Bokeh JSON payload: {exc}") from exc

        def clean_bokeh_templates(obj):
            if isinstance(obj, dict):
                if "stylesheets" in obj and isinstance(obj["stylesheets"], list):
                    cleaned_ss = []
                    for s in obj["stylesheets"]:
                        if isinstance(s, str) and (":host(.pn-loading):before" in s or "--plotly-icon-color" in s):
                            continue
                        if isinstance(s, dict) and "maplibre-gl" in str(s.get("attributes", {}).get("url", "")):
                            continue
                        if isinstance(s, str):
                            s = re.sub(r"/\*.*?\*/", "", s, flags=re.DOTALL)
                            s = re.sub(r"\s+", " ", s).strip()
                        cleaned_ss.append(s)
                    obj["stylesheets"] = cleaned_ss
                if obj.get("type") == "map" and "entries" in obj:
                    new_entries = []
                    for entry in obj["entries"]:
                        if isinstance(entry, list) and len(entry) == 2 and entry[0] == "template":
                            new_entries.append(["template", {"type": "map", "entries": []}])
                        else:
                            clean_bokeh_templates(entry)
                            new_entries.append(entry)
                    obj["entries"] = new_entries
                else:
                    for v in obj.values():
                        clean_bokeh_templates(v)
            elif isinstance(obj, list):
                for item in obj:
                    clean_bokeh_templates(item)

        clean_bokeh_templates(data)
        if isinstance(data, dict):
            for doc in data.values():
                if isinstance(doc, dict):
                    _prune_unused_bokeh_defs(doc)
        compact = json.dumps(data, separators=(",", ":"))
        content = content[: m_bokeh_json.start()] + m_bokeh_json.group(1) + compact + m_bokeh_json.group(3) + content[m_bokeh_json.end() :]

    # 3c. Deduplicate <head> external scripts/stylesheets, drop unused maplibre-gl CSS, inline SVG favicon
    if "<html" in content or "</head>" in content:
        content = _dedupe_head_assets(content)

    # 4. Inject Progressive Checklist Styles & DOM Overlay for HTML documents
    if "<html" in content or "<body" in content or "</head>" in content:
        if "bokeh-panel-resilience-bridge" not in content:
            bridge_script = (
                '<script id="bokeh-panel-resilience-bridge" type="text/javascript">'
                "(function(){function r(){if(window.Bokeh&&window.Bokeh.embed&&!window.Bokeh.embed._resilience_installed){"
                "const e=window.Bokeh.embed.embed_items;window.Bokeh.embed.embed_items=async function(d,i){"
                "function s(o){if(!o||typeof o!=='object')return;"
                "if(o.name==='panel.models.reactive_html.ReactiveHTML'&&o.attributes)delete o.attributes.external_resources;"
                "for(const k of Object.keys(o)){if(typeof o[k]==='object')s(o[k]);}}"
                "try{s(d);}catch(x){}return await e.apply(this,arguments);};"
                "window.Bokeh.embed._resilience_installed=true;}"
                "if(window.Bokeh&&window.Bokeh.Models){try{"
                "const m=window.Bokeh.Models.get('panel.models.reactive_html.ReactiveHTML');"
                "if(m&&typeof m.define==='function')m.define(({Any})=>({external_resources:[Any,[]]}));"
                "}catch(y){}}}if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',r);else r();r();})();"
                "</script>"
            )
            if "</head>" in content:
                content = content.replace("</head>", bridge_script + "\n</head>")
            else:
                content = bridge_script + "\n" + content

        if "wasm-progressive-boot-style" not in content:
            styles = (
                '<style id="wasm-progressive-boot-style">'
                "#wasm-splash-overlay{position:fixed;top:0;left:0;width:100vw;height:100vh;background:#0F172A;color:#F8FAFC;z-index:999999;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text',Inter,sans-serif;transition:opacity .4s ease}"
                ".splash-box{background:#1E293B;border:1px solid #334155;border-radius:16px;padding:2.2rem 2.6rem;max-width:520px;width:90%;box-shadow:0 20px 40px rgba(0,0,0,.5);text-align:center}"
                ".splash-title{font-size:1.35rem;font-weight:700;margin-bottom:.4rem;color:#FFF;display:flex;align-items:center;justify-content:center;gap:.5rem}"
                ".splash-subtitle{font-size:.85rem;color:#94A3B8;margin-bottom:1.6rem}"
                ".checklist{list-style:none;padding:0;margin:0 0 1.2rem 0;text-align:left;font-size:.92rem}"
                ".checklist-item{display:flex;align-items:center;gap:.75rem;padding:.5rem 0;border-bottom:1px solid #334155;color:#64748B;transition:color .3s ease}"
                ".checklist-item:last-child{border-bottom:none}"
                ".checklist-item.active{color:#38BDF8;font-weight:600}"
                ".checklist-item.done{color:#34D399}"
                ".checklist-icon{font-size:1.05rem;width:1.4rem;text-align:center}"
                ".sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}"
                "</style>"
            )
            if "</head>" in content:
                content = content.replace("</head>", styles + "\n</head>")
            else:
                content = styles + "\n" + content

        if '<div id="wasm-splash-overlay"' not in content:
            overlay_and_scripts = (
                '<div id="wasm-splash-overlay" role="dialog" aria-modal="true" aria-label="Application Loading">'
                '<div class="splash-box">'
                '<div class="splash-title">🏛️ Market Bubble Detector (WebAssembly Edition)</div>'
                '<div class="splash-subtitle">Institutional Risk Analytics • Pyodide Engine</div>'
                '<ul class="checklist" id="boot-checklist">'
                '<li id="step-core" class="checklist-item active"><span class="checklist-icon">⏳</span><span>1. WebAssembly Core: Initializing Pyodide</span></li>'
                '<li id="step-packages" class="checklist-item"><span class="checklist-icon">⬜</span><span>2. Mathematical Engines: NumPy, Bokeh, Panel &amp; Plotly</span></li>'
                '<li id="step-data" class="checklist-item"><span class="checklist-icon">⬜</span><span>3. Financial Datasets: Mounting Provenance Panel (MEMFS)</span></li>'
                '<li id="step-render" class="checklist-item"><span class="checklist-icon">⬜</span><span>4. Interactive Dashboard: Rendering Analytical Suite</span></li>'
                '</ul>'
                '<div id="boot-status" style="font-size:0.8rem;color:#94A3B8;font-family:monospace;">Starting WebAssembly runtime...</div>'
                '</div></div>'
                '<div id="a11y-status-announcer" aria-live="polite" aria-atomic="true" class="sr-only"></div>'
                + _build_runtime_enhancements_js()
                + "<script type=\"module\">if(!('commandForElement' in HTMLButtonElement.prototype))import('https://esm.run/invokers-polyfill');if(!Object.hasOwn(HTMLElement.prototype,'popover'))import('https://unpkg.com/@oddbird/popover-polyfill@latest/dist/popover.min.js');</script>"
            )
            if "<body" in content:
                content = re.sub(r"(<body[^>]*>)", r"\1\n" + overlay_and_scripts, content, count=1)
            else:
                content = overlay_and_scripts + "\n" + content

    # 5. Inject Two-Phase Closed-Manifest Loader, Overlapped MEMFS Prefetch & XSS-Safe Error Boundary
    if not already_processed:
        data_stamp = _get_data_stamp()
        native_json = json.dumps(list(PYODIDE_NATIVE_PACKAGES), separators=(",", ":"))
        wheel_files_json = json.dumps([w.filename for w in PURE_PYTHON_WHEELS], separators=(",", ":"))
        cdn_urls_json = json.dumps(cdn_wheel_urls(), separators=(",", ":"))
        imports_csv = ",".join(REQUIRED_RUNTIME_IMPORTS)

        # Full `panel convert` main() signature
        if re.search(r"async function main\(\)\s*\{.*?await pyodide\.loadPackage\(", content, flags=re.DOTALL):
            main_header = (
                "async function main() {\n"
                "try {\n"
                "const _u=(s,t,l)=>{if(typeof updateProgressChecklist==='function')updateProgressChecklist(s,t,l);};\n"
                "_u('core','active','Initializing Pyodide WebAssembly runtime...');\n"
                f"const dataPrefetch=Promise.all(['market_data_50yr.json','market_data_modern.json','market_data_20yr.json'].map(async(ds)=>{{"
                f"try{{const r=await fetch(ds+'?d={data_stamp}');return r.ok?[ds,await r.text()]:[ds,null];}}"
                "catch(e){console.warn('Prefetch warning '+ds,e);return [ds,null];}}));\n"
                "let pyodide=await loadPyodide();\n"
                "_u('core','done','1. WebAssembly Core: Initialized');_u('packages','active','Loading locked NumPy, Bokeh, Panel & Plotly wheels...');\n"
                f"await pyodide.loadPackage({native_json});\n"
                f"const _wf={wheel_files_json};\n"
                f"const _localWheels=_wf.map(f=>new URL('./wheels/'+f,window.location.href).href);\n"
                f"const _cdnWheels={cdn_urls_json};\n"
                "pyodide.globals.set('_mbd_local_wheels',_localWheels);\n"
                "pyodide.globals.set('_mbd_cdn_wheels',_cdnWheels);\n"
                "await pyodide.runPythonAsync(`\n"
                "import micropip\n"
                "try:\n"
                "    await micropip.install(list(_mbd_local_wheels), deps=False)\n"
                "except Exception as _lw_err:\n"
                "    print('Local wheel staging unavailable, falling back to pinned CDN wheels:', _lw_err)\n"
                "    await micropip.install(list(_mbd_cdn_wheels), deps=False)\n"
                f"import {imports_csv}\n"
                "`);\n"
                "_u('packages','done','2. Mathematical Engines: Loaded (Zero-PyPI Lock)');_u('data','active','Pre-loading MEMFS datasets...');\n"
                "for(const [ds,t] of await dataPrefetch){if(t!==null){pyodide.FS.writeFile(ds, t);console.log('Pre-loaded MEMFS dataset: '+ds);}}\n"
                "_u('data','done','3. Financial Datasets: Mounted (MEMFS)');_u('render','active','Mounting interactive analytical suite...');"
            )

            content, n1 = re.subn(
                r'async function main\(\)\s*\{.*?await pyodide\.loadPackage\(["\']micropip["\']\);\s*await pyodide\.runPythonAsync\(`.*?`\);',
                main_header,
                content,
                count=1,
                flags=re.DOTALL,
            )
            if n1 != 1:
                raise RuntimeError(
                    f"Expected exactly 1 Panel main() loader header replacement, got {n1}. "
                    f"Upstream panel convert template may have changed."
                )

            code_exec_replacement = (
                "await pyodide.runPythonAsync(code);\n"
                "_u('render','done','4. Interactive Dashboard: Ready');\n"
                "if(typeof dismissSplashScreen==='function')dismissSplashScreen();\n"
                "if(typeof handleResponsiveLegends==='function'){handleResponsiveLegends();setTimeout(handleResponsiveLegends,500);setTimeout(handleResponsiveLegends,1500);}\n"
                "if(typeof initKeyboardAccessibility==='function')initKeyboardAccessibility();\n"
                "const initAnnouncer=document.getElementById('a11y-status-announcer');\n"
                "if(initAnnouncer&&!initAnnouncer.textContent)initAnnouncer.textContent='Market Bubble Detector WebAssembly application loaded and interactive.';\n"
                "}catch(err){showFatalErrorUI(err);}\n"
                "}"
            )

            content, n2 = re.subn(
                r"await\s+pyodide\.runPythonAsync\(code\);?\s*\}",
                code_exec_replacement,
                content,
                count=1,
            )
            if n2 != 1:
                raise RuntimeError(
                    f"Expected exactly 1 runPythonAsync(code) closing replacement, got {n2}. "
                    f"Upstream panel convert template may have changed."
                )
        else:
            # Minimal harness fallback (XSS-safe textContent error boundary, exact MEMFS signature)
            minimal_block = (
                f"\nfor (const ds of ['market_data_50yr.json', 'market_data_modern.json', 'market_data_20yr.json']) {{"
                f"\n  try {{ let r = await fetch(ds + '?d={data_stamp}');"
                "\n    if (r.ok) { let t = await r.text(); pyodide.FS.writeFile(ds, t); console.log('Pre-loaded MEMFS dataset: ' + ds); }"
                "\n  } catch(e) { console.warn('Could not pre-load ' + ds, e); }"
                "\n}"
                "\ntry { await pyodide.runPythonAsync(code); }"
                "\ncatch (err) {"
                "\n  console.error('[WASM Fatal]', err);"
                "\n  document.body.classList.remove('pn-loading');"
                "\n  const el = document.createElement('div');"
                "\n  el.style.cssText = 'margin:2rem;padding:1.5rem;background:#2A1515;border:1px solid #FF5252;color:#FFF;border-radius:8px;font-family:monospace;white-space:pre-wrap;';"
                "\n  const h = document.createElement('h3'); h.textContent = '⚠️ WebAssembly Initialization Error';"
                "\n  const p = document.createElement('p'); p.textContent = String(err);"
                "\n  el.append(h, p); document.body.prepend(el);"
                "\n}"
            )
            content = re.sub(r"await\s+pyodide\.runPythonAsync\(code\);?", minimal_block, content)

    # 6. Idempotent F-string-safe AST docstring/dead-code/operator minification (<120KB ceiling)
    m_code = re.search(r"(code = `)(.*?)(`\s*;?\s*await pyodide\.runPythonAsync)", content, re.DOTALL)
    if m_code:
        try:
            raw_py = (
                m_code.group(2)
                .replace("\\`", "`")
                .replace("\\${", "${")
                .encode("ascii", "backslashreplace")
                .decode("unicode_escape")
            )
            min_py = _strip_wasm_python(raw_py)
        except Exception as exc:
            raise RuntimeError(f"AST minification failed for embedded WASM Python bundle: {exc}") from exc

        escaped_py = (
            min_py.replace("\\", "\\\\")
            .replace("`", "\\`")
            .replace("${", "\\${")
            .replace("\n", "\\n")
        )
        content = content[: m_code.start(2)] + escaped_py + content[m_code.end(2) :]
        # Strip redundant HTML/JS line-leading whitespace ONLY outside the Python loader template literal
        # so Python indentation inside `await pyodide.runPythonAsync(...)` is 100% preserved.
        m_loader = re.search(r"await pyodide\.runPythonAsync\(`.*?`\);", content, re.DOTALL)
        if m_loader:
            before = re.sub(r"\n[ \t]+", "\n", content[: m_loader.start()])
            after = re.sub(r"\n[ \t]+", "\n", content[m_loader.end() :])
            content = before + m_loader.group(0) + after
        else:
            content = re.sub(r"\n[ \t]+", "\n", content)

    return content


def _render_stamped_sw(template_text: str, version: str, data_stamp: str, html_hash: str) -> str:
    """Stamp distribution Service Worker without modifying the clean repo-root `sw.js` template."""
    sw_text = re.sub(
        r"const\s+CACHE_NAME\s*=\s*['\"]bubble-detector-wasm-v[^'\"]+['\"];",
        f"const CACHE_NAME = 'bubble-detector-wasm-v{version}-{data_stamp}-{html_hash}';",
        template_text,
    )
    sw_text = re.sub(
        r"const\s+CDN_CACHE_NAME\s*=\s*['\"]bubble-detector-cdn-v[^'\"]+['\"];",
        f"const CDN_CACHE_NAME = 'bubble-detector-cdn-v{version}-pyodide-{PYODIDE_VERSION.lstrip('v')}';",
        sw_text,
    )
    sw_text = re.sub(
        r"(['\"])(market_data_(?:50yr|modern|20yr)\.json)(?:\?d=[^'\"]*)?\1",
        rf"\1\2?d={data_stamp}\1",
        sw_text,
    )
    return sw_text


def postprocess_wasm_html(html_path: Path = Path("dist/index.html")):
    """
    Apply post-processing transformations to the compiled Panel WebAssembly HTML bundle.
    """
    if not html_path.exists():
        print(f"Warning: {html_path} does not exist.")
        return

    content = html_path.read_text(encoding="utf-8")
    content = postprocess_wasm_content(content)
    encoded_len = len(content.encode("utf-8"))
    if encoded_len >= _MAX_HTML_BYTES:
        raise RuntimeError(
            f"{html_path} size ({encoded_len / 1024:.2f} KB) meets or exceeds the 120.0 KB hard ceiling!"
        )

    html_path.write_text(content, encoding="utf-8")
    print(f"Successfully postprocessed {html_path} ({encoded_len / 1024:.2f} KB, lock={manifest_lock_hash()})")


def sync_wasm_build_directories():
    """
    Post-process `dist/index.html` FIRST, stage SHA-256-verified wheels into `dist/wheels/`,
    render stamped `dist/sw.js` (without dirtying root `sw.js`), and mirror everything to `build/`.
    """
    try:
        from bubble_detector import __version__
    except ImportError:
        __version__ = "3.9.3"

    dist_dir = Path("dist")
    build_dir = Path("build")
    root_sw = Path("sw.js")

    if not dist_dir.exists():
        return

    # 1. Post-process HTML FIRST so cache hash matches final emitted artifact
    dist_index = dist_dir / "index.html"
    postprocess_wasm_html(dist_index)

    # 2. Stage SHA-256-verified pure-Python wheels into dist/wheels/
    staged_wheels = stage_wasm_wheels(dist_dir / "wheels")
    print(f"Staged {len(staged_wheels)} verified wheels into {dist_dir / 'wheels'}")

    # 3. Render stamped Service Worker into dist/sw.js (keep repo-root sw.js clean)
    if root_sw.exists() and dist_index.exists():
        data_stamp = _get_data_stamp()
        html_hash = hashlib.sha256(dist_index.read_bytes()).hexdigest()[:8]
        sw_template = root_sw.read_text(encoding="utf-8")
        # Keep root sw.js strictly synced to clean SemVer (no ephemeral hashes)
        clean_root_sw = re.sub(
            r"const\s+CACHE_NAME\s*=\s*['\"]bubble-detector-wasm-v[^'\"]+['\"];",
            f"const CACHE_NAME = 'bubble-detector-wasm-v{__version__}';",
            sw_template,
        )
        clean_root_sw = re.sub(
            r"const\s+CDN_CACHE_NAME\s*=\s*['\"]bubble-detector-cdn-v[^'\"]+['\"];",
            f"const CDN_CACHE_NAME = 'bubble-detector-cdn-v{__version__}-pyodide-{PYODIDE_VERSION.lstrip('v')}';",
            clean_root_sw,
        )
        if clean_root_sw != sw_template:
            root_sw.write_text(clean_root_sw, encoding="utf-8")
        dist_sw_text = _render_stamped_sw(clean_root_sw, __version__, data_stamp, html_hash)
        (dist_dir / "sw.js").write_text(dist_sw_text, encoding="utf-8")

    # 4. Sync dist/ -> build/ (HTML, stamped sw.js, datasets, and wheels/)
    if build_dir.exists():
        if dist_index.exists():
            shutil.copy2(dist_index, build_dir / "index.html")
            shutil.copy2(dist_index, build_dir / "panel_dashboard.html")
        if (dist_dir / "sw.js").exists():
            shutil.copy2(dist_dir / "sw.js", build_dir / "sw.js")
        for f in dist_dir.glob("market_data_*.*"):
            shutil.copy2(f, build_dir / f.name)

        build_wheels = build_dir / "wheels"
        build_wheels.mkdir(parents=True, exist_ok=True)
        expected_whls = {p.name for p in staged_wheels}
        for old_whl in build_wheels.glob("*.whl"):
            if old_whl.name not in expected_whls:
                old_whl.unlink()
        for whl in staged_wheels:
            shutil.copy2(whl, build_wheels / whl.name)

        obsolete_worker = build_dir / "panel_dashboard.js"
        if obsolete_worker.exists():
            try:
                obsolete_worker.unlink()
            except OSError:
                pass

        print(f"Successfully synchronized distribution assets (incl. wheels/) from {dist_dir} to {build_dir}")


if __name__ == "__main__":
    sync_wasm_build_directories()
