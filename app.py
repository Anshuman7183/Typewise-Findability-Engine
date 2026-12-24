"""Launcher for the live dashboard. The study itself is in case-studies/typewise/."""

import runpy
from pathlib import Path

STUDY_APP = Path(__file__).resolve().parent / "case-studies" / "typewise" / "app.py"

runpy.run_path(str(STUDY_APP), run_name="__main__")
