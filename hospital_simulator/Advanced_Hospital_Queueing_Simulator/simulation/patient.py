"""Patient data structures, triage levels, and fictional identifier generation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import numpy as np


class DepartmentName(str, Enum):
    """Hospital departments modeled in the simulator."""

    EMERGENCY = "Emergency"
    OPD = "OPD"
    DIAGNOSTICS = "Diagnostics"


class TriageLevel(str, Enum):
    """Four-level clinical triage priority categories."""

    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

    @property
    def priority_rank(self) -> int:
        """Lower integer means higher clinical priority."""
        return _TRIAGE_PRIORITY_RANK[self]


_TRIAGE_PRIORITY_RANK = {
    TriageLevel.CRITICAL: 1,
    TriageLevel.HIGH: 2,
    TriageLevel.MEDIUM: 3,
    TriageLevel.LOW: 4,
}


class PatientStatus(str, Enum):
    """Live operational status of a patient during simulation."""

    WAITING = "Waiting"
    IN_TREATMENT = "In Treatment"
    COMPLETED = "Completed"
    ABANDONED = "Abandoned"


class PatientOutcome(str, Enum):
    """Final/current outcome classification for analytics and reporting."""

    TREATED = "Treated"
    ABANDONED = "Abandoned"
    STILL_WAITING = "Still Waiting"
    IN_TREATMENT = "In Treatment"


# Curated fictional names (no real patient data)
_FIRST_NAMES = (
    "Aarav", "Ananya", "Vivaan", "Diya", "Aditya", "Ishaan", "Kavya", "Rohan",
    "Meera", "Siddharth", "Priya", "Karan", "Neha", "Arjun", "Sneha", "Vikram",
    "Pooja", "Rahul", "Riya", "Dev", "Tanvi", "Nikhil", "Shreya", "Varun",
    "Nandini", "Kabir", "Maya", "Harsh", "Aditi", "Pranav",
)

_LAST_NAMES = (
    "Sharma", "Patel", "Verma", "Nair", "Iyer", "Mehta", "Desai", "Reddy",
    "Gupta", "Joshi", "Kulkarni", "Rao", "Singh", "Kapoor", "Malhotra", "Bose",
    "Chauhan", "Menon", "Bhat", "Saxena", "Trivedi", "Agarwal", "Das", "Jain",
)


def generate_fictional_name(rng: np.random.Generator) -> str:
    """Generate a realistic fictional patient name."""
    first = _FIRST_NAMES[int(rng.integers(0, len(_FIRST_NAMES)))]
    last = _LAST_NAMES[int(rng.integers(0, len(_LAST_NAMES)))]
    return f"{first} {last}"


@dataclass
class Patient:
    """Represents a single simulated patient and all lifecycle timestamps."""

    patient_id: str
    name: str
    arrival_time: float
    arrival_seq: int
    department: DepartmentName
    triage_level: TriageLevel
    patience_time: float
    status: PatientStatus = PatientStatus.WAITING
    outcome: PatientOutcome = PatientOutcome.STILL_WAITING
    assigned_resource: Optional[str] = None
    service_start_time: Optional[float] = None
    service_end_time: Optional[float] = None
    abandonment_time: Optional[float] = None
    scheduled_service_duration: Optional[float] = None

    @property
    def priority_rank(self) -> int:
        """Numeric priority rank (1 = Critical, 4 = Low)."""
        return self.triage_level.priority_rank

    def current_waiting_time(self, current_time: float) -> float:
        """Return exact waiting time in minutes as of `current_time`."""
        if self.service_start_time is not None:
            return max(0.0, self.service_start_time - self.arrival_time)
        if self.abandonment_time is not None:
            return max(0.0, self.abandonment_time - self.arrival_time)
        return max(0.0, current_time - self.arrival_time)

    def current_service_time(self, current_time: float) -> float:
        """Return service duration in minutes (completed or elapsed in treatment)."""
        if self.service_start_time is None:
            return 0.0
        if self.service_end_time is not None:
            return max(0.0, self.service_end_time - self.service_start_time)
        return max(0.0, current_time - self.service_start_time)

    def current_time_in_hospital(self, current_time: float) -> float:
        """Return total elapsed or completed time in hospital in minutes."""
        if self.service_end_time is not None:
            return max(0.0, self.service_end_time - self.arrival_time)
        if self.abandonment_time is not None:
            return max(0.0, self.abandonment_time - self.arrival_time)
        return max(0.0, current_time - self.arrival_time)
