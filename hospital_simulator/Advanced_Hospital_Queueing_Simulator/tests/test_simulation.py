"""Automated unit tests for the simulation engine, statistics, CSV export, and settings."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from simulation.department import Department, Resource, ResourceRole
from simulation.engine import SimulationConfig, SimulationEngine, SimulationState
from simulation.patient import (
    DepartmentName,
    Patient,
    PatientOutcome,
    PatientStatus,
    TriageLevel,
)
from simulation.statistics import compute_statistics, patients_to_dataframe
from utils.csv_export import CSV_EXPORT_COLUMNS, export_patients_to_csv
from utils.settings_manager import load_settings_from_json, save_settings_to_json


class TestPriorityQueueAndFIFO(unittest.TestCase):
    """Verify triage priority scheduling and FIFO tie-breaking within the same priority."""

    def test_triage_priority_and_fifo_order(self) -> None:
        dept = Department(
            DepartmentName.EMERGENCY,
            [Resource("ED-Doc-1", ResourceRole.EMERGENCY_DOCTOR, DepartmentName.EMERGENCY)],
        )
        p_low_1 = Patient("PAT-1", "A", 1.0, 1, DepartmentName.EMERGENCY, TriageLevel.LOW, 60.0)
        p_med_1 = Patient("PAT-2", "B", 2.0, 2, DepartmentName.EMERGENCY, TriageLevel.MEDIUM, 60.0)
        p_crit_1 = Patient("PAT-3", "C", 3.0, 3, DepartmentName.EMERGENCY, TriageLevel.CRITICAL, 60.0)
        p_crit_2 = Patient("PAT-4", "D", 4.0, 4, DepartmentName.EMERGENCY, TriageLevel.CRITICAL, 60.0)
        p_high_1 = Patient("PAT-5", "E", 5.0, 5, DepartmentName.EMERGENCY, TriageLevel.HIGH, 60.0)
        p_med_2 = Patient("PAT-6", "F", 6.0, 6, DepartmentName.EMERGENCY, TriageLevel.MEDIUM, 60.0)

        for p in (p_low_1, p_med_1, p_crit_1, p_crit_2, p_high_1, p_med_2):
            dept.enqueue(p)

        order = []
        while True:
            nxt = dept.pop_next_waiting()
            if nxt is None:
                break
            order.append(nxt.patient_id)

        # Expected: Critical (FIFO: 3, 4), High (5), Medium (FIFO: 2, 6), Low (1)
        self.assertEqual(order, ["PAT-3", "PAT-4", "PAT-5", "PAT-2", "PAT-6", "PAT-1"])

    def test_waiting_time_calculation_with_priority_preemption_in_queue(self) -> None:
        # Simulate exact patient waits when higher priority jumps ahead in queue
        dept = Department(
            DepartmentName.OPD,
            [Resource("OPD-Doc-1", ResourceRole.OPD_DOCTOR, DepartmentName.OPD)],
        )
        p_low = Patient("PAT-1", "Low", 1.0, 1, DepartmentName.OPD, TriageLevel.LOW, 100.0)
        p_crit = Patient("PAT-2", "Crit", 3.0, 2, DepartmentName.OPD, TriageLevel.CRITICAL, 100.0)
        dept.enqueue(p_low)
        dept.enqueue(p_crit)

        first = dept.pop_next_waiting()
        assert first is not None
        first.service_start_time = 10.0
        second = dept.pop_next_waiting()
        assert second is not None
        second.service_start_time = 20.0

        self.assertEqual(first.patient_id, "PAT-2")
        self.assertAlmostEqual(first.current_waiting_time(25.0), 7.0)  # 10 - 3
        self.assertEqual(second.patient_id, "PAT-1")
        self.assertAlmostEqual(second.current_waiting_time(25.0), 19.0)  # 20 - 1


class TestSimulationEngineAndEdgeCases(unittest.TestCase):
    """Test DES lifecycle, normal runs, and all statistical edge cases."""

    def test_normal_simulation_run_and_conservation(self) -> None:
        cfg = SimulationConfig(
            simulation_duration=240.0,
            arrival_rate=15.0,
            avg_service_time=12.0,
            avg_patience=40.0,
            emergency_doctors=2,
            opd_doctors=2,
            nurses=2,
            diagnostic_resources=2,
            random_seed=42,
        )
        engine = SimulationEngine(cfg)
        engine.run_until_end()
        stats = compute_statistics(engine)

        self.assertEqual(engine.state, SimulationState.COMPLETED)
        self.assertAlmostEqual(engine.current_time, 240.0)
        self.assertGreater(stats.total_arrived, 0)
        # Conservation of patients
        self.assertEqual(
            stats.total_arrived,
            stats.total_treated
            + stats.total_abandoned
            + stats.total_waiting
            + stats.total_in_treatment,
        )
        self.assertGreaterEqual(stats.doctor_utilization_pct, 0.0)
        self.assertLessEqual(stats.doctor_utilization_pct, 100.0)
        self.assertGreaterEqual(stats.service_level_pct, 0.0)
        self.assertLessEqual(stats.service_level_pct, 100.0)

    def test_pause_resume_and_reset(self) -> None:
        cfg = SimulationConfig(simulation_duration=120.0, arrival_rate=12.0, random_seed=7)
        engine = SimulationEngine(cfg)
        self.assertEqual(engine.state, SimulationState.IDLE)

        engine.start()
        self.assertEqual(engine.state, SimulationState.RUNNING)
        engine.advance_to(50.0)
        self.assertAlmostEqual(engine.current_time, 50.0)

        engine.pause()
        self.assertEqual(engine.state, SimulationState.PAUSED)
        engine.resume()
        self.assertEqual(engine.state, SimulationState.RUNNING)
        engine.advance_to(120.0)
        self.assertEqual(engine.state, SimulationState.COMPLETED)

        engine.reset()
        self.assertEqual(engine.state, SimulationState.IDLE)
        self.assertAlmostEqual(engine.current_time, 0.0)
        self.assertEqual(len(engine.patients), 0)
        self.assertEqual(engine.total_treated, 0)
        self.assertEqual(engine.total_abandoned, 0)

    def test_zero_patients_edge_case(self) -> None:
        cfg = SimulationConfig(simulation_duration=180.0, arrival_rate=0.0, random_seed=1)
        engine = SimulationEngine(cfg)
        engine.run_until_end()
        stats = compute_statistics(engine)

        self.assertEqual(stats.total_arrived, 0)
        self.assertEqual(stats.total_treated, 0)
        self.assertEqual(stats.total_abandoned, 0)
        self.assertEqual(stats.total_waiting, 0)
        self.assertEqual(stats.completion_rate_pct, 0.0)
        self.assertEqual(stats.abandonment_rate_pct, 0.0)
        self.assertEqual(stats.avg_waiting_time, 0.0)
        self.assertEqual(stats.p90_waiting_time, 0.0)
        self.assertEqual(stats.avg_service_time, 0.0)
        self.assertEqual(stats.doctor_utilization_pct, 0.0)
        self.assertEqual(stats.service_level_pct, 0.0)

    def test_zero_resources_edge_case(self) -> None:
        cfg = SimulationConfig(
            simulation_duration=180.0,
            arrival_rate=12.0,
            avg_service_time=15.0,
            avg_patience=30.0,
            emergency_doctors=0,
            opd_doctors=0,
            nurses=0,
            diagnostic_resources=0,
            random_seed=99,
        )
        engine = SimulationEngine(cfg)
        engine.run_until_end()
        stats = compute_statistics(engine)

        self.assertGreater(stats.total_arrived, 0)
        self.assertEqual(stats.total_treated, 0)
        self.assertEqual(stats.total_in_treatment, 0)
        self.assertGreater(stats.total_abandoned, 0)
        self.assertEqual(stats.total_abandoned + stats.total_waiting, stats.total_arrived)
        self.assertEqual(stats.doctor_utilization_pct, 0.0)
        self.assertEqual(stats.nurse_utilization_pct, 0.0)
        self.assertEqual(stats.diagnostic_utilization_pct, 0.0)
        self.assertEqual(stats.avg_service_time, 0.0)
        self.assertEqual(stats.service_level_pct, 0.0)
        self.assertGreater(stats.avg_waiting_time, 0.0)

    def test_very_low_arrival_rate_no_abandonment(self) -> None:
        cfg = SimulationConfig(
            simulation_duration=240.0,
            arrival_rate=1.0,  # ~1 patient/hour
            avg_service_time=5.0,
            avg_patience=120.0,
            emergency_doctors=3,
            opd_doctors=3,
            nurses=3,
            diagnostic_resources=3,
            random_seed=11,
        )
        engine = SimulationEngine(cfg)
        engine.run_until_end()
        stats = compute_statistics(engine)

        self.assertEqual(stats.total_abandoned, 0)
        self.assertEqual(stats.abandonment_rate_pct, 0.0)

    def test_high_arrival_rate_stress(self) -> None:
        cfg = SimulationConfig(
            simulation_duration=240.0,
            arrival_rate=240.0,  # 4 patients/minute (~960 patients)
            avg_service_time=15.0,
            avg_patience=20.0,
            emergency_doctors=2,
            opd_doctors=2,
            nurses=2,
            diagnostic_resources=1,
            random_seed=123,
        )
        engine = SimulationEngine(cfg)
        engine.run_until_end()
        stats = compute_statistics(engine)

        self.assertGreater(stats.total_arrived, 700)
        self.assertGreater(stats.total_abandoned, 0)
        self.assertEqual(
            stats.total_arrived,
            stats.total_treated
            + stats.total_abandoned
            + stats.total_waiting
            + stats.total_in_treatment,
        )
        self.assertGreater(stats.max_queue_length, 0)
        self.assertLessEqual(stats.overall_utilization_pct, 100.0)

    def test_busy_plus_idle_equals_capacity_time(self) -> None:
        cfg = SimulationConfig(simulation_duration=300.0, arrival_rate=18.0, random_seed=55)
        engine = SimulationEngine(cfg)
        engine.run_until_end()
        stats = compute_statistics(engine)

        total_res = len(engine.all_resources)
        expected_cap = total_res * 300.0
        self.assertAlmostEqual(stats.total_busy_time + stats.total_idle_time, expected_cap, places=6)


class TestUtilsAndValidation(unittest.TestCase):
    """Test configuration validation, JSON settings persistence, and CSV export."""

    def test_invalid_config_rejected(self) -> None:
        bad = SimulationConfig(simulation_duration=-10.0, arrival_rate=-1.0, emergency_doctors=-2)
        errors = bad.validate()
        self.assertGreaterEqual(len(errors), 3)
        with self.assertRaises(ValueError):
            SimulationEngine(bad)

    def test_settings_json_roundtrip(self) -> None:
        cfg = SimulationConfig(
            simulation_duration=360.0,
            arrival_rate=18.5,
            avg_service_time=12.5,
            avg_patience=50.0,
            emergency_doctors=3,
            opd_doctors=4,
            nurses=5,
            diagnostic_resources=2,
            service_level_target=25.0,
            simulation_speed=20.0,
            random_seed=101,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "settings.json"
            save_settings_to_json(cfg, path)
            loaded = load_settings_from_json(path)
            self.assertEqual(cfg.to_dict(), loaded.to_dict())

    def test_csv_export_and_dataframe(self) -> None:
        cfg = SimulationConfig(simulation_duration=120.0, arrival_rate=12.0, random_seed=12)
        engine = SimulationEngine(cfg)
        engine.run_until_end()

        df = patients_to_dataframe(engine.patients, engine.current_time)
        self.assertEqual(len(df), len(engine.patients))

        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "records.csv"
            count = export_patients_to_csv(engine.patients, engine.current_time, csv_path)
            self.assertEqual(count, len(engine.patients))
            header = csv_path.read_text(encoding="utf-8-sig").splitlines()[0].split(",")
            self.assertEqual(header, CSV_EXPORT_COLUMNS)


if __name__ == "__main__":
    unittest.main()
