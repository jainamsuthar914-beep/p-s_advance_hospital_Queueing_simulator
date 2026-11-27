"""Comprehensive statistical analysis module with edge-case safety."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import numpy as np
import pandas as pd

from simulation.department import ResourceRole
from simulation.engine import SimulationEngine
from simulation.patient import DepartmentName, Patient, PatientStatus, TriageLevel


@dataclass
class DepartmentStats:
    """Aggregated operational and queueing metrics for a single department."""

    name: str
    total_resources: int
    busy_resources: int
    available_resources: int
    patients_arrived: int
    patients_treated: int
    patients_abandoned: int
    patients_waiting: int
    patients_in_treatment: int
    avg_waiting_time: float
    avg_queue_length: float
    max_queue_length: int
    utilization_pct: float
    busy_time: float
    idle_time: float


@dataclass
class ResourceCategoryStats:
    """Aggregated metrics for a clinical resource category."""

    role: str
    count: int
    busy_count: int
    available_count: int
    utilization_pct: float
    busy_time: float
    idle_time: float


@dataclass
class HospitalStatistics:
    """Complete hospital queueing statistics snapshot at `elapsed_time`."""

    elapsed_time: float
    # Patient counts & rates
    total_arrived: int
    total_treated: int
    total_abandoned: int
    total_waiting: int
    total_in_treatment: int
    completion_rate_pct: float
    abandonment_rate_pct: float

    # Waiting-time metrics (over all arrived patients using exact/elapsed wait)
    avg_waiting_time: float
    median_waiting_time: float
    min_waiting_time: float
    max_waiting_time: float
    std_waiting_time: float
    p90_waiting_time: float
    avg_waiting_time_treated: float

    # Service-time & hospital-stay metrics (over completed/treated patients)
    avg_service_time: float
    median_service_time: float
    avg_time_in_hospital: float
    max_time_in_hospital: float

    # Queue metrics
    current_queue_length: int
    avg_queue_length: float
    max_queue_length: int
    avg_patients_in_system: float

    # Resource utilization & busy/idle times
    doctor_utilization_pct: float
    nurse_utilization_pct: float
    diagnostic_utilization_pct: float
    overall_utilization_pct: float
    total_busy_time: float
    total_idle_time: float

    # Service level
    service_level_target: float
    service_level_pct: float
    started_within_target_count: int

    # Detailed breakdowns
    by_department: Dict[str, DepartmentStats] = field(default_factory=dict)
    by_resource_role: Dict[str, ResourceCategoryStats] = field(default_factory=dict)
    avg_wait_by_triage: Dict[str, float] = field(default_factory=dict)
    waiting_times_list: List[float] = field(default_factory=list)


def _safe_stats(values: List[float]) -> tuple[float, float, float, float, float, float]:
    """Return (mean, median, min, max, std, p90) safely for empty or singleton arrays."""
    if not values:
        return 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    arr = np.asarray(values, dtype=float)
    return (
        float(np.mean(arr)),
        float(np.median(arr)),
        float(np.min(arr)),
        float(np.max(arr)),
        float(np.std(arr, ddof=0)),
        float(np.percentile(arr, 90)),
    )


def compute_statistics(
    engine: SimulationEngine, current_time: Optional[float] = None
) -> HospitalStatistics:
    """Compute exact queueing, waiting, service, resource, and service-level metrics."""
    elapsed = engine.current_time if current_time is None else float(current_time)
    patients = engine.patients

    total_arrived = len(patients)
    treated_patients = [p for p in patients if p.status == PatientStatus.COMPLETED]
    abandoned_patients = [p for p in patients if p.status == PatientStatus.ABANDONED]
    waiting_patients = [p for p in patients if p.status == PatientStatus.WAITING]
    in_treatment_patients = [p for p in patients if p.status == PatientStatus.IN_TREATMENT]
    started_patients = [p for p in patients if p.service_start_time is not None]

    total_treated = len(treated_patients)
    total_abandoned = len(abandoned_patients)
    total_waiting = len(waiting_patients)
    total_in_treatment = len(in_treatment_patients)

    completion_rate = (total_treated / total_arrived * 100.0) if total_arrived > 0 else 0.0
    abandonment_rate = (total_abandoned / total_arrived * 100.0) if total_arrived > 0 else 0.0

    # Waiting-time distribution over all arrived patients (realized wait or elapsed wait)
    all_waits = [p.current_waiting_time(elapsed) for p in patients]
    avg_wait, med_wait, min_wait, max_wait, std_wait, p90_wait = _safe_stats(all_waits)

    treated_waits = [p.current_waiting_time(elapsed) for p in treated_patients]
    avg_wait_treated = float(np.mean(treated_waits)) if treated_waits else 0.0

    # Service-time and hospital-stay statistics over completed (treated) patients
    service_times = [p.current_service_time(elapsed) for p in treated_patients]
    stay_times = [p.current_time_in_hospital(elapsed) for p in treated_patients]
    avg_svc = float(np.mean(service_times)) if service_times else 0.0
    med_svc = float(np.median(service_times)) if service_times else 0.0
    avg_stay = float(np.mean(stay_times)) if stay_times else 0.0
    max_stay = float(np.max(stay_times)) if stay_times else 0.0

    # Time-weighted queue & system metrics
    avg_q_len = (engine.hospital_area_queue / elapsed) if elapsed > 0.0 else 0.0
    avg_sys_len = (engine.hospital_area_system / elapsed) if elapsed > 0.0 else 0.0

    # Resource-category statistics
    role_groups = {
        "Doctors": [
            r
            for r in engine.all_resources
            if r.role in (ResourceRole.EMERGENCY_DOCTOR, ResourceRole.OPD_DOCTOR)
        ],
        "Nurses": [r for r in engine.all_resources if r.role == ResourceRole.NURSE],
        "Diagnostic": [r for r in engine.all_resources if r.role == ResourceRole.DIAGNOSTIC],
    }

    by_role: Dict[str, ResourceCategoryStats] = {}
    for label, res_list in role_groups.items():
        cnt = len(res_list)
        busy_cnt = sum(1 for r in res_list if r.is_busy)
        busy_t = sum(r.total_busy_time for r in res_list)
        cap_t = cnt * elapsed
        idle_t = max(0.0, cap_t - busy_t) if cap_t > 0.0 else 0.0
        util = min(100.0, max(0.0, (busy_t / cap_t) * 100.0)) if cap_t > 0.0 else 0.0
        by_role[label] = ResourceCategoryStats(
            role=label,
            count=cnt,
            busy_count=busy_cnt,
            available_count=cnt - busy_cnt,
            utilization_pct=util,
            busy_time=busy_t,
            idle_time=idle_t,
        )

    total_res_cnt = len(engine.all_resources)
    total_busy_time = sum(r.total_busy_time for r in engine.all_resources)
    total_cap_time = total_res_cnt * elapsed
    total_idle_time = max(0.0, total_cap_time - total_busy_time) if total_cap_time > 0.0 else 0.0
    overall_util = (
        min(100.0, max(0.0, (total_busy_time / total_cap_time) * 100.0))
        if total_cap_time > 0.0
        else 0.0
    )

    # Department breakdown
    by_dept: Dict[str, DepartmentStats] = {}
    for dept_enum in (DepartmentName.EMERGENCY, DepartmentName.OPD, DepartmentName.DIAGNOSTICS):
        dept = engine.departments[dept_enum]
        dept_waits = [p.current_waiting_time(elapsed) for p in dept.patients]
        dept_avg_wait = float(np.mean(dept_waits)) if dept_waits else 0.0
        dept_in_tx = dept.busy_resources
        by_dept[dept_enum.value] = DepartmentStats(
            name=dept_enum.value,
            total_resources=dept.total_resources,
            busy_resources=dept.busy_resources,
            available_resources=dept.available_resources,
            patients_arrived=dept.total_arrived,
            patients_treated=dept.total_treated,
            patients_abandoned=dept.total_abandoned,
            patients_waiting=dept.waiting_count,
            patients_in_treatment=dept_in_tx,
            avg_waiting_time=dept_avg_wait,
            avg_queue_length=dept.average_queue_length(elapsed),
            max_queue_length=dept.max_queue_length,
            utilization_pct=dept.utilization_pct(elapsed),
            busy_time=dept.total_busy_time(),
            idle_time=dept.total_idle_time(elapsed),
        )

    # Average wait by triage level
    avg_wait_triage: Dict[str, float] = {}
    for lvl in TriageLevel:
        lvl_waits = [p.current_waiting_time(elapsed) for p in patients if p.triage_level == lvl]
        avg_wait_triage[lvl.value] = float(np.mean(lvl_waits)) if lvl_waits else 0.0

    # Service-level target compliance: arrived patients who started treatment within target
    target = engine.config.service_level_target
    started_within = sum(
        1 for p in started_patients if p.current_waiting_time(elapsed) <= target + 1e-9
    )
    sl_pct = (started_within / total_arrived * 100.0) if total_arrived > 0 else 0.0

    return HospitalStatistics(
        elapsed_time=elapsed,
        total_arrived=total_arrived,
        total_treated=total_treated,
        total_abandoned=total_abandoned,
        total_waiting=total_waiting,
        total_in_treatment=total_in_treatment,
        completion_rate_pct=completion_rate,
        abandonment_rate_pct=abandonment_rate,
        avg_waiting_time=avg_wait,
        median_waiting_time=med_wait,
        min_waiting_time=min_wait,
        max_waiting_time=max_wait,
        std_waiting_time=std_wait,
        p90_waiting_time=p90_wait,
        avg_waiting_time_treated=avg_wait_treated,
        avg_service_time=avg_svc,
        median_service_time=med_svc,
        avg_time_in_hospital=avg_stay,
        max_time_in_hospital=max_stay,
        current_queue_length=total_waiting,
        avg_queue_length=avg_q_len,
        max_queue_length=engine.max_queue_length,
        avg_patients_in_system=avg_sys_len,
        doctor_utilization_pct=by_role["Doctors"].utilization_pct,
        nurse_utilization_pct=by_role["Nurses"].utilization_pct,
        diagnostic_utilization_pct=by_role["Diagnostic"].utilization_pct,
        overall_utilization_pct=overall_util,
        total_busy_time=total_busy_time,
        total_idle_time=total_idle_time,
        service_level_target=target,
        service_level_pct=sl_pct,
        started_within_target_count=started_within,
        by_department=by_dept,
        by_resource_role=by_role,
        avg_wait_by_triage=avg_wait_triage,
        waiting_times_list=all_waits,
    )


def patients_to_dataframe(patients: List[Patient], current_time: float) -> pd.DataFrame:
    """Convert patient objects into a structured Pandas DataFrame for analysis and export."""
    columns = [
        "Patient ID",
        "Patient Name",
        "Department",
        "Triage Level",
        "Arrival Time",
        "Service Start Time",
        "Service End Time",
        "Waiting Time",
        "Service Time",
        "Time in Hospital",
        "Assigned Resource",
        "Patient Status",
        "Patient Outcome",
    ]
    if not patients:
        return pd.DataFrame(columns=columns)

    rows = []
    for p in patients:
        rows.append(
            {
                "Patient ID": p.patient_id,
                "Patient Name": p.name,
                "Department": p.department.value,
                "Triage Level": p.triage_level.value,
                "Arrival Time": round(p.arrival_time, 2),
                "Service Start Time": (
                    round(p.service_start_time, 2) if p.service_start_time is not None else ""
                ),
                "Service End Time": (
                    round(p.service_end_time, 2) if p.service_end_time is not None else ""
                ),
                "Waiting Time": round(p.current_waiting_time(current_time), 2),
                "Service Time": round(p.current_service_time(current_time), 2),
                "Time in Hospital": round(p.current_time_in_hospital(current_time), 2),
                "Assigned Resource": p.assigned_resource or "-",
                "Patient Status": p.status.value,
                "Patient Outcome": p.outcome.value,
            }
        )
    return pd.DataFrame(rows, columns=columns)
