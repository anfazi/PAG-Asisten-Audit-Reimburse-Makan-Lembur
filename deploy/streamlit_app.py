"""Pintu masuk Streamlit Community Cloud: mode demo, tanpa model.
Cloud memasang requirements.txt di folder ini (ringan), bukan yang di akar repo (torch dan lain-lain)."""
import os
import runpy
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
os.environ["MODE_DEMO"] = "1"
sys.path.insert(0, str(AKAR))
runpy.run_path(str(AKAR / "app.py"), run_name="__main__")
