"""Simulation Settings page with input validation, JSON save/load, presets, and assumptions."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Callable, Dict

from gui.theme import CardFrame, ScrollableFrame, Theme
from simulation.engine import SimulationConfig
from utils.settings_manager import load_settings_from_json, save_settings_to_json


class SettingsPage(ScrollableFrame):
    """Configures simulation timing, arrival/service distributions, resources, and JSON persistence."""

    def __init__(
        self,
        parent: tk.Widget,
        initial_config: SimulationConfig,
        on_apply_config: Callable[[SimulationConfig], None],
    ) -> None:
        super().__init__(parent, bg=Theme.BG)
        self.on_apply_config = on_apply_config
        self._vars: Dict[str, tk.StringVar] = {}
        self._build_ui()
        self.set_form_from_config(initial_config)

    def _build_ui(self) -> None:
        wrap = tk.Frame(self.inner, bg=Theme.BG)
        wrap.pack(fill="both", expand=True, padx=2, pady=2)

        header = tk.Frame(wrap, bg=Theme.BG)
        header.pack(fill="x", pady=(0, 12))
        tk.Label(
            header,
            text="Simulation Settings & Model Parameters",
            font=Theme.FONT_PAGE_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.BG,
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Configure queueing distributions, hospital capacity, service targets, and JSON configuration profiles",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.BG,
        ).pack(anchor="w")

        # Validation feedback banner (hidden unless error/success)
        self.feedback_label = tk.Label(
            wrap,
            text="",
            font=Theme.FONT_BODY_BOLD,
            fg=Theme.GREEN,
            bg=Theme.GREEN_BG,
            padx=12,
            pady=8,
            anchor="w",
            justify="left",
        )

        # Form columns
        self.form_grid = tk.Frame(wrap, bg=Theme.BG)
        self.form_grid.pack(fill="x", pady=(0, 12))
        self.form_grid.grid_columnconfigure(0, weight=1, uniform="set_col")
        self.form_grid.grid_columnconfigure(1, weight=1, uniform="set_col")

        # Card 1: Arrival, Service & Clock Parameters
        left_card = CardFrame(self.form_grid, accent_color=Theme.NAVY, padx=16, pady=14)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        tk.Label(
            left_card.body,
            text="Arrival, Service & Timing Parameters",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(anchor="w", pady=(0, 10))

        timing_fields = [
            ("simulation_duration", "Simulation Duration (minutes)", "Total simulated horizon (e.g., 480 = 8 hrs)"),
            ("arrival_rate", "Average Arrival Rate (patients/hour)", "Exponential interarrival mean = 60 / rate"),
            ("avg_service_time", "Average Service Time (minutes)", "Exponential mean treatment duration"),
            ("avg_patience", "Average Patient Patience (minutes)", "Exponential mean wait before abandonment"),
            ("service_level_target", "Service-Level Target (minutes)", "Target wait threshold (e.g., 30 min)"),
            ("simulation_speed", "Simulation Speed (sim min / sec)", "Higher values advance simulation clock faster"),
            ("random_seed", "Random Seed (optional integer)", "Leave blank for random runs or enter integer (e.g., 42)"),
        ]
        self._build_fields(left_card.body, timing_fields)

        # Card 2: Department Resource Counts + Quick Presets
        right_card = CardFrame(self.form_grid, accent_color=Theme.TEAL, padx=16, pady=14)
        right_card.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        tk.Label(
            right_card.body,
            text="Hospital Department Resource Capacity",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(anchor="w", pady=(0, 10))

        resource_fields = [
            ("emergency_doctors", "Emergency Doctors", "Assigned to Emergency Department"),
            ("opd_doctors", "OPD Doctors", "Assigned to Outpatient Department"),
            ("nurses", "Nurses", "Emergency triage & clinical support staff"),
            ("diagnostic_resources", "Diagnostic Resources", "Lab / imaging units in Diagnostics Dept"),
        ]
        self._build_fields(right_card.body, resource_fields)

        # Quick Scenario Presets
        tk.Frame(right_card.body, bg=Theme.BORDER_LIGHT, height=1).pack(fill="x", pady=(14, 10))
        tk.Label(
            right_card.body,
            text="Quick Demonstration Presets",
            font=Theme.FONT_BODY_BOLD,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(anchor="w", pady=(0, 6))

        presets_row = tk.Frame(right_card.body, bg=Theme.SURFACE)
        presets_row.pack(fill="x")
        for label, preset_cfg in (
            ("Balanced Hospital", SimulationConfig()),
            (
                "High Surge Stress",
                SimulationConfig(
                    simulation_duration=480,
                    arrival_rate=42,
                    avg_service_time=18,
                    avg_patience=30,
                    emergency_doctors=2,
                    opd_doctors=2,
                    nurses=2,
                    diagnostic_resources=1,
                    simulation_speed=40,
                ),
            ),
            (
                "Zero Patients Test",
                SimulationConfig(simulation_duration=180, arrival_rate=0, simulation_speed=30),
            ),
            (
                "No Resources Test",
                SimulationConfig(
                    simulation_duration=180,
                    arrival_rate=15,
                    avg_patience=25,
                    emergency_doctors=0,
                    opd_doctors=0,
                    nurses=0,
                    diagnostic_resources=0,
                    simulation_speed=30,
                ),
            ),
        ):
            btn = tk.Button(
                presets_row,
                text=label,
                font=Theme.FONT_SMALL,
                bg=Theme.BG,
                fg=Theme.NAVY,
                activebackground=Theme.CYAN_SOFT,
                relief="flat",
                padx=8,
                pady=5,
                cursor="hand2",
                command=lambda c=preset_cfg: self._apply_preset(c),
            )
            btn.pack(side="left", padx=(0, 6), pady=2)

        # Action Buttons Bar
        actions_card = CardFrame(wrap, padx=16, pady=12)
        actions_card.pack(fill="x", pady=(0, 12))
        ab = actions_card.body

        tk.Button(
            ab,
            text="Apply Settings & Reset Simulation",
            font=Theme.FONT_BODY_BOLD,
            bg=Theme.TEAL,
            fg=Theme.TEXT_ON_DARK,
            activebackground=Theme.TEAL_DARK,
            activeforeground=Theme.TEXT_ON_DARK,
            relief="flat",
            padx=16,
            pady=8,
            cursor="hand2",
            command=self._apply_clicked,
        ).pack(side="left", padx=(0, 10))

        tk.Button(
            ab,
            text="Restore Defaults",
            font=Theme.FONT_BODY,
            bg=Theme.BG,
            fg=Theme.TEXT_PRIMARY,
            activebackground=Theme.BORDER_LIGHT,
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
            command=self._restore_defaults,
        ).pack(side="left", padx=(0, 10))

        tk.Button(
            ab,
            text="Save Settings (JSON)...",
            font=Theme.FONT_BODY,
            bg=Theme.NAVY,
            fg=Theme.TEXT_ON_DARK,
            activebackground=Theme.NAVY_LIGHT,
            activeforeground=Theme.TEXT_ON_DARK,
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
            command=self._save_json,
        ).pack(side="right", padx=(10, 0))

        tk.Button(
            ab,
            text="Load Settings (JSON)...",
            font=Theme.FONT_BODY,
            bg=Theme.NAVY_LIGHT,
            fg=Theme.TEXT_ON_DARK,
            activebackground=Theme.NAVY,
            activeforeground=Theme.TEXT_ON_DARK,
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
            command=self._load_json,
        ).pack(side="right")

        # Simulation Assumptions Card
        assump_card = CardFrame(wrap, padx=16, pady=12)
        assump_card.pack(fill="x")
        tk.Label(
            assump_card.body,
            text="Queueing Model Assumptions",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(anchor="w", pady=(0, 6))
        assumptions_text = (
            "1. Poisson Arrival Process: Patient interarrival times follow an Exponential distribution with mean 60 / arrival_rate minutes.\n"
            "2. Service & Patience Distributions: Consultation/service times and patient patience thresholds follow Exponential distributions around configured means.\n"
            "3. Department Routing: Arrivals are routed probabilistically across Emergency (30%), OPD (45%), and Diagnostics (25%).\n"
            "4. Priority Scheduling with FIFO: Each department orders waiting patients strictly by triage rank (Critical > High > Medium > Low), using FIFO within equal rank.\n"
            "5. Non-Preemptive Service & Abandonment: Once treatment starts, it completes without interruption; waiting patients abandon only if patience expires before service begins."
        )
        tk.Label(
            assump_card.body,
            text=assumptions_text,
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_SECONDARY,
            bg=Theme.SURFACE,
            justify="left",
            anchor="w",
        ).pack(fill="x")

    def _build_fields(self, parent: tk.Widget, fields: list[tuple[str, str, str]]) -> None:
        for key, label, hint in fields:
            row = tk.Frame(parent, bg=Theme.SURFACE)
            row.pack(fill="x", pady=5)
            lbl_col = tk.Frame(row, bg=Theme.SURFACE)
            lbl_col.pack(side="left", fill="x", expand=True)
            tk.Label(
                lbl_col,
                text=label,
                font=Theme.FONT_BODY_BOLD,
                fg=Theme.TEXT_PRIMARY,
                bg=Theme.SURFACE,
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                lbl_col,
                text=hint,
                font=(Theme.FONT_FAMILY, 8),
                fg=Theme.TEXT_MUTED,
                bg=Theme.SURFACE,
                anchor="w",
            ).pack(fill="x")

            var = tk.StringVar()
            self._vars[key] = var
            entry = tk.Entry(
                row,
                textvariable=var,
                font=Theme.FONT_BODY,
                bg=Theme.SURFACE_ALT,
                fg=Theme.TEXT_PRIMARY,
                relief="solid",
                bd=1,
                width=12,
                justify="right",
            )
            entry.pack(side="right", padx=(12, 0), ipady=3)

    def set_form_from_config(self, cfg: SimulationConfig) -> None:
        self._vars["simulation_duration"].set(str(cfg.simulation_duration))
        self._vars["arrival_rate"].set(str(cfg.arrival_rate))
        self._vars["avg_service_time"].set(str(cfg.avg_service_time))
        self._vars["avg_patience"].set(str(cfg.avg_patience))
        self._vars["service_level_target"].set(str(cfg.service_level_target))
        self._vars["simulation_speed"].set(str(cfg.simulation_speed))
        self._vars["random_seed"].set("" if cfg.random_seed is None else str(cfg.random_seed))
        self._vars["emergency_doctors"].set(str(cfg.emergency_doctors))
        self._vars["opd_doctors"].set(str(cfg.opd_doctors))
        self._vars["nurses"].set(str(cfg.nurses))
        self._vars["diagnostic_resources"].set(str(cfg.diagnostic_resources))

    def _parse_and_validate(self) -> SimulationConfig | None:
        errors: list[str] = []

        def parse_float(key: str, label: str) -> float | None:
            raw = self._vars[key].get().strip()
            try:
                return float(raw)
            except ValueError:
                errors.append(f"{label} must be a valid number.")
                return None

        def parse_int(key: str, label: str) -> int | None:
            raw = self._vars[key].get().strip()
            try:
                val = int(raw)
                if str(val) != raw and float(raw) != val:
                    raise ValueError
                return val
            except ValueError:
                errors.append(f"{label} must be a whole integer.")
                return None

        dur = parse_float("simulation_duration", "Simulation Duration")
        arr = parse_float("arrival_rate", "Average Arrival Rate")
        svc = parse_float("avg_service_time", "Average Service Time")
        pat = parse_float("avg_patience", "Average Patient Patience")
        sl = parse_float("service_level_target", "Service-Level Target")
        spd = parse_float("simulation_speed", "Simulation Speed")

        ed = parse_int("emergency_doctors", "Emergency Doctors")
        opd = parse_int("opd_doctors", "OPD Doctors")
        nur = parse_int("nurses", "Nurses")
        diag = parse_int("diagnostic_resources", "Diagnostic Resources")

        seed_raw = self._vars["random_seed"].get().strip()
        seed: int | None = None
        if seed_raw:
            try:
                seed = int(seed_raw)
            except ValueError:
                errors.append("Random Seed must be an integer (or left blank).")

        if errors:
            self._show_feedback("\n".join(errors), is_error=True)
            messagebox.showerror("Invalid Settings", "\n".join(errors))
            return None

        cfg = SimulationConfig(
            simulation_duration=dur,  # type: ignore[arg-type]
            arrival_rate=arr,  # type: ignore[arg-type]
            avg_service_time=svc,  # type: ignore[arg-type]
            avg_patience=pat,  # type: ignore[arg-type]
            emergency_doctors=ed,  # type: ignore[arg-type]
            opd_doctors=opd,  # type: ignore[arg-type]
            nurses=nur,  # type: ignore[arg-type]
            diagnostic_resources=diag,  # type: ignore[arg-type]
            service_level_target=sl,  # type: ignore[arg-type]
            simulation_speed=spd,  # type: ignore[arg-type]
            random_seed=seed,
        )
        cfg_errors = cfg.validate()
        if cfg_errors:
            self._show_feedback("\n".join(cfg_errors), is_error=True)
            messagebox.showerror("Validation Error", "\n".join(cfg_errors))
            return None

        return cfg

    def _show_feedback(self, msg: str, is_error: bool = False) -> None:
        self.feedback_label.configure(
            text=msg,
            fg=Theme.RED if is_error else Theme.GREEN,
            bg=Theme.RED_BG if is_error else Theme.GREEN_BG,
        )
        self.feedback_label.pack(fill="x", pady=(0, 12), before=self.form_grid)

    def _apply_clicked(self) -> None:
        cfg = self._parse_and_validate()
        if cfg is not None:
            self.on_apply_config(cfg)
            self._show_feedback("Settings validated and applied. Simulation reset with new parameters.", is_error=False)

    def _apply_preset(self, cfg: SimulationConfig) -> None:
        self.set_form_from_config(cfg)
        self.on_apply_config(cfg)
        self._show_feedback("Preset loaded and applied. Press Start Simulation to run.", is_error=False)

    def _restore_defaults(self) -> None:
        defaults = SimulationConfig()
        self.set_form_from_config(defaults)
        self.on_apply_config(defaults)
        self._show_feedback("Default hospital settings restored.", is_error=False)

    def _save_json(self) -> None:
        cfg = self._parse_and_validate()
        if cfg is None:
            return
        filepath = filedialog.asksaveasfilename(
            title="Save Simulation Settings",
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")],
            initialfile="hospital_simulation_settings.json",
        )
        if not filepath:
            return
        try:
            save_settings_to_json(cfg, filepath)
            self._show_feedback(f"Settings saved to {filepath}", is_error=False)
            messagebox.showinfo("Settings Saved", f"Configuration successfully saved to:\n{filepath}")
        except Exception as exc:
            self._show_feedback(f"Save failed: {exc}", is_error=True)
            messagebox.showerror("Save Error", f"Could not save settings:\n{exc}")

    def _load_json(self) -> None:
        filepath = filedialog.askopenfilename(
            title="Load Simulation Settings",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")],
        )
        if not filepath:
            return
        try:
            cfg = load_settings_from_json(filepath)
            self.set_form_from_config(cfg)
            self.on_apply_config(cfg)
            self._show_feedback(f"Loaded settings from {filepath}", is_error=False)
            messagebox.showinfo("Settings Loaded", f"Configuration loaded and applied from:\n{filepath}")
        except Exception as exc:
            self._show_feedback(f"Load failed: {exc}", is_error=True)
            messagebox.showerror("Load Error", f"Could not load settings file:\n{exc}")
