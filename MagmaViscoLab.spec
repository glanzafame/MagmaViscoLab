# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
root = Path(SPEC).resolve().parent
src = root / "src"
# Models are discovered at runtime by directory listing, then imported dynamically.
# Retain the physical package tree AND include each module in PyInstaller analysis.
model_files = sorted((src / "models").rglob("*.py"))
hidden = []
datas = []
for path in model_files:
    rel = path.relative_to(src)
    parts = rel.with_suffix("").parts
    hidden.append(".".join(parts[:-1] if parts[-1] == "__init__" else parts))
    datas.append((str(path), rel.parent.as_posix()))
hidden += ["openpyxl", "matplotlib.backends.backend_qtagg", "PySide6.QtSvg"]
a = Analysis([str(src / "main.py")], pathex=[str(src)], binaries=[],
             datas=datas, hiddenimports=sorted(set(hidden)),
             excludes=["PyQt5", "PyQt6", "PySide2"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="MagmaViscoLab",
          debug=False, strip=False, upx=False, console=False,
          contents_directory="src", icon=str(root / "installer" / "MagmaViscoLab.ico"))
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="MagmaViscoLab")
