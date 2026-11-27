"""Automated GUI integration tests verifying launch, pages, controls, charts, and edge cases."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import tkinter as tk
from unittest.mock import patch
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from gui.app import HospitalSimulatorApp
from simulation.engine import SimulationConfig, SimulationState


class TestHospitalSimulatorGUI(unittest.TestCase):
    """Test full Tkinter GUI lifecycle, navigation, simulation controls, and edge cases."""

    def setUp(self) -> None:
        self._tk_errors: list[str] = []
        self.app = HospitalSimulatorApp()
        self.app.report_callback_exception = lambda exc, val, tb: self._tk_errors.append(
            f"{exc.__name__}: {val}"
        )
        self.app.withdraw()  # keep hidden during automated test runs
        self.app.update_idletasks()

    def tearDown(self) -> None:
        try:
            self.app._cancel_tick()
            self.app.update_idletasks()
            self.app.destroy()
        except tk.TclError:
            pass
        self.assertEqual(self._tk_errors, [], f"Tkinter callback errors occurred: {self._tk_errors}")

    def test_all_pages_render_and_simulation_lifecycle(self) -> None:
        # 1. Initial idle state on dashboard
        self.assertEqual(self.app.engine.state, SimulationState.IDLE)

        # 2. Switch across every page in idle state
        for page_key in ("queue", "departments", "settings", "analytics", "records", "about", "dashboard"):
            self.app._show_page(page_key)
            self.app.update_idletasks()

        # 3. Start -> live after() tick progression -> Pause -> Resume -> Complete -> Reset
        self.app._start_or_resume()
        self.assertEqual(self.app.engine.state, SimulationState.RUNNING)
        for _ in range(3):
            self.app.update()
            self.app._on_tick()
        self.assertGreater(self.app.engine.current_time, 0.0)

        self.app._pause_sim()
        self.assertEqual(self.app.engine.state, SimulationState.PAUSED)

        self.app._start_or_resume()
        self.assertEqual(self.app.engine.state, SimulationState.RUNNING)

        self.app._run_instant()
        self.assertEqual(self.app.engine.state, SimulationState.COMPLETED)

        # 4. Refresh every page with completed simulation data & 6 analytics charts
        for page_key in ("dashboard", "queue", "departments", "analytics", "records", "settings", "about"):
            self.app._show_page(page_key)
            self.app.update_idletasks()

        # Verify queue filter controls work without error
        qpage = self.app.pages["queue"]
        qpage.dept_var.set("Emergency")
        qpage.status_var.set("Completed")
        qpage._on_filter_change()

        # Verify records filter controls work without error
        rpage = self.app.pages["records"]
        rpage.dept_var.set("OPD")
        rpage.triage_var.set("High")
        rpage._apply_filters()

        # 5. Reset returns cleanly to zeroed state
        self.app._reset_sim()
        self.assertEqual(self.app.engine.state, SimulationState.IDLE)
        self.assertEqual(len(self.app.engine.patients), 0)

    def test_gui_settings_save_load_and_csv_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = Path(tmpdir) / "profile.json"
            csv_path = Path(tmpdir) / "patients.csv"

            spage = self.app.pages["settings"]
            spage._vars["arrival_rate"].set("20")
            spage._vars["random_seed"].set("42")
            with patch("gui.settings_page.filedialog.asksaveasfilename", return_value=str(json_path)), \
                 patch("gui.settings_page.messagebox.showinfo"):
                spage._save_json()
            self.assertTrue(json_path.exists())

            with patch("gui.settings_page.filedialog.askopenfilename", return_value=str(json_path)), \
                 patch("gui.settings_page.messagebox.showinfo"):
                spage._load_json()
            self.assertEqual(self.app.engine.config.arrival_rate, 20.0)

            self.app._run_instant()
            self.app._show_page("records")
            rpage = self.app.pages["records"]
            with patch("gui.records_page.filedialog.asksaveasfilename", return_value=str(csv_path)), \
                 patch("gui.records_page.messagebox.showinfo"):
                rpage._export_csv(filtered_only=False)
            self.assertTrue(csv_path.exists())
            self.assertGreater(len(csv_path.read_text(encoding="utf-8-sig").splitlines()), 1)

    def test_zero_patients_and_high_arrival_in_gui(self) -> None:
        # Zero-patient configuration
        zero_cfg = SimulationConfig(simulation_duration=120.0, arrival_rate=0.0, random_seed=1)
        self.app._apply_new_config(zero_cfg)
        self.app._run_instant()
        for page_key in ("dashboard", "queue", "departments", "analytics", "records"):
            self.app._show_page(page_key)
            self.app.update_idletasks()

        # High arrival stress test in GUI
        high_cfg = SimulationConfig(
            simulation_duration=180.0,
            arrival_rate=180.0,
            avg_service_time=12.0,
            avg_patience=25.0,
            random_seed=9,
        )
        self.app._apply_new_config(high_cfg)
        self.app._run_instant()
        self.assertGreater(len(self.app.engine.patients), 400)
        for page_key in ("dashboard", "queue", "departments", "analytics", "records"):
            self.app._show_page(page_key)
            self.app.update_idletasks()

    def test_settings_invalid_input_handled(self) -> None:
        spage = self.app.pages["settings"]
        spage._vars["arrival_rate"].set("-5")
        spage._vars["emergency_doctors"].set("abc")
        with patch("gui.settings_page.messagebox.showerror") as mock_err:
            parsed = spage._parse_and_validate()
            self.assertIsNone(parsed)
            mock_err.assert_called_once()


if __name__ == "__main__":
    unittest.main()
