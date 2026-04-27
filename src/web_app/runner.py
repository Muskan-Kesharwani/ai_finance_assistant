from __future__ import annotations

import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_PATH = PROJECT_ROOT / "src" / "web_app" / "app.py"


def run() -> None:
    """Launch the Streamlit app through the current Python environment."""
    raise SystemExit(
        subprocess.call(
            [sys.executable, "-m", "streamlit", "run", str(APP_PATH)],
            cwd=str(PROJECT_ROOT),
        )
    )


def run_tests() -> None:
    """Run the unit test suite."""
    raise SystemExit(
        subprocess.call(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
            cwd=str(PROJECT_ROOT),
        )
    )
