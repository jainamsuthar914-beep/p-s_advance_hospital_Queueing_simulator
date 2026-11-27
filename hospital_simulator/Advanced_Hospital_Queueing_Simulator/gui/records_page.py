"""Patient Records & CSV Export page powered by Pandas."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List

from gui.theme import CardFrame, Theme
from simulation.engine import SimulationEngine
from simulation.patient import Patient
from simulation.statistics import HospitalStatistics
from utils.csv_export import export_patients_to_csv


class RecordsPage(tk.Frame):
    """Searchable, filterable patient record explorer with CSV export."""

    MAX_VISIBLE_ROWS = 600

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=Theme.BG)
        self.search_var = tk.StringVar(value="")
        self.dept_var = tk.StringVar(value="All")
        self.triage_var = tk.StringVar(value="All")
        self.outcome_var = tk.StringVar(value="All")
        self._last_engine: SimulationEngine | None = None
        self._filtered_patients: List[Patient] = []

        self._build_ui()

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg=Theme.BG)
        header.pack(fill="x", pady=(0, 12))

        title_col = tk.Frame(header, bg=Theme.BG)
        title_col.pack(side="left")
        tk.Label(
            title_col,
            text="Patient Records & Data Export",
            font=Theme.FONT_PAGE_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.BG,
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Inspect full simulated patient histories, filter by clinical criteria, and export to CSV",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.BG,
        ).pack(anchor="w")

        btn_box = tk.Frame(header, bg=Theme.BG)
        btn_box.pack(side="right")
        tk.Button(
            btn_box,
            text="Export Filtered (CSV)...",
            font=Theme.FONT_BODY,
            bg=Theme.NAVY,
            fg=Theme.TEXT_ON_DARK,
            activebackground=Theme.NAVY_LIGHT,
            activeforeground=Theme.TEXT_ON_DARK,
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            command=lambda: self._export_csv(filtered_only=True),
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            btn_box,
            text="Export All Records (CSV)...",
            font=Theme.FONT_BODY_BOLD,
            bg=Theme.TEAL,
            fg=Theme.TEXT_ON_DARK,
            activebackground=Theme.TEAL_DARK,
            activeforeground=Theme.TEXT_ON_DARK,
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            command=lambda: self._export_csv(filtered_only=False),
        ).pack(side="left")

        # Filter card
        filter_card = CardFrame(self, padx=14, pady=10)
        filter_card.pack(fill="x", pady=(0, 12))
        fb = filter_card.body

        tk.Label(fb, text="Patient ID:", font=Theme.FONT_BODY_BOLD, fg=Theme.TEXT_PRIMARY, bg=Theme.SURFACE).pack(
            side="left", padx=(0, 6)
        )
        tk.Entry(
            fb,
            textvariable=self.search_var,
            font=Theme.FONT_BODY,
            bg=Theme.SURFACE_ALT,
            fg=Theme.TEXT_PRIMARY,
            relief="solid",
            bd=1,
            width=14,
        ).pack(side="left", padx=(0, 12))
        self.search_var.trace_add("write", lambda *_args: self._apply_filters())

        for lbl, var, vals in (
            ("Department:", self.dept_var, ("All", "Emergency", "OPD", "Diagnostics")),
            ("Triage:", self.triage_var, ("All", "Critical", "High", "Medium", "Low")),
            ("Outcome:", self.outcome_var, ("All", "Treated", "Abandoned", "Still Waiting", "In Treatment")),
        ):
            tk.Label(fb, text=lbl, font=Theme.FONT_BODY_BOLD, fg=Theme.TEXT_PRIMARY, bg=Theme.SURFACE).pack(
                side="left", padx=(0, 4)
            )
            cb = ttk.Combobox(fb, textvariable=var, values=vals, state="readonly", width=13, style="Hospital.TCombobox")
            cb.pack(side="left", padx=(0, 12))
            cb.bind("<<ComboboxSelected>>", lambda _e: self._apply_filters())

        tk.Button(
            fb,
            text="Reset",
            font=Theme.FONT_SMALL,
            bg=Theme.BG,
            fg=Theme.NAVY,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._reset_filters,
        ).pack(side="left")

        self.count_label = tk.Label(
            fb,
            text="0 records",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.SURFACE,
        )
        self.count_label.pack(side="right")

        # Records table
        table_card = CardFrame(self, padx=10, pady=10)
        table_card.pack(fill="both", expand=True)
        tb = table_card.body

        cols = (
            "patient_id",
            "name",
            "department",
            "triage",
            "arrival",
            "start",
            "end",
            "wait",
            "service",
            "hospital_time",
            "outcome",
        )
        self.tree = ttk.Treeview(tb, columns=cols, show="headings", style="Hospital.Treeview")
        col_defs = {
            "patient_id": ("Patient ID", 95),
            "name": ("Identifier / Name", 130),
            "department": ("Department", 95),
            "triage": ("Triage", 80),
            "arrival": ("Arrival", 75),
            "start": ("Svc Start", 80),
            "end": ("Svc End", 80),
            "wait": ("Wait Time", 80),
            "service": ("Svc Time", 80),
            "hospital_time": ("Total Time", 85),
            "outcome": ("Outcome", 105),
        }
        for c, (label, width) in col_defs.items():
            self.tree.heading(c, text=label)
            self.tree.column(c, width=width, minwidth=65, anchor="center")

        yscroll = ttk.Scrollbar(tb, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(tb, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        tb.grid_rowconfigure(0, weight=1)
        tb.grid_columnconfigure(0, weight=1)

        self.tree.tag_configure("Treated", background="#F0FDF4", foreground="#166534")
        self.tree.tag_configure("Abandoned", background="#FEF2F2", foreground="#991B1B")
        self.tree.tag_configure("Still Waiting", background="#FFFBEB", foreground="#92400E")
        self.tree.tag_configure("In Treatment", background="#F0F9FF", foreground="#075985")

    def _reset_filters(self) -> None:
        self.search_var.set("")
        self.dept_var.set("All")
        self.triage_var.set("All")
        self.outcome_var.set("All")
        self._apply_filters()

    def _apply_filters(self) -> None:
        if self._last_engine is not None:
            self.refresh(self._last_engine, None)

    def refresh(self, engine: SimulationEngine, _stats: HospitalStatistics | None) -> None:
        self._last_engine = engine
        now = engine.current_time
        search_q = self.search_var.get().strip().upper()
        dept_f = self.dept_var.get()
        triage_f = self.triage_var.get()
        outcome_f = self.outcome_var.get()

        filtered: List[Patient] = []
        for p in engine.patients:
            if dept_f != "All" and p.department.value != dept_f:
                continue
            if triage_f != "All" and p.triage_level.value != triage_f:
                continue
            if outcome_f != "All" and p.outcome.value != outcome_f:
                continue
            if search_q and search_q not in p.patient_id.upper() and search_q not in p.name.upper():
                continue
            filtered.append(p)

        self._filtered_patients = filtered
        self.tree.delete(*self.tree.get_children())
        for p in filtered[: self.MAX_VISIBLE_ROWS]:
            self.tree.insert(
                "",
                "end",
                values=(
                    p.patient_id,
                    p.name,
                    p.department.value,
                    p.triage_level.value,
                    f"{p.arrival_time:.2f}",
                    f"{p.service_start_time:.2f}" if p.service_start_time is not None else "-",
                    f"{p.service_end_time:.2f}" if p.service_end_time is not None else "-",
                    f"{p.current_waiting_time(now):.2f}",
                    f"{p.current_service_time(now):.2f}",
                    f"{p.current_time_in_hospital(now):.2f}",
                    p.outcome.value,
                ),
                tags=(p.outcome.value,),
            )

        if len(filtered) > self.MAX_VISIBLE_ROWS:
            self.count_label.configure(
                text=f"Showing first {self.MAX_VISIBLE_ROWS} of {len(filtered)} matching records (CSV exports all)"
            )
        else:
            self.count_label.configure(
                text=f"Showing {len(filtered)} of {len(engine.patients)} records"
            )

    def _export_csv(self, filtered_only: bool = False) -> None:
        if self._last_engine is None:
            messagebox.showwarning("No Simulation", "Initialize or run a simulation before exporting.")
            return

        records = self._filtered_patients if filtered_only else self._last_engine.patients
        if not records:
            proceed = messagebox.askyesno(
                "No Patient Records",
                "There are currently 0 matching patient records. Export an empty CSV with column headers anyway?",
            )
            if not proceed:
                return

        filepath = filedialog.asksaveasfilename(
            title="Export Patient Records to CSV",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile="hospital_patient_records.csv",
        )
        if not filepath:
            return

        try:
            count = export_patients_to_csv(records, self._last_engine.current_time, filepath)
            messagebox.showinfo(
                "CSV Export Successful",
                f"Successfully exported {count} patient record(s) to:\n{filepath}",
            )
        except Exception as exc:
            messagebox.showerror(
                "CSV Export Error",
                f"Failed to export patient records:\n{exc}",
            )
