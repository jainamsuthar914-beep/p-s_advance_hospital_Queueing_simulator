"""Patient records CSV export powered by Pandas."""

from __future__ import annotations

from pathlib import Path
from typing import List, Union

from simulation.patient import Patient
from simulation.statistics import patients_to_dataframe

CSV_EXPORT_COLUMNS = [
    "Patient ID",
    "Department",
    "Triage Level",
    "Arrival Time",
    "Service Start Time",
    "Service End Time",
    "Waiting Time",
    "Service Time",
    "Time in Hospital",
    "Patient Outcome",
]


def export_patients_to_csv(
    patients: List[Patient],
    current_time: float,
    filepath: Union[str, Path],
) -> int:
    """Export patient records to CSV with exact required columns.

    Returns the number of exported records.
    """
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    df = patients_to_dataframe(patients, current_time)
    export_df = df[CSV_EXPORT_COLUMNS] if not df.empty else df.reindex(columns=CSV_EXPORT_COLUMNS)
    export_df.to_csv(path, index=False, encoding="utf-8-sig")
    return len(export_df)
