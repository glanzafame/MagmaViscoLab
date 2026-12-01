"""Build the unmodified MVL 1.1 Desktop sources on Windows x64."""
import argparse
import math
import os
import platform
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist" / "MagmaViscoLab"


def check_source():
    sys.path.insert(0, str(ROOT / "src"))
    from core.version import APP_VERSION
    from core.viscosity_engine import ViscosityEngine
    from core.sample import Sample
    from data_io.input_template import create_input_template
    import pandas as pd
    engine = ViscosityEngine()
    counts = {g: len(engine.get_model_names(g)) for g in ("melt", "crystal", "vesicle")}
    print("Version:", APP_VERSION, "| Model counts:", counts)
    if APP_VERSION != "1.1" or counts != {"melt": 10, "crystal": 8, "vesicle": 4} or engine.melt_manager.load_errors:
        raise RuntimeError(f"Model discovery failed: {engine.melt_manager.load_errors}")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "samples.xlsx"
        create_input_template(path)
        sample = Sample.from_dict(pd.read_excel(path).iloc[0].to_dict())
        results = engine.calculate(sample, "Giordano et al. (2008)", {},
            "Vona et al. (2011)", "Mader et al. (2013)",
            {"rp": 6.0, "alpha": 0.06, "gamma": 0.1},
            {"mode": "low Ca (spherical vesicles)"}, calibration_policy="strict")
        expected = {"log10_eta_m": 1.1386138236459376, "log10_eta_mc": 1.766907119968078,
                    "log10_eta_mb": 1.1843713142066128, "log10_eta_mcb": 1.8126646105287532,
                    "eta_r_c": 4.249064232647297, "eta_r_b": 1.1111111111111112}
        for key, value in expected.items():
            if not math.isclose(results[key], value, rel_tol=0, abs_tol=1e-8):
                raise RuntimeError(f"Reference check failed: {key}: {results[key]} != {value}")
            print(f"{key}: {results[key]:.9f}")
    print("Source checks passed.")


def check_dist():
    if not (DIST / "MagmaViscoLab.exe").is_file():
        raise RuntimeError("Build the executable first.")
    for path in (ROOT / "src/models").rglob("*.py"):
        if not (DIST / path.relative_to(ROOT)).is_file():
            raise RuntimeError(f"Missing model discovery file: {path.name}")
    for folder in ("resources", "templates"):
        for path in (ROOT / folder).rglob("*"):
            if path.is_file() and not (DIST / path.relative_to(ROOT)).is_file():
                raise RuntimeError(f"Missing resource: {path}")


def find_iscc(explicit):
    if explicit:
        path = Path(explicit).expanduser().resolve()
        if path.is_file(): return path
        raise FileNotFoundError(path)
    found = shutil.which("ISCC.exe")
    if found: return Path(found)
    for key in ("LOCALAPPDATA", "ProgramFiles(x86)", "ProgramFiles"):
        if not os.environ.get(key): continue
        base = Path(os.environ[key])
        if key == "LOCALAPPDATA": base /= "Programs"
        for version in ("7", "6"):
            path = base / f"Inno Setup {version}" / "ISCC.exe"
            if path.is_file(): return path
    raise FileNotFoundError("ISCC.exe not found. Use --iscc followed by the full path.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Test original source without building")
    mode.add_argument("--installer", action="store_true", help="Package an already tested executable")
    parser.add_argument("--iscc", help="Full path to Inno Setup ISCC.exe")
    args = parser.parse_args()
    if args.check:
        check_source(); return
    if sys.platform != "win32" or struct.calcsize("P") != 8 or platform.machine().lower() not in ("amd64", "x86_64"):
        raise RuntimeError("This build configuration targets Windows x64 with 64-bit Python.")
    if args.installer:
        check_dist()
        subprocess.run([str(find_iscc(args.iscc)), str(ROOT / "installer/MagmaViscoLab.iss")], cwd=ROOT, check=True)
        print("Installer:", ROOT / "installer/output/MagmaViscoLab_1.1_Setup.exe")
        return
    check_source()
    import PySide6, matplotlib, PyInstaller, openpyxl, numpy, pandas
    for module in (PySide6, matplotlib, PyInstaller, openpyxl, numpy, pandas):
        print(module.__name__, module.__version__)
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                    "--distpath", str(ROOT / "dist"), "--workpath", str(ROOT / "build"),
                    str(ROOT / "MagmaViscoLab.spec")], cwd=ROOT, check=True)
    # The existing GUI finds resources beside src/, not inside it.
    for folder in ("resources", "templates"):
        shutil.copytree(ROOT / folder, DIST / folder, dirs_exist_ok=True)
    if (ROOT / "LICENSE").is_file(): shutil.copy2(ROOT / "LICENSE", DIST / "LICENSE")
    check_dist()
    print("Executable:", DIST / "MagmaViscoLab.exe")
    print("Test the executable before running build_windows.py --installer.")

if __name__ == "__main__":
    main()
