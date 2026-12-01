"""Streamlit Community Cloud entry point; run from the repository root."""
from pathlib import Path
import runpy
import sys

WEB = Path(__file__).resolve().parent / "web"
if str(WEB) not in sys.path:
    sys.path.insert(0, str(WEB))
runpy.run_path(str(WEB / "app.py"), run_name="__main__")
