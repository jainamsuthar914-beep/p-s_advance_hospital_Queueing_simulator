"""Live Patient Queue page with department/status filtering and status color indicators."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import List

from gui.theme import CardFrame, Theme
from simulation.engine import SimulationEngine
from simulation.patient import PatientStatus
from simulation.statistics import HospitalStatistics


class QueuePage(tk.Frame):
    """Displays the live hospital triage queue with department and status filtering."""

    MAX_VISIBLE_ROWS = 500

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=Theme.BG)
        self.dept_var = tk.StringVar(value="All")
        self.status_var = tk.StringVar(value="All")
        self.search_var = tk.StringVar(value="")
        self._last_engine: SimulationEngine | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        # Page header & status legend
        header = tk.Frame(self, bg=Theme.BG)
        header.pack(fill="x", pady=(0, 12))

        title_col = tk.Frame(header, bg=Theme.BG)
        title_col.pack(side="left")
        tk.Label(
            title_col,
            text="Patient Queue Monitor",
            font=Theme.FONT_PAGE_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.BG,
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Priority-based triage queue (Critical > High > Medium > Low, FIFO within priority)",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.BG,
        ).pack(anchor="w")

        # Status legend pills
        legend = tk.Frame(header, bg=Theme.BG)
        legend.pack(side="right", pady=4)
        for status_label, (fg, bg) in (
            ("Waiting", Theme.STATUS_COLORS["Waiting"]),
            ("In Treatment", Theme.STATUS_COLORS["In Treatment"]),
            ("Completed", Theme.STATUS_COLORS["Completed"]),
            ("Abandoned", Theme.STATUS_COLORS["Abandoned"]),
        ):
            pill = tk.Label(
                legend,
                text=f"  {status_label}  ",
                font=(Theme.FONT_FAMILY, 8, "bold"),
                fg=fg,
                bg=bg,
                padx=6,
                pady=3,
            )
            pill.pack(side="left", padx=4)

        # Filter card
        filter_card = CardFrame(self, padx=14, pady=10)
        filter_card.pack(fill="x", pady=(0, 12))
        fb = filter_card.body

        tk.Label(fb, text="Department:", font=Theme.FONT_BODY_BOLD, fg=Theme.TEXT_PRIMARY, bg=Theme.SURFACE).pack(
            side="left", padx=(0, 6)
        )
        dept_cb = ttk.Combobox(
            fb,
            textvariable=self.dept_var,
            values=("All", "Emergency", "OPD", "Diagnostics"),
            state="readonly",
            width=14,
            style="Hospital.TCombobox",
        )
        dept_cb.pack(side="left", padx=(0, 16))
        dept_cb.bind("<<ComboboxSelected>>", lambda _e: self._on_filter_change())

        tk.Label(fb, text="Status:", font=Theme.FONT_BODY_BOLD, fg=Theme.TEXT_PRIMARY, bg=Theme.SURFACE).pack(
            side="left", padx=(0, 6)
        )
        status_cb = ttk.Combobox(
            fb,
            textvariable=self.status_var,
            values=("All", "Waiting", "In Treatment", "Completed", "Abandoned"),
            state="readonly",
            width=14,
            style="Hospital.TCombobox",
        )
        status_cb.pack(side="left", padx=(0, 16))
        status_cb.bind("<<ComboboxSelected>>", lambda _e: self._on_filter_change())

        tk.Label(fb, text="Search ID:", font=Theme.FONT_BODY_BOLD, fg=Theme.TEXT_PRIMARY, bg=Theme.SURFACE).pack(
            side="left", padx=(0, 6)
        )
        search_entry = tk.Entry(
            fb,
            textvariable=self.search_var,
            font=Theme.FONT_BODY,
            bg=Theme.SURFACE_ALT,
            fg=Theme.TEXT_PRIMARY,
            relief="solid",
            bd=1,
            width=16,
        )
        search_entry.pack(side="left", padx=(0, 10))
        self.search_var.trace_add("write", lambda *_args: self._on_filter_change())

        clear_btn = tk.Button(
            fb,
            text="Clear Filters",
            font=Theme.FONT_SMALL,
            bg=Theme.BG,
            fg=Theme.NAVY,
            activebackground=Theme.BORDER_LIGHT,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._clear_filters,
        )
        clear_btn.pack(side="left")

        self.count_label = tk.Label(
            fb,
            text="Showing 0 patients",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.SURFACE,
        )
        self.count_label.pack(side="right")

        # Queue table card
        table_card = CardFrame(self, padx=10, pady=10)
        table_card.pack(fill="both", expand=True)
        tb = table_card.body

        columns = (
            "patient_id",
            "arrival_time",
            "department",
            "triage_level",
            "waiting_time",
            "assigned_resource",
            "status",
        )
        self.tree = ttk.Treeview(
            tb,
            columns=columns,
            show="headings",
            style="Hospital.Treeview",
            selectmode="browse",
        )

        headings = {
            "patient_id": ("Patient ID", 110, "center"),
            "arrival_time": ("Arrival Time", 110, "center"),
            "department": ("Department", 130, "center"),
            "triage_level": ("Triage Level", 115, "center"),
            "waiting_time": ("Waiting Time", 120, "center"),
            "assigned_resource": ("Assigned Resource", 150, "center"),
            "status": ("Patient Status", 130, "center"),
        }
        for col, (label, width, anchor) in headings.items():
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, minwidth=85, anchor=anchor)

        yscroll = ttk.Scrollbar(tb, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(tb, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        tb.grid_rowconfigure(0, weight=1)
        tb.grid_columnconfigure(0, weight=1)

        # Visual semantic status row tags
        self.tree.tag_configure("Waiting", background="#FFFBEB", foreground="#92400E")
        self.tree.tag_configure("In Treatment", background="#F0F9FF", foreground="#075985")
        self.tree.tag_configure("Completed", background="#F0FDF4", foreground="#166534")
        self.tree.tag_configure("Abandoned", background="#FEF2F2", foreground="#991B1B")

        self.empty_label = tk.Label(
            tb,
            text="No patients match the selected filter. Start the simulation to generate patient arrivals.",
            font=Theme.FONT_BODY,
            fg=Theme.TEXT_MUTED,
            bg=Theme.SURFACE,
            pady=18,
        )

    def _clear_filters(self) -> None:
        self.dept_var.set("All")
        self.status_var.set("All")
        self.search_var.set("")
        self._on_filter_change()

    def _on_filter_change(self) -> None:
        if self._last_engine is not None:
            self.refresh(self._last_engine, None)

    def refresh(self, engine: SimulationEngine, _stats: HospitalStatistics | None) -> None:
        """Update queue table rows from the current simulation state."""
        self._last_engine = engine
        dept_filter = self.dept_var.get()
        status_filter = self.status_var.get()
        search_q = self.search_var.get().strip().upper()
        now = engine.current_time

        filtered = []
        for p in engine.patients:
            if dept_filter != "All" and p.department.value != dept_filter:
                continue
            if status_filter != "All" and p.status.value != status_filter:
                continue
            if search_q and search_q not in p.patient_id.upper() and search_q not in p.name.upper():
                continue
            filtered.append(p)

        # Sort live queue nicely: Waiting first (by priority & FIFO), then In Treatment, then Completed/Abandoned (latest first)
        status_order = {
            PatientStatus.WAITING: 0,
            PatientStatus.IN_TREATMENT: 1,
            PatientStatus.COMPLETED: 2,
            PatientStatus.ABANDONED: 3,
        }
        filtered.sort(
            key=lambda p: (
                status_order[p.status],
                p.priority_rank if p.status == PatientStatus.WAITING else 0,
                p.arrival_seq if p.status in (PatientStatus.WAITING, PatientStatus.IN_TREATMENT) else -p.arrival_seq,
            )
        )

        total_matching = len(filtered)
        display_rows = filtered[: self.MAX_VISIBLE_ROWS]

        self.tree.delete(*self.tree.get_children())
        for p in display_rows:
            wait_str = f"{p.current_waiting_time(now):.1f} min"
            arr_str = f"{p.arrival_time:.1f} min"
            res_str = p.assigned_resource if p.assigned_resource else "Unassigned"
            status_badge = {
                PatientStatus.WAITING: "● Waiting",
                PatientStatus.IN_TREATMENT: "● In Treatment",
                PatientStatus.COMPLETED: "✓ Completed",
                PatientStatus.ABANDONED: "✕ Abandoned",
            }[p.status]
            self.tree.insert(
                "",
                "end",
                values=(
                    p.patient_id,
                    arr_str,
                    p.department.value,
                    p.triage_level.value,
                    wait_str,
                    res_str,
                    status_badge,
                ),
                tags=(p.status.value,),
            )

        if total_matching == 0:
            self.empty_label.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.empty_label.place_forget()

        if total_matching > self.MAX_VISIBLE_ROWS:
            self.count_label.configure(
                text=f"Showing top {self.MAX_VISIBLE_ROWS} of {total_matching} matching patients"
            )
        else:
            self.count_label.configure(
                text=f"Showing {total_matching} of {len(engine.patients)} total patients"
            )
