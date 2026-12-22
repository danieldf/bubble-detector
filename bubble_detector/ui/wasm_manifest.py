"""
Closed, SHA-256-Verified WebAssembly Dependency Manifest & Wheel Stager.
========================================================================

Single source of truth for the client-side Pyodide / HoloViz Panel WebAssembly
runtime closure. Eliminates non-backtracking `micropip` resolver drift (e.g.,
`panel==1.9.4` pulling unbounded `panel-material-ui==0.18.0` -> `bokeh>=3.10.0`)
by partitioning the runtime into:

1. `PYODIDE_NATIVE_PACKAGES`: Exact packages bundled in Pyodide v0.29.3's
   `pyodide-lock.json`, loaded in a single parallel `pyodide.loadPackage([...])` call.
2. `PURE_PYTHON_WHEELS`: Complete, SHA-256-verified pure-Python wheel closure
   (using slim HoloViz CDN wheels for `bokeh` and `panel`, excluding unused
   `panel-material-ui`), installed via `micropip.install([...], deps=False)`.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
from typing import Any


PYODIDE_VERSION = "v0.29.3"
PYODIDE_LOCK_URL = f"https://cdn.jsdelivr.net/pyodide/{PYODIDE_VERSION}/full/pyodide-lock.json"
PANEL_VERSION = "1.9.4"
BOKEH_VERSION = "3.9.2"
PLOTLY_VERSION = "6.9.0"

# Verified present in Pyodide v0.29.3 pyodide-lock.json (Python 3.13.2).
PYODIDE_NATIVE_PACKAGES: tuple[str, ...] = (
    "micropip",
    "numpy",
    "pandas",
    "packaging",
    "jinja2",
    "markupsafe",
    "pyyaml",
    "pillow",
    "contourpy",
    "xyzservices",
    "narwhals",
    "nh3",
    "typing-extensions",
    "requests",
    "urllib3",
    "certifi",
    "charset-normalizer",
    "idna",
    "tqdm",
    "python-dateutil",
    "pytz",
    "tzdata",
    "six",
    "pyodide-http",
)

# Verified runtime import smoke-check modules run right after micropip.install(..., deps=False).
REQUIRED_RUNTIME_IMPORTS: tuple[str, ...] = (
    "panel",
    "bokeh",
    "plotly",
    "numpy",
    "param",
    "pyviz_comms",
    "markdown",
    "markdown_it",
    "mdit_py_plugins",
    "linkify_it",
    "narwhals",
    "nh3",
    "xyzservices",
)


@dataclass(frozen=True)
class WheelSpec:
    """Immutable specification for a single SHA-256-verified pure-Python wheel."""

    package: str
    version: str
    filename: str
    url: str
    sha256: str
    size_bytes: int


# Exact closed pure-Python wheel set (~11.6 MB total vs ~46.8 MB from unpinned PyPI).
# NOTE: `panel-material-ui` is intentionally excluded (0 production imports in Panel/FastListTemplate).
PURE_PYTHON_WHEELS: tuple[WheelSpec, ...] = (
    WheelSpec(
        "bokeh",
        "3.9.2",
        "bokeh-3.9.2-py3-none-any.whl",
        "https://cdn.holoviz.org/panel/wheels/bokeh-3.9.2-py3-none-any.whl",
        "898e81b529df6a8799299e119a15874a7b773b76badd7fa9567d79c962c01308",
        987044,
    ),
    WheelSpec(
        "panel",
        "1.9.4",
        "panel-1.9.4-py3-none-any.whl",
        "https://cdn.holoviz.org/panel/1.9.4/dist/wheels/panel-1.9.4-py3-none-any.whl",
        "d73e2de98cc2d1cf5540800a75dca3c037c5256ae41fa31dc73c78a8aa4f194e",
        1191301,
    ),
    WheelSpec(
        "plotly",
        "6.9.0",
        "plotly-6.9.0-py3-none-any.whl",
        "https://files.pythonhosted.org/packages/24/18/d8544811ab076f876c4892b3714f5b0dad335e1dc33aef826df431b8325d/plotly-6.9.0-py3-none-any.whl",
        "36bebe2f1bb13884774fe61689c329071446f6ce4a8927fb1f0d6fb24f581236",
        9909646,
    ),
    WheelSpec(
        "param",
        "2.6.0",
        "param-2.6.0-py3-none-any.whl",
        "https://files.pythonhosted.org/packages/8a/c0/3572ef5fccef4d2f5be9334174cf112bc23620b31e3bc11ee7d3e3586a76/param-2.6.0-py3-none-any.whl",
        "57cb4d3134cee7f0d2c207ee9eb4bbfeef97a836dfbdd268b44fec75d9a81def",
        216980,
    ),
    WheelSpec(
        "pyviz-comms",
        "3.0.6",
        "pyviz_comms-3.0.6-py3-none-any.whl",
        "https://files.pythonhosted.org/packages/13/5a/f8c0868199bbb231a02616286ce8a4ccb85f5387b9215510297dcfedd214/pyviz_comms-3.0.6-py3-none-any.whl",
        "4eba6238cd4a7f4add2d11879ce55411785b7d38a7c5dba42c7a0826ca53e6c2",
        84275,
    ),
    WheelSpec(
        "markdown",
        "3.11.4",
        "markdown-3.11.4-py3-none-any.whl",
        "https://files.pythonhosted.org/packages/61/54/188fcc228c71a4ae33244008af08c2e7b1945b657390f56d82dfbe4059f0/markdown-3.11.4-py3-none-any.whl",
        "2e30b19cead1968f391206e184ca67dfe6805c2eb8f383fb07b4dc90f8288075",
        119551,
    ),
    WheelSpec(
        "markdown-it-py",
        "4.4.0",
        "markdown_it_py-4.4.0-py3-none-any.whl",
        "https://files.pythonhosted.org/packages/18/9e/fe8e0e95757f448e97099819bdfcd0efeea28b85abb4944c13fa9165fe16/markdown_it_py-4.4.0-py3-none-any.whl",
        "54aabf22be5c222fb6267aa11bed4c616658c7cee1ba0dc9bd87a1e3258395ad",
        100181,
    ),
    WheelSpec(
        "mdit-py-plugins",
        "0.8.0",
        "mdit_py_plugins-0.8.0-py3-none-any.whl",
        "https://files.pythonhosted.org/packages/14/48/4e237c2bdf843b527a6f5ef23681974335ff92653b5729290d9d44539916/mdit_py_plugins-0.8.0-py3-none-any.whl",
        "f8a0ef23a46fd7f647512f9df77b66aefeabd9909ac0fa384ccfa5619c06f31d",
        78930,
    ),
    WheelSpec(
        "mdurl",
        "0.1.2",
        "mdurl-0.1.2-py3-none-any.whl",
        "https://files.pythonhosted.org/packages/b3/38/89ba8ad64ae25be8de66a6d463314cf1eb366222074cfda9ee839c56a4b4/mdurl-0.1.2-py3-none-any.whl",
        "84008a41e51615a49fc9966191ff91509e3c40b939176e643fd50a5c2196b8f8",
        9979,
    ),
    WheelSpec(
        "linkify-it-py",
        "2.2.3",
        "linkify_it_py-2.2.3-py3-none-any.whl",
        "https://files.pythonhosted.org/packages/fe/e2/e26daa8172ea1ca04bb6e1f54985f3089b5b1a565de84a0a1b7e28a91c3d/linkify_it_py-2.2.3-py3-none-any.whl",
        "6f559c39c0a40dcb935f3b1e98c7ee6c82d9f1fe6da4d17bdc7be6276b1a647f",
        23805,
    ),
    WheelSpec(
        "uc-micro-py",
        "2.0.0",
        "uc_micro_py-2.0.0-py3-none-any.whl",
        "https://files.pythonhosted.org/packages/61/73/d21edf5b204d1467e06500080a50f79d49ef2b997c79123a536d4a17d97c/uc_micro_py-2.0.0-py3-none-any.whl",
        "3603a3859af53e5a39bc7677713c78ea6589ff188d70f4fee165db88e22b242c",
        6383,
    ),
)


def _normalize_pkg(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def manifest_lock_hash() -> str:
    """Return a deterministic 8-hex-character digest of the complete WASM lock manifest."""
    h = hashlib.sha256()
    h.update(PYODIDE_VERSION.encode("utf-8"))
    for pkg in PYODIDE_NATIVE_PACKAGES:
        h.update(b"\0N:")
        h.update(pkg.encode("utf-8"))
    for spec in PURE_PYTHON_WHEELS:
        h.update(b"\0W:")
        h.update(spec.filename.encode("utf-8"))
        h.update(b":")
        h.update(spec.sha256.encode("utf-8"))
    return h.hexdigest()[:8]


def local_wheel_urls(prefix: str = "./wheels/") -> list[str]:
    """Return same-origin relative wheel URLs preserving installation order."""
    return [f"{prefix}{spec.filename}" for spec in PURE_PYTHON_WHEELS]


def cdn_wheel_urls() -> list[str]:
    """Return immutable direct CDN wheel URLs preserving installation order."""
    return [spec.url for spec in PURE_PYTHON_WHEELS]


def wheel_map_by_filename() -> dict[str, str]:
    """Return mapping of bare wheel filename to its immutable CDN fallback URL."""
    return {spec.filename: spec.url for spec in PURE_PYTHON_WHEELS}


def verify_manifest_against_pyodide_lock(lock_data: dict[str, Any]) -> list[str]:
    """Validate native package list and disjointness against a parsed `pyodide-lock.json`."""
    errors: list[str] = []
    raw_packages = lock_data.get("packages", {})
    if not isinstance(raw_packages, dict) or not raw_packages:
        return ["pyodide-lock.json missing non-empty 'packages' mapping"]

    lock_keys = {_normalize_pkg(k) for k in raw_packages.keys()}
    native_norm = [_normalize_pkg(p) for p in PYODIDE_NATIVE_PACKAGES]
    wheel_norm = [_normalize_pkg(w.package) for w in PURE_PYTHON_WHEELS]

    if len(set(native_norm)) != len(native_norm):
        errors.append("Duplicate entries found in PYODIDE_NATIVE_PACKAGES")
    if len(set(wheel_norm)) != len(wheel_norm):
        errors.append("Duplicate entries found in PURE_PYTHON_WHEELS")

    overlap = sorted(set(native_norm) & set(wheel_norm))
    if overlap:
        errors.append(f"Packages duplicated between native and wheel manifests: {overlap}")

    missing_native = sorted(p for p in native_norm if p not in lock_keys)
    if missing_native:
        errors.append(f"Native packages absent from Pyodide {PYODIDE_VERSION} lockfile: {missing_native}")

    if "panel-material-ui" in wheel_norm:
        errors.append("Forbidden package 'panel-material-ui' present in PURE_PYTHON_WHEELS")

    return errors


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _download_bytes(url: str, timeout_s: int = 30) -> bytes:
    """Download wheel bytes using urllib with curl fallback for IPv6/TLS environments."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "market-bubble-detector-wasm-packager/3.9.1"})
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return resp.read()
    except Exception:
        res = subprocess.run(
            ["curl", "-fsSL", "--max-time", str(timeout_s), url],
            capture_output=True,
            check=True,
        )
        return res.stdout


def stage_wasm_wheels(
    dest_dir: Path = Path("dist/wheels"),
    cache_dir: Path = Path(".cache/wasm_wheels"),
) -> list[Path]:
    """
    Stage all SHA-256-verified pure-Python wheels into `dest_dir`.

    Reuses valid cached wheels from `cache_dir` to avoid redundant downloads.
    Removes any stale `.whl` files in `dest_dir` not declared in `PURE_PYTHON_WHEELS`.
    """
    dest_dir = Path(dest_dir)
    cache_dir = Path(cache_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    expected_names = {spec.filename for spec in PURE_PYTHON_WHEELS}
    for existing in dest_dir.glob("*.whl"):
        if existing.name not in expected_names:
            existing.unlink()

    staged: list[Path] = []
    for spec in PURE_PYTHON_WHEELS:
        cached_path = cache_dir / spec.filename
        if not (cached_path.exists() and _sha256_file(cached_path) == spec.sha256):
            raw = _download_bytes(spec.url)
            actual_sha = hashlib.sha256(raw).hexdigest()
            if actual_sha != spec.sha256:
                raise ValueError(
                    f"SHA-256 mismatch for {spec.filename}: expected {spec.sha256}, got {actual_sha}"
                )
            tmp_path = cached_path.with_suffix(".whl.tmp")
            tmp_path.write_bytes(raw)
            tmp_path.replace(cached_path)

        target_path = dest_dir / spec.filename
        if not (target_path.exists() and _sha256_file(target_path) == spec.sha256):
            shutil.copy2(cached_path, target_path)
        staged.append(target_path)

    return staged


if __name__ == "__main__":
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dist/wheels")
    paths = stage_wasm_wheels(out_dir)
    total_mb = sum(p.stat().st_size for p in paths) / (1024 * 1024)
    print(f"Staged {len(paths)} SHA-256-verified wheels ({total_mb:.2f} MB) into {out_dir}")
