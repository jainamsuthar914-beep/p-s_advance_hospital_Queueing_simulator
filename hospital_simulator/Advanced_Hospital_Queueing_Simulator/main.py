"""Entry point for the Advanced Hospital Queueing Simulator desktop application."""

from __future__ import annotations

import ctypes
from pathlib import Path
import sys

# Ensure project root is on sys.path when invoked from any working directory
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _enable_windows_dpi_awareness() -> None:
    """Improve text and Matplotlib rendering sharpness on Windows HiDPI screens."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main() -> None:
    """Launch the Advanced Hospital Queueing Simulator desktop GUI."""
    _enable_windows_dpi_awareness()
    from gui.app import HospitalSimulatorApp

    app = HospitalSimulatorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
