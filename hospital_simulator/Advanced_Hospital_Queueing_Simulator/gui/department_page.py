"""Department Management page showing live capacity, queues, utilization, and staff roster."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Dict

from gui.theme import CardFrame, Theme, draw_vector_icon
from simulation.engine import SimulationEngine
from simulation.patient import DepartmentName
from simulation.statistics import HospitalStatistics


class DepartmentPage(tk.Frame):
    """Displays status cards for Emergency, OPD, Diagnostics and individual resource roster."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=Theme.BG)
        self._dept_widgets: Dict[str, Dict[str, tk.Widget]] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        header = tk.Frame(self, bg=Theme.BG)
        header.pack(fill="x", pady=(0, 12))
        tk.Label(
            header,
            text="Department & Resource Management",
            font=Theme.FONT_PAGE_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.BG,
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Real-time status of Emergency, Outpatient (OPD), and Diagnostic departments and staff pools",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.BG,
        ).pack(anchor="w")

        # 3-column department cards
        cards_row = tk.Frame(self, bg=Theme.BG)
        cards_row.pack(fill="x", pady=(0, 14))
        for col in range(3):
            cards_row.grid_columnconfigure(col, weight=1, uniform="dept_col")

        dept_meta = [
            (
                DepartmentName.EMERGENCY.value,
                "Emergency Department",
                "Emergency Doctors & Nurses",
                "hospital_cross",
                Theme.RED,
                Theme.RED_BG,
            ),
            (
                DepartmentName.OPD.value,
                "Outpatient Department (OPD)",
                "Outpatient Consultation Doctors",
                "doctor",
                Theme.BLUE,
                Theme.BLUE_BG,
            ),
            (
                DepartmentName.DIAGNOSTICS.value,
                "Diagnostic Department",
                "Imaging, Lab & Diagnostic Units",
                "diagnostic",
                Theme.TEAL,
                Theme.TEAL_SOFT,
            ),
        ]

        for idx, (key, title, subtitle, icon_name, accent, icon_bg) in enumerate(dept_meta):
            card = CardFrame(cards_row, accent_color=accent, padx=16, pady=14)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 8 if idx < 2 else 0))
            body = card.body

            top = tk.Frame(body, bg=Theme.SURFACE)
            top.pack(fill="x", pady=(0, 10))

            icon_canvas = tk.Canvas(top, bg=Theme.SURFACE, highlightthickness=0)
            icon_canvas.pack(side="left", padx=(0, 10))
            draw_vector_icon(icon_canvas, icon_name, accent, icon_bg, size=40)

            title_box = tk.Frame(top, bg=Theme.SURFACE)
            title_box.pack(side="left", fill="x", expand=True)
            tk.Label(
                title_box,
                text=title,
                font=Theme.FONT_CARD_TITLE,
                fg=Theme.TEXT_PRIMARY,
                bg=Theme.SURFACE,
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                title_box,
                text=subtitle,
                font=Theme.FONT_SMALL,
                fg=Theme.TEXT_MUTED,
                bg=Theme.SURFACE,
                anchor="w",
            ).pack(fill="x")

            status_pill = tk.Label(
                top,
                text="Idle",
                font=(Theme.FONT_FAMILY, 8, "bold"),
                fg=Theme.GREY,
                bg=Theme.GREY_BG,
                padx=8,
                pady=3,
            )
            status_pill.pack(side="right", anchor="n")

            sep = tk.Frame(body, bg=Theme.BORDER_LIGHT, height=1)
            sep.pack(fill="x", pady=(2, 10))

            metrics_grid = tk.Frame(body, bg=Theme.SURFACE)
            metrics_grid.pack(fill="x")
            metrics_grid.grid_columnconfigure(0, weight=1)
            metrics_grid.grid_columnconfigure(1, weight=1)

            labels = {}
            metric_defs = [
                ("total", "Total Resources", 0, 0),
                ("busy", "Busy Resources", 0, 1),
                ("available", "Available Resources", 1, 0),
                ("waiting", "Patients Waiting", 1, 1),
                ("avg_wait", "Avg Waiting Time", 2, 0),
                ("treated", "Patients Treated", 2, 1),
            ]
            for mkey, mtitle, r, c in metric_defs:
                cell = tk.Frame(metrics_grid, bg=Theme.SURFACE_ALT, padx=10, pady=7)
                cell.grid(row=r, column=c, sticky="nsew", padx=3, pady=3)
                tk.Label(
                    cell,
                    text=mtitle,
                    font=(Theme.FONT_FAMILY, 8),
                    fg=Theme.TEXT_MUTED,
                    bg=Theme.SURFACE_ALT,
                ).pack(anchor="w")
                val_lbl = tk.Label(
                    cell,
                    text="0",
                    font=(Theme.FONT_FAMILY, 13, "bold"),
                    fg=Theme.TEXT_PRIMARY,
                    bg=Theme.SURFACE_ALT,
                )
                val_lbl.pack(anchor="w")
                labels[mkey] = val_lbl

            # Utilization progress bar
            util_row = tk.Frame(body, bg=Theme.SURFACE)
            util_row.pack(fill="x", pady=(10, 2))
            tk.Label(
                util_row,
                text="Resource Utilization",
                font=Theme.FONT_SMALL,
                fg=Theme.TEXT_SECONDARY,
                bg=Theme.SURFACE,
            ).pack(side="left")
            util_val = tk.Label(
                util_row,
                text="0.0%",
                font=Theme.FONT_BODY_BOLD,
                fg=Theme.NAVY,
                bg=Theme.SURFACE,
            )
            util_val.pack(side="right")

            pbar = ttk.Progressbar(
                body,
                style="Teal.Horizontal.TProgressbar",
                orient="horizontal",
                mode="determinate",
                maximum=100,
                value=0,
            )
            pbar.pack(fill="x", pady=(2, 0))

            labels["status_pill"] = status_pill
            labels["util_val"] = util_val
            labels["pbar"] = pbar
            self._dept_widgets[key] = labels

        # Resource Roster Table
        roster_card = CardFrame(self, padx=12, pady=12)
        roster_card.pack(fill="both", expand=True)
        rb = roster_card.body

        r_head = tk.Frame(rb, bg=Theme.SURFACE)
        r_head.pack(fill="x", pady=(0, 8))
        tk.Label(
            r_head,
            text="Individual Resource Allocation & Activity",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(side="left")
        self.roster_summary = tk.Label(
            r_head,
            text="0 total resources",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.SURFACE,
        )
        self.roster_summary.pack(side="right")

        cols = ("resource_id", "role", "department", "status", "current_patient", "served", "busy_time", "util")
        self.roster_tree = ttk.Treeview(
            rb, columns=cols, show="headings", style="Hospital.Treeview", selectmode="browse"
        )
        col_cfg = {
            "resource_id": ("Resource ID", 120, "center"),
            "role": ("Role / Type", 150, "center"),
            "department": ("Department", 120, "center"),
            "status": ("Status", 110, "center"),
            "current_patient": ("Current Patient", 130, "center"),
            "served": ("Patients Served", 115, "center"),
            "busy_time": ("Busy Time", 110, "center"),
            "util": ("Utilization", 110, "center"),
        }
        for c, (label, width, anchor) in col_cfg.items():
            self.roster_tree.heading(c, text=label)
            self.roster_tree.column(c, width=width, minwidth=80, anchor=anchor)

        yscroll = ttk.Scrollbar(rb, orient="vertical", command=self.roster_tree.yview)
        self.roster_tree.configure(yscrollcommand=yscroll.set)
        self.roster_tree.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")

        self.roster_tree.tag_configure("Busy", background="#FEF3C7", foreground="#92400E")
        self.roster_tree.tag_configure("Available", background="#F0FDF4", foreground="#166534")

    def refresh(self, engine: SimulationEngine, stats: HospitalStatistics) -> None:
        """Update department cards and resource roster table."""
        elapsed = stats.elapsed_time

        for dept_key, widgets in self._dept_widgets.items():
            dstats = stats.by_department[dept_key]
            widgets["total"].configure(text=str(dstats.total_resources))
            widgets["busy"].configure(text=str(dstats.busy_resources))
            widgets["available"].configure(text=str(dstats.available_resources))
            widgets["waiting"].configure(text=str(dstats.patients_waiting))
            widgets["avg_wait"].configure(text=f"{dstats.avg_waiting_time:.1f} min")
            widgets["treated"].configure(text=str(dstats.patients_treated))
            widgets["util_val"].configure(text=f"{dstats.utilization_pct:.1f}%")
            widgets["pbar"].configure(value=dstats.utilization_pct)

            # Determine visual status pill and bar color
            if dstats.total_resources == 0:
                pill_text, fg, bg = "No Resources", Theme.GREY, Theme.GREY_BG
                pstyle = "Teal.Horizontal.TProgressbar"
            elif dstats.patients_waiting >= 5 or dstats.utilization_pct >= 85.0:
                pill_text, fg, bg = "High Load", Theme.RED, Theme.RED_BG
                pstyle = "Red.Horizontal.TProgressbar"
            elif dstats.patients_waiting > 0 or dstats.utilization_pct >= 50.0:
                pill_text, fg, bg = "Active / Busy", Theme.ORANGE, Theme.ORANGE_BG
                pstyle = "Orange.Horizontal.TProgressbar"
            else:
                pill_text, fg, bg = "Normal", Theme.GREEN, Theme.GREEN_BG
                pstyle = "Green.Horizontal.TProgressbar"

            widgets["status_pill"].configure(text=pill_text, fg=fg, bg=bg)
            widgets["pbar"].configure(style=pstyle)

        # Update resource roster
        self.roster_tree.delete(*self.roster_tree.get_children())
        busy_cnt = sum(1 for r in engine.all_resources if r.is_busy)
        self.roster_summary.configure(
            text=f"{len(engine.all_resources)} total resources  |  {busy_cnt} busy  |  {len(engine.all_resources) - busy_cnt} available"
        )
        for r in engine.all_resources:
            status_txt = "Busy" if r.is_busy else "Available"
            pat_txt = r.current_patient_id if r.current_patient_id else "-"
            util = min(100.0, (r.total_busy_time / elapsed * 100.0)) if elapsed > 0 else 0.0
            self.roster_tree.insert(
                "",
                "end",
                values=(
                    r.resource_id,
                    r.role.value,
                    r.department.value,
                    f"● {status_txt}",
                    pat_txt,
                    r.patients_served,
                    f"{r.total_busy_time:.1f} min",
                    f"{util:.1f}%",
                ),
                tags=(status_txt,),
            )
