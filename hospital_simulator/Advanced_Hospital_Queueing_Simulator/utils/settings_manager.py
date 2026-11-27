"""JSON settings persistence and validation helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Union

from simulation.engine import SimulationConfig


def save_settings_to_json(config: SimulationConfig, filepath: Union[str, Path]) -> None:
    """Validate and save simulation settings to a JSON file."""
    errors = config.validate()
    if errors:
        raise ValueError("\n".join(errors))
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(config.to_dict(), fh, indent=4)


def load_settings_from_json(filepath: Union[str, Path]) -> SimulationConfig:
    """Load and validate simulation settings from a JSON file."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Settings file not found: {path}")
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON settings file: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError("Settings JSON must contain a JSON object of parameters.")
    return SimulationConfig.from_dict(data)
