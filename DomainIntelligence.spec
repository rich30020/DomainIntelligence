# PyInstaller spec: Windows x64 build in "onedir" mode.
#
# Build with:  build_exe.ps1   (or: python -m PyInstaller --clean --noconfirm DomainIntelligence.spec)
#
# "onedir" keeps the Qt libraries as separate files next to the executable, so
# users can replace them as required by the LGPL licence of Qt/PySide6.
import importlib.util
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement
from PyInstaller.utils.hooks import collect_all, copy_metadata

ROOT = Path(SPECPATH)
datas = []
binaries = []
hiddenimports = [
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtSvg",
    "PySide6.QtWidgets",
    "sqlalchemy.dialects.sqlite",
    "PIL.Image",
    "imagehash",
    "dns.resolver",
    "dns.rdtypes",
    "httpx",
    "bs4",
    "reportlab.platypus",
    "reportlab.pdfbase",
]

for package in ["PySide6", "shiboken6", "sqlalchemy", "PIL", "imagehash", "dns", "httpx", "bs4", "reportlab"]:
    if importlib.util.find_spec(package) is not None:
        package_datas, package_binaries, package_hidden = collect_all(package)
        datas += package_datas
        binaries += package_binaries
        hiddenimports += package_hidden

# Sample IOC feed (optional: the application also starts without it).
feed = ROOT / "data" / "threat_intel" / "sample_iocs.csv"
if feed.is_file():
    datas.append((str(feed), "data/threat_intel"))

# Licence texts shipped with the executable (MIT licence and third-party notices).
for notice in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
    if (ROOT / notice).is_file():
        datas.append((str(ROOT / notice), "."))


def runtime_distributions(root="domain-intelligence", extra="screenshots"):
    """Names of the installed distributions the application depends on (recursively)."""
    seen, stack = set(), [root]
    while stack:
        name = stack.pop()
        key = name.lower().replace("_", "-")
        if key in seen:
            continue
        try:
            requirements = metadata.distribution(name).requires or []
        except metadata.PackageNotFoundError:
            continue
        seen.add(key)
        for line in requirements:
            requirement = Requirement(line)
            if requirement.marker is None or requirement.marker.evaluate({"extra": extra}):
                stack.append(requirement.name)
    seen.discard(root)
    return sorted(seen)


# Third-party licence files travel inside each package's *.dist-info folder.
for distribution in runtime_distributions():
    datas += copy_metadata(distribution)

# Playwright is optional. If installed in the build environment its Python
# package is collected; Chromium is installed separately (playwright install chromium).
if importlib.util.find_spec("playwright") is not None:
    p_data, p_bin, p_hidden = collect_all("playwright")
    datas += p_data
    binaries += p_bin
    hiddenimports += p_hidden

hiddenimports = list(dict.fromkeys(hiddenimports))

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "tkinter", "mypy", "ruff"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DomainIntelligence",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="DomainIntelligence",
)
