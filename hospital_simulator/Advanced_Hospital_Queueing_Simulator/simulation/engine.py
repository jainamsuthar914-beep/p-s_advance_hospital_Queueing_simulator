"""Discrete-event simulation engine for the hospital queueing model."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import heapq
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from simulation.department import Department, Resource, ResourceRole
from simulation.patient import (
    DepartmentName,
    Patient,
    PatientOutcome,
    PatientStatus,
    TriageLevel,
    generate_fictional_name,
)


class SimulationState(str, Enum):
    """Lifecycle states of the discrete-event simulation."""

    IDLE = "Idle"
    RUNNING = "Running"
    PAUSED = "Paused"
    COMPLETED = "Completed"


class _EventType(str, Enum):
    ARRIVAL = "ARRIVAL"
    SERVICE_COMPLETE = "SERVICE_COMPLETE"
    ABANDONMENT = "ABANDONMENT"


@dataclass
class SimulationConfig:
    """Validated user-configurable simulation parameters."""

    simulation_duration: float = 480.0      # minutes (8 hours)
    arrival_rate: float = 12.0              # patients per hour
    avg_service_time: float = 15.0          # minutes
    avg_patience: float = 45.0              # minutes
    emergency_doctors: int = 2
    opd_doctors: int = 3
    nurses: int = 3
    diagnostic_resources: int = 2
    service_level_target: float = 30.0      # minutes
    simulation_speed: float = 15.0          # simulated minutes per real second
    random_seed: Optional[int] = None

    def validate(self) -> List[str]:
        """Return a list of validation error messages (empty when valid)."""
        errors: List[str] = []
        if self.simulation_duration <= 0 or self.simulation_duration > 10080:
            errors.append("Simulation duration must be between 1 and 10,080 minutes (7 days).")
        if self.arrival_rate < 0 or self.arrival_rate > 1000:
            errors.append("Average patient arrival rate must be between 0 and 1,000 patients/hour.")
        if self.avg_service_time <= 0 or self.avg_service_time > 600:
            errors.append("Average service time must be between 0.1 and 600 minutes.")
        if self.avg_patience <= 0 or self.avg_patience > 1440:
            errors.append("Average patient patience must be between 0.1 and 1,440 minutes.")
        if self.emergency_doctors < 0 or self.emergency_doctors > 100:
            errors.append("Emergency doctors must be an integer between 0 and 100.")
        if self.opd_doctors < 0 or self.opd_doctors > 100:
            errors.append("OPD doctors must be an integer between 0 and 100.")
        if self.nurses < 0 or self.nurses > 100:
            errors.append("Nurses must be an integer between 0 and 100.")
        if self.diagnostic_resources < 0 or self.diagnostic_resources > 100:
            errors.append("Diagnostic resources must be an integer between 0 and 100.")
        if self.service_level_target <= 0 or self.service_level_target > 1440:
            errors.append("Service-level target must be between 0.1 and 1,440 minutes.")
        if self.simulation_speed <= 0 or self.simulation_speed > 10000:
            errors.append("Simulation speed must be between 0.1 and 10,000.")
        return errors

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SimulationConfig":
        """Build a SimulationConfig from a dictionary, raising ValueError on bad input."""
        defaults = cls()
        try:
            cfg = cls(
                simulation_duration=float(data.get("simulation_duration", defaults.simulation_duration)),
                arrival_rate=float(data.get("arrival_rate", defaults.arrival_rate)),
                avg_service_time=float(data.get("avg_service_time", defaults.avg_service_time)),
                avg_patience=float(data.get("avg_patience", defaults.avg_patience)),
                emergency_doctors=int(data.get("emergency_doctors", defaults.emergency_doctors)),
                opd_doctors=int(data.get("opd_doctors", defaults.opd_doctors)),
                nurses=int(data.get("nurses", defaults.nurses)),
                diagnostic_resources=int(data.get("diagnostic_resources", defaults.diagnostic_resources)),
                service_level_target=float(data.get("service_level_target", defaults.service_level_target)),
                simulation_speed=float(data.get("simulation_speed", defaults.simulation_speed)),
                random_seed=(
                    None if data.get("random_seed") in (None, "") else int(data["random_seed"])
                ),
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid configuration value: {exc}") from exc

        errors = cfg.validate()
        if errors:
            raise ValueError("\n".join(errors))
        return cfg


@dataclass
class TimelinePoint:
    """Snapshot of system counts at a specific simulation timestamp."""

    time: float
    total_waiting: int
    emergency_waiting: int
    opd_waiting: int
    diagnostics_waiting: int
    in_treatment: int
    cumulative_arrivals: int
    cumulative_treated: int
    cumulative_abandoned: int


# Realistic probabilistic routing across the three hospital departments
_DEPARTMENT_CHOICES = (
    DepartmentName.EMERGENCY,
    DepartmentName.OPD,
    DepartmentName.DIAGNOSTICS,
)
_DEPARTMENT_WEIGHTS = (0.30, 0.45, 0.25)

# Triage mix conditioned on department (Emergency receives more acute cases)
_TRIAGE_LEVELS = (
    TriageLevel.CRITICAL,
    TriageLevel.HIGH,
    TriageLevel.MEDIUM,
    TriageLevel.LOW,
)
_TRIAGE_WEIGHTS_BY_DEPT = {
    DepartmentName.EMERGENCY: (0.20, 0.35, 0.30, 0.15),
    DepartmentName.OPD: (0.03, 0.17, 0.45, 0.35),
    DepartmentName.DIAGNOSTICS: (0.05, 0.25, 0.45, 0.25),
}


class SimulationEngine:
    """Pure discrete-event simulation engine (no GUI dependencies or sleep calls)."""

    def __init__(self, config: Optional[SimulationConfig] = None) -> None:
        self.config: SimulationConfig = config or SimulationConfig()
        errors = self.config.validate()
        if errors:
            raise ValueError("\n".join(errors))

        self.state: SimulationState = SimulationState.IDLE
        self.current_time: float = 0.0
        self.rng: np.random.Generator = np.random.default_rng(self.config.random_seed)

        self.departments: Dict[DepartmentName, Department] = {}
        self.all_resources: List[Resource] = []
        self.patients: List[Patient] = []

        self._event_heap: List[Tuple[float, int, _EventType, Dict[str, Any]]] = []
        self._event_seq: int = 0
        self._patient_seq: int = 0

        self.hospital_area_queue: float = 0.0
        self.hospital_area_system: float = 0.0
        self.max_queue_length: int = 0
        self.total_treated: int = 0
        self.total_abandoned: int = 0
        self.timeline: List[TimelinePoint] = []
        self._last_snapshot_time: float = -1.0

        self.reset(self.config)

    def reset(self, config: Optional[SimulationConfig] = None) -> None:
        """Reset simulation state, queues, resources, and event calendar."""
        if config is not None:
            errors = config.validate()
            if errors:
                raise ValueError("\n".join(errors))
            self.config = config

        self.state = SimulationState.IDLE
        self.current_time = 0.0
        self.rng = np.random.default_rng(self.config.random_seed)

        # Build resources per department
        ed_resources: List[Resource] = []
        for idx in range(1, self.config.emergency_doctors + 1):
            ed_resources.append(
                Resource(f"ED-Doc-{idx}", ResourceRole.EMERGENCY_DOCTOR, DepartmentName.EMERGENCY)
            )
        for idx in range(1, self.config.nurses + 1):
            ed_resources.append(
                Resource(f"Nurse-{idx}", ResourceRole.NURSE, DepartmentName.EMERGENCY)
            )

        opd_resources: List[Resource] = [
            Resource(f"OPD-Doc-{idx}", ResourceRole.OPD_DOCTOR, DepartmentName.OPD)
            for idx in range(1, self.config.opd_doctors + 1)
        ]

        diag_resources: List[Resource] = [
            Resource(f"Diag-{idx}", ResourceRole.DIAGNOSTIC, DepartmentName.DIAGNOSTICS)
            for idx in range(1, self.config.diagnostic_resources + 1)
        ]

        self.departments = {
            DepartmentName.EMERGENCY: Department(DepartmentName.EMERGENCY, ed_resources),
            DepartmentName.OPD: Department(DepartmentName.OPD, opd_resources),
            DepartmentName.DIAGNOSTICS: Department(DepartmentName.DIAGNOSTICS, diag_resources),
        }
        self.all_resources = ed_resources + opd_resources + diag_resources
        self.patients = []

        self._event_heap = []
        self._event_seq = 0
        self._patient_seq = 0

        self.hospital_area_queue = 0.0
        self.hospital_area_system = 0.0
        self.max_queue_length = 0
        self.total_treated = 0
        self.total_abandoned = 0
        self.timeline = []
        self._last_snapshot_time = -1.0

        # Schedule the first patient arrival if arrival_rate > 0
        if self.config.arrival_rate > 0:
            first_arrival = self._sample_interarrival()
            if first_arrival <= self.config.simulation_duration:
                self._schedule_event(first_arrival, _EventType.ARRIVAL, {})

        self._record_timeline_point(force=True)

    # ------------------------------------------------------------------
    # State transitions
    # ------------------------------------------------------------------
    def start(self) -> None:
        if self.state in (SimulationState.IDLE, SimulationState.PAUSED):
            self.state = SimulationState.RUNNING

    def pause(self) -> None:
        if self.state == SimulationState.RUNNING:
            self.state = SimulationState.PAUSED

    def resume(self) -> None:
        if self.state == SimulationState.PAUSED:
            self.state = SimulationState.RUNNING

    def run_until_end(self) -> None:
        """Execute the remaining simulation instantaneously to completion."""
        if self.state == SimulationState.COMPLETED:
            return
        self.state = SimulationState.RUNNING
        self.advance_to(self.config.simulation_duration)

    # ------------------------------------------------------------------
    # Event scheduling & random variates
    # ------------------------------------------------------------------
    def _sample_interarrival(self) -> float:
        mean_interarrival = 60.0 / self.config.arrival_rate
        return float(self.rng.exponential(mean_interarrival))

    def _sample_service_time(self) -> float:
        return float(self.rng.exponential(self.config.avg_service_time))

    def _sample_patience_time(self) -> float:
        return float(self.rng.exponential(self.config.avg_patience))

    def _sample_department(self) -> DepartmentName:
        idx = int(self.rng.choice(len(_DEPARTMENT_CHOICES), p=_DEPARTMENT_WEIGHTS))
        return _DEPARTMENT_CHOICES[idx]

    def _sample_triage(self, department: DepartmentName) -> TriageLevel:
        weights = _TRIAGE_WEIGHTS_BY_DEPT[department]
        idx = int(self.rng.choice(len(_TRIAGE_LEVELS), p=weights))
        return _TRIAGE_LEVELS[idx]

    def _schedule_event(self, time: float, event_type: _EventType, payload: Dict[str, Any]) -> None:
        self._event_seq += 1
        heapq.heappush(self._event_heap, (time, self._event_seq, event_type, payload))

    # ------------------------------------------------------------------
    # Time progression
    # ------------------------------------------------------------------
    def _integrate_until(self, next_time: float) -> None:
        dt = next_time - self.current_time
        if dt <= 0.0:
            self.current_time = next_time
            return

        total_waiting = self.current_waiting_count()
        total_in_treatment = self.current_in_treatment_count()
        self.hospital_area_queue += total_waiting * dt
        self.hospital_area_system += (total_waiting + total_in_treatment) * dt
        if total_waiting > self.max_queue_length:
            self.max_queue_length = total_waiting

        for dept in self.departments.values():
            dept.integrate_time(dt, next_time)

        self.current_time = next_time

    def advance_to(self, target_time: float) -> None:
        """Advance discrete-event clock safely up to `target_time`."""
        bounded_target = min(float(target_time), self.config.simulation_duration)
        if bounded_target < self.current_time:
            return

        sample_interval = max(1.0, self.config.simulation_duration / 120.0)

        while self._event_heap and self._event_heap[0][0] <= bounded_target:
            event_time, _, event_type, payload = heapq.heappop(self._event_heap)

            # Record intermediate timeline snapshots across large gaps so charts stay smooth
            while (
                self._last_snapshot_time >= 0.0
                and event_time - self._last_snapshot_time >= sample_interval
            ):
                step_t = self._last_snapshot_time + sample_interval
                self._integrate_until(step_t)
                self._record_timeline_point(force=True)

            self._integrate_until(event_time)

            if event_type == _EventType.ARRIVAL:
                self._handle_arrival(event_time)
            elif event_type == _EventType.SERVICE_COMPLETE:
                self._handle_service_complete(event_time, payload["resource"], payload["patient"])
            elif event_type == _EventType.ABANDONMENT:
                self._handle_abandonment(event_time, payload["patient"])

            # Record timeline changes immediately on significant intervals or end of batch
            if event_time - self._last_snapshot_time >= max(0.5, sample_interval * 0.5):
                self._record_timeline_point(force=True)

        # Advance remaining gap cleanly to bounded_target
        while (
            self._last_snapshot_time >= 0.0
            and bounded_target - self._last_snapshot_time >= sample_interval
        ):
            step_t = self._last_snapshot_time + sample_interval
            self._integrate_until(step_t)
            self._record_timeline_point(force=True)

        self._integrate_until(bounded_target)
        self._record_timeline_point(force=False)

        if self.current_time >= self.config.simulation_duration:
            self.state = SimulationState.COMPLETED
            self._record_timeline_point(force=True)

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------
    def _handle_arrival(self, time: float) -> None:
        self._patient_seq += 1
        dept_name = self._sample_department()
        triage = self._sample_triage(dept_name)
        patient = Patient(
            patient_id=f"PAT-{self._patient_seq:04d}",
            name=generate_fictional_name(self.rng),
            arrival_time=time,
            arrival_seq=self._patient_seq,
            department=dept_name,
            triage_level=triage,
            patience_time=self._sample_patience_time(),
        )
        self.patients.append(patient)

        dept = self.departments[dept_name]
        dept.total_arrived += 1
        dept.patients.append(patient)

        # Schedule next arrival if within simulation horizon
        if self.config.arrival_rate > 0:
            next_arrival_time = time + self._sample_interarrival()
            if next_arrival_time <= self.config.simulation_duration:
                self._schedule_event(next_arrival_time, _EventType.ARRIVAL, {})

        # Assign immediately if a resource is available; otherwise enqueue
        prefer_doctor = triage in (TriageLevel.CRITICAL, TriageLevel.HIGH)
        resource = dept.get_available_resource(prefer_doctor=prefer_doctor)
        if resource is not None:
            self._start_service(time, patient, resource)
        else:
            dept.enqueue(patient)
            self.max_queue_length = max(self.max_queue_length, self.current_waiting_count())
            abandon_time = time + patient.patience_time
            if abandon_time <= self.config.simulation_duration:
                self._schedule_event(abandon_time, _EventType.ABANDONMENT, {"patient": patient})

    def _start_service(self, time: float, patient: Patient, resource: Resource) -> None:
        patient.status = PatientStatus.IN_TREATMENT
        patient.outcome = PatientOutcome.IN_TREATMENT
        patient.service_start_time = time
        service_dur = self._sample_service_time()
        patient.scheduled_service_duration = service_dur
        resource.assign(patient, time)
        self._schedule_event(
            time + service_dur,
            _EventType.SERVICE_COMPLETE,
            {"resource": resource, "patient": patient},
        )

    def _handle_service_complete(self, time: float, resource: Resource, patient: Patient) -> None:
        patient.status = PatientStatus.COMPLETED
        patient.outcome = PatientOutcome.TREATED
        patient.service_end_time = time

        dept = self.departments[patient.department]
        dept.total_treated += 1
        self.total_treated += 1
        resource.release(time)

        # Immediately serve the highest-priority waiting patient in this department
        next_patient = dept.pop_next_waiting()
        if next_patient is not None:
            self._start_service(time, next_patient, resource)

    def _handle_abandonment(self, time: float, patient: Patient) -> None:
        # Ignore stale abandonment events if patient already started treatment or finished
        if patient.status != PatientStatus.WAITING:
            return
        dept = self.departments[patient.department]
        dept.mark_abandoned(patient)
        patient.status = PatientStatus.ABANDONED
        patient.outcome = PatientOutcome.ABANDONED
        patient.abandonment_time = time
        self.total_abandoned += 1

    # ------------------------------------------------------------------
    # Live helpers
    # ------------------------------------------------------------------
    def current_waiting_count(self) -> int:
        return sum(d.waiting_count for d in self.departments.values())

    def current_in_treatment_count(self) -> int:
        return sum(d.busy_resources for d in self.departments.values())

    def _record_timeline_point(self, force: bool = False) -> None:
        if not force and self.timeline and abs(self.timeline[-1].time - self.current_time) < 1e-9:
            return
        point = TimelinePoint(
            time=self.current_time,
            total_waiting=self.current_waiting_count(),
            emergency_waiting=self.departments[DepartmentName.EMERGENCY].waiting_count,
            opd_waiting=self.departments[DepartmentName.OPD].waiting_count,
            diagnostics_waiting=self.departments[DepartmentName.DIAGNOSTICS].waiting_count,
            in_treatment=self.current_in_treatment_count(),
            cumulative_arrivals=len(self.patients),
            cumulative_treated=self.total_treated,
            cumulative_abandoned=self.total_abandoned,
        )
        if self.timeline and abs(self.timeline[-1].time - self.current_time) < 1e-9:
            self.timeline[-1] = point
        else:
            self.timeline.append(point)
        self._last_snapshot_time = self.current_time
