"""Department, resource pool, and priority-queue management."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import heapq
from typing import List, Optional, Tuple

from simulation.patient import DepartmentName, Patient, PatientStatus


class ResourceRole(str, Enum):
    """Clinical and diagnostic staff/equipment categories."""

    EMERGENCY_DOCTOR = "Emergency Doctor"
    OPD_DOCTOR = "OPD Doctor"
    NURSE = "Nurse"
    DIAGNOSTIC = "Diagnostic Resource"


@dataclass
class Resource:
    """Represents an individual hospital resource (doctor, nurse, or equipment)."""

    resource_id: str
    role: ResourceRole
    department: DepartmentName
    is_busy: bool = False
    current_patient_id: Optional[str] = None
    busy_since: Optional[float] = None
    total_busy_time: float = 0.0
    patients_served: int = 0

    def assign(self, patient: Patient, time: float) -> None:
        """Assign a patient to this resource at `time`."""
        self.is_busy = True
        self.current_patient_id = patient.patient_id
        self.busy_since = time
        patient.assigned_resource = self.resource_id

    def accumulate_busy_until(self, time: float) -> None:
        """Accrue busy time up to `time` without releasing the resource."""
        if self.is_busy and self.busy_since is not None and time > self.busy_since:
            self.total_busy_time += time - self.busy_since
            self.busy_since = time

    def release(self, time: float) -> None:
        """Complete service on the current patient and free the resource."""
        self.accumulate_busy_until(time)
        self.is_busy = False
        self.current_patient_id = None
        self.busy_since = None
        self.patients_served += 1


class Department:
    """Hospital department managing a priority queue and configurable resources."""

    def __init__(self, name: DepartmentName, resources: Optional[List[Resource]] = None) -> None:
        self.name = name
        self.resources: List[Resource] = list(resources or [])
        # Heap entries: (priority_rank, arrival_seq, Patient)
        self._queue: List[Tuple[int, int, Patient]] = []
        self._active_waiting_count: int = 0

        # Cumulative counters and time-weighted integrals
        self.total_arrived: int = 0
        self.total_treated: int = 0
        self.total_abandoned: int = 0
        self.area_queue_length: float = 0.0
        self.max_queue_length: int = 0
        self.patients: List[Patient] = []

    @property
    def total_resources(self) -> int:
        return len(self.resources)

    @property
    def busy_resources(self) -> int:
        return sum(1 for r in self.resources if r.is_busy)

    @property
    def available_resources(self) -> int:
        return sum(1 for r in self.resources if not r.is_busy)

    @property
    def waiting_count(self) -> int:
        """Active waiting queue size (excluding patients who already abandoned)."""
        return self._active_waiting_count

    def integrate_time(self, dt: float, current_time: float) -> None:
        """Accumulate queue-length integral and busy resource time over interval `dt`."""
        if dt <= 0.0:
            return
        self.area_queue_length += self._active_waiting_count * dt
        for resource in self.resources:
            if resource.is_busy:
                resource.accumulate_busy_until(current_time)

    def get_available_resource(self, prefer_doctor: bool = True) -> Optional[Resource]:
        """Return an idle resource, preferring doctors over nurses when both are free."""
        free = [r for r in self.resources if not r.is_busy]
        if not free:
            return None
        if prefer_doctor:
            for r in free:
                if r.role in (ResourceRole.EMERGENCY_DOCTOR, ResourceRole.OPD_DOCTOR):
                    return r
        return free[0]

    def enqueue(self, patient: Patient) -> None:
        """Insert a waiting patient into the triage priority queue (FIFO within priority)."""
        heapq.heappush(self._queue, (patient.priority_rank, patient.arrival_seq, patient))
        self._active_waiting_count += 1
        if self._active_waiting_count > self.max_queue_length:
            self.max_queue_length = self._active_waiting_count

    def pop_next_waiting(self) -> Optional[Patient]:
        """Pop the highest-priority active waiting patient, skipping abandoned entries."""
        while self._queue:
            _, _, patient = heapq.heappop(self._queue)
            if patient.status == PatientStatus.WAITING:
                self._active_waiting_count = max(0, self._active_waiting_count - 1)
                return patient
        return None

    def mark_abandoned(self, patient: Patient) -> None:
        """Decrement active waiting count when a queued patient abandons."""
        if patient.status == PatientStatus.WAITING:
            self._active_waiting_count = max(0, self._active_waiting_count - 1)
            self.total_abandoned += 1

    def get_waiting_patients(self) -> List[Patient]:
        """Return currently waiting patients ordered by (priority_rank, arrival_seq)."""
        waiting = [
            (prio, seq, p)
            for prio, seq, p in self._queue
            if p.status == PatientStatus.WAITING
        ]
        waiting.sort(key=lambda item: (item[0], item[1]))
        return [item[2] for item in waiting]

    def average_queue_length(self, elapsed_time: float) -> float:
        """Time-averaged number of waiting patients in this department."""
        if elapsed_time <= 0.0:
            return 0.0
        return self.area_queue_length / elapsed_time

    def total_busy_time(self) -> float:
        return sum(r.total_busy_time for r in self.resources)

    def total_idle_time(self, elapsed_time: float) -> float:
        if elapsed_time <= 0.0 or not self.resources:
            return 0.0
        capacity_time = len(self.resources) * elapsed_time
        return max(0.0, capacity_time - self.total_busy_time())

    def utilization_pct(self, elapsed_time: float) -> float:
        """Resource utilization percentage in [0, 100]."""
        if elapsed_time <= 0.0 or not self.resources:
            return 0.0
        capacity_time = len(self.resources) * elapsed_time
        return min(100.0, max(0.0, (self.total_busy_time() / capacity_time) * 100.0))
