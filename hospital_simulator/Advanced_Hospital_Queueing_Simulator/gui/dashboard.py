"""Main executive hospital dashboard with KPI cards, flow summary, queues, and live charts."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, Dict

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from gui.theme import CardFrame, ScrollableFrame, Theme, draw_vector_icon
from simulation.engine import SimulationEngine
from simulation.patient import PatientStatus
from simulation.statistics import HospitalStatistics


class DashboardPage(ScrollableFrame):
    """Spacious executive dashboard showing KPIs, live queue, staff status, flow, and charts."""

    def __init__(self, parent: tk.Widget, on_navigate: Callable[[str], None]) -> None:
        super().__init__(parent, bg=Theme.BG)
        self.on_navigate = on_navigate
        self._kpi_widgets: Dict[str, Dict[str, tk.Label]] = {}
        self._dept_bars: Dict[str, Dict[str, tk.Widget]] = {}
        self._role_badges: Dict[str, tk.Label] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        container = tk.Frame(self.inner, bg=Theme.BG)
        container.pack(fill="both", expand=True, padx=2, pady=2)

        # KPI Cards (3x2 grid)
        kpi_grid = tk.Frame(container, bg=Theme.BG)
        kpi_grid.pack(fill="x", pady=(0, 14))
        for col in range(3):
            kpi_grid.grid_columnconfigure(col, weight=1, uniform="kpi_col")

        kpi_specs = [
            ("total", "TOTAL PATIENTS", "Arrivals generated in hospital", "patients", Theme.NAVY, Theme.CYAN_SOFT),
            ("treated", "PATIENTS TREATED", "0.0% treatment completion rate", "treated", Theme.GREEN, Theme.GREEN_BG),
            ("waiting", "PATIENTS WAITING", "Currently queued across depts", "waiting", Theme.ORANGE, Theme.ORANGE_BG),
            ("abandoned", "LEFT WITHOUT TREATMENT", "0.0% abandonment rate", "abandoned", Theme.RED, Theme.RED_BG),
            ("avg_wait", "AVERAGE WAITING TIME", "Median: 0.0 | P90: 0.0 min", "clock", Theme.TEAL, Theme.TEAL_SOFT),
            ("doc_util", "DOCTOR UTILIZATION", "Nurses: 0.0% | Diag: 0.0%", "doctor", Theme.BLUE, Theme.BLUE_BG),
        ]

        for idx, (key, title, desc, icon_name, accent, icon_bg) in enumerate(kpi_specs):
            r, c = divmod(idx, 3)
            card = CardFrame(kpi_grid, accent_color=accent, padx=14, pady=12)
            card.grid(
                row=r,
                column=c,
                sticky="nsew",
                padx=(0 if c == 0 else 6, 6 if c < 2 else 0),
                pady=(0 if r == 0 else 6, 6 if r == 0 else 0),
            )
            top = tk.Frame(card.body, bg=Theme.SURFACE)
            top.pack(fill="x")

            text_col = tk.Frame(top, bg=Theme.SURFACE)
            text_col.pack(side="left", fill="x", expand=True)
            tk.Label(
                text_col,
                text=title,
                font=Theme.FONT_KPI_TITLE,
                fg=Theme.TEXT_MUTED,
                bg=Theme.SURFACE,
                anchor="w",
            ).pack(fill="x")
            val_lbl = tk.Label(
                text_col,
                text="0",
                font=Theme.FONT_KPI_VALUE,
                fg=Theme.TEXT_PRIMARY,
                bg=Theme.SURFACE,
                anchor="w",
            )
            val_lbl.pack(fill="x", pady=(2, 2))
            desc_lbl = tk.Label(
                text_col,
                text=desc,
                font=Theme.FONT_SMALL,
                fg=Theme.TEXT_SECONDARY,
                bg=Theme.SURFACE,
                anchor="w",
            )
            desc_lbl.pack(fill="x")

            icon_canvas = tk.Canvas(top, bg=Theme.SURFACE, highlightthickness=0)
            icon_canvas.pack(side="right", anchor="n", padx=(8, 0))
            draw_vector_icon(icon_canvas, icon_name, accent, icon_bg, size=42)

            self._kpi_widgets[key] = {"value": val_lbl, "desc": desc_lbl}

        # Main 2-column content area
        main_grid = tk.Frame(container, bg=Theme.BG)
        main_grid.pack(fill="both", expand=True)
        main_grid.grid_columnconfigure(0, weight=11, uniform="dash_main")
        main_grid.grid_columnconfigure(1, weight=10, uniform="dash_main")

        left_col = tk.Frame(main_grid, bg=Theme.BG)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        right_col = tk.Frame(main_grid, bg=Theme.BG)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

        # --- Left Top: Live Patient Queue Preview ---
        q_card = CardFrame(left_col, padx=14, pady=12)
        q_card.pack(fill="x", pady=(0, 12))
        qh = tk.Frame(q_card.body, bg=Theme.SURFACE)
        qh.pack(fill="x", pady=(0, 8))
        tk.Label(
            qh,
            text="Live Priority Patient Queue",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(side="left")
        tk.Button(
            qh,
            text="View Full Queue ->",
            font=(Theme.FONT_FAMILY, 9, "bold"),
            fg=Theme.TEAL,
            bg=Theme.SURFACE,
            activebackground=Theme.SURFACE_ALT,
            bd=0,
            cursor="hand2",
            command=lambda: self.on_navigate("queue"),
        ).pack(side="right")

        cols = ("id", "dept", "triage", "wait", "resource", "status")
        self.live_tree = ttk.Treeview(
            q_card.body, columns=cols, show="headings", height=7, style="Hospital.Treeview"
        )
        for c, lbl, w in (
            ("id", "Patient ID", 82),
            ("dept", "Department", 88),
            ("triage", "Triage", 76),
            ("wait", "Wait", 70),
            ("resource", "Resource", 95),
            ("status", "Status", 95),
        ):
            self.live_tree.heading(c, text=lbl)
            self.live_tree.column(c, width=w, anchor="center")
        self.live_tree.pack(fill="x")
        self.live_tree.tag_configure("Waiting", background="#FFFBEB", foreground="#92400E")
        self.live_tree.tag_configure("In Treatment", background="#F0F9FF", foreground="#075985")

        # --- Left Bottom: Patient Flow Summary Diagram ---
        flow_card = CardFrame(left_col, padx=14, pady=12)
        flow_card.pack(fill="x")
        fh = tk.Frame(flow_card.body, bg=Theme.SURFACE)
        fh.pack(fill="x", pady=(0, 8))
        tk.Label(
            fh,
            text="Patient Flow & Service-Level Summary",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(side="left")
        self.sl_badge = tk.Label(
            fh,
            text="Service Level: 0.0% (<= 30m)",
            font=(Theme.FONT_FAMILY, 8, "bold"),
            fg=Theme.TEAL_DARK,
            bg=Theme.TEAL_SOFT,
            padx=8,
            pady=3,
        )
        self.sl_badge.pack(side="right")

        self.flow_canvas = tk.Canvas(
            flow_card.body, height=138, bg=Theme.SURFACE_ALT, highlightthickness=1, highlightbackground=Theme.BORDER_LIGHT
        )
        self.flow_canvas.pack(fill="x", pady=(0, 6))
        self.flow_canvas.bind("<Configure>", lambda _e: self._draw_flow_diagram())
        self._flow_counts = (0, 0, 0, 0, 0)

        self.flow_footer = tk.Label(
            flow_card.body,
            text="Avg Service Time: 0.0 min  |  Avg Time in Hospital: 0.0 min  |  Avg Queue Length: 0.0",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_SECONDARY,
            bg=Theme.SURFACE,
        )
        self.flow_footer.pack(anchor="w")

        # --- Right Top: Department Status & Available Staff ---
        dept_card = CardFrame(right_col, padx=14, pady=12)
        dept_card.pack(fill="x", pady=(0, 12))
        dh = tk.Frame(dept_card.body, bg=Theme.SURFACE)
        dh.pack(fill="x", pady=(0, 8))
        tk.Label(
            dh,
            text="Department Status & Available Staff",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(side="left")
        tk.Button(
            dh,
            text="Manage ->",
            font=(Theme.FONT_FAMILY, 9, "bold"),
            fg=Theme.TEAL,
            bg=Theme.SURFACE,
            activebackground=Theme.SURFACE_ALT,
            bd=0,
            cursor="hand2",
            command=lambda: self.on_navigate("departments"),
        ).pack(side="right")

        # Staff availability pills row
        staff_row = tk.Frame(dept_card.body, bg=Theme.SURFACE)
        staff_row.pack(fill="x", pady=(0, 10))
        for col in range(3):
            staff_row.grid_columnconfigure(col, weight=1, uniform="staff_col")

        for col_idx, (rkey, rlabel, rbg, rfg) in enumerate(
            [
                ("Doctors", "Doctors Available", Theme.BLUE_BG, Theme.BLUE),
                ("Nurses", "Nurses Available", Theme.TEAL_SOFT, Theme.TEAL_DARK),
                ("Diagnostic", "Diagnostics Free", Theme.GREEN_BG, Theme.GREEN),
            ]
        ):
            box = tk.Frame(staff_row, bg=rbg, padx=8, pady=6)
            box.grid(row=0, column=col_idx, sticky="nsew", padx=(0 if col_idx == 0 else 4, 4 if col_idx < 2 else 0))
            tk.Label(box, text=rlabel, font=(Theme.FONT_FAMILY, 8, "bold"), fg=rfg, bg=rbg).pack(anchor="w")
            lbl = tk.Label(box, text="0 / 0", font=(Theme.FONT_FAMILY, 12, "bold"), fg=Theme.TEXT_PRIMARY, bg=rbg)
            lbl.pack(anchor="w")
            self._role_badges[rkey] = lbl

        for dkey, dname in (
            ("Emergency", "Emergency Dept"),
            ("OPD", "Outpatient (OPD)"),
            ("Diagnostics", "Diagnostics Dept"),
        ):
            row_f = tk.Frame(dept_card.body, bg=Theme.SURFACE)
            row_f.pack(fill="x", pady=4)
            top_line = tk.Frame(row_f, bg=Theme.SURFACE)
            top_line.pack(fill="x")
            tk.Label(top_line, text=dname, font=Theme.FONT_BODY_BOLD, fg=Theme.TEXT_PRIMARY, bg=Theme.SURFACE).pack(
                side="left"
            )
            info_lbl = tk.Label(
                top_line, text="Waiting: 0  |  Busy: 0/0  |  0.0%", font=Theme.FONT_SMALL, fg=Theme.TEXT_MUTED, bg=Theme.SURFACE
            )
            info_lbl.pack(side="right")
            pbar = ttk.Progressbar(
                row_f, style="Teal.Horizontal.TProgressbar", orient="horizontal", mode="determinate", maximum=100, value=0
            )
            pbar.pack(fill="x", pady=(2, 0))
            self._dept_bars[dkey] = {"info": info_lbl, "pbar": pbar}

        # --- Right Bottom: Live Embedded Mini-Charts ---
        charts_card = CardFrame(right_col, padx=10, pady=10)
        charts_card.pack(fill="both", expand=True)
        ch_head = tk.Frame(charts_card.body, bg=Theme.SURFACE)
        ch_head.pack(fill="x", pady=(0, 4))
        tk.Label(
            ch_head,
            text="Queue Length & Patient Outcomes",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(side="left")
        tk.Button(
            ch_head,
            text="Full Analytics ->",
            font=(Theme.FONT_FAMILY, 9, "bold"),
            fg=Theme.TEAL,
            bg=Theme.SURFACE,
            activebackground=Theme.SURFACE_ALT,
            bd=0,
            cursor="hand2",
            command=lambda: self.on_navigate("analytics"),
        ).pack(side="right")

        self.fig = Figure(figsize=(6.2, 2.75), dpi=95, facecolor=Theme.SURFACE)
        self.ax_queue = self.fig.add_subplot(121)
        self.ax_outcome = self.fig.add_subplot(122)
        self.fig.subplots_adjust(left=0.10, right=0.97, top=0.84, bottom=0.19, wspace=0.28)
        self.canvas_fig = FigureCanvasTkAgg(self.fig, master=charts_card.body)
        self.canvas_fig.get_tk_widget().pack(fill="both", expand=True)

    def _draw_flow_diagram(self) -> None:
        c = self.flow_canvas
        c.delete("all")
        w = max(c.winfo_width(), 460)
        h = max(c.winfo_height(), 132)
        arrived, waiting, in_tx, treated, abandoned = self._flow_counts

        nodes = [
            (0.11, f"Arrived\n{arrived}", Theme.NAVY, "#E2E8F0"),
            (0.36, f"Triage Queue\n{waiting}", Theme.ORANGE, Theme.ORANGE_BG),
            (0.62, f"In Treatment\n{in_tx}", Theme.BLUE, Theme.BLUE_BG),
            (0.88, f"Treated: {treated}\nLeft: {abandoned}", Theme.GREEN, Theme.GREEN_BG),
        ]
        cy = h * 0.50
        bw, bh = max(84, w * 0.19), 58

        coords = []
        for frac, text, border_c, fill_c in nodes:
            cx = w * frac
            x0, y0, x1, y1 = cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2
            c.create_rectangle(x0, y0, x1, y1, fill=fill_c, outline=border_c, width=2)
            c.create_text(cx, cy, text=text, font=(Theme.FONT_FAMILY, 9, "bold"), fill=Theme.TEXT_PRIMARY, justify="center")
            coords.append((x0, x1))

        # Arrows connecting boxes
        for i in range(len(coords) - 1):
            ax0 = coords[i][1] + 2
            ax1 = coords[i + 1][0] - 2
            c.create_line(ax0, cy, ax1, cy, arrow=tk.LAST, width=2, fill=Theme.TEAL_DARK)

    def refresh(self, engine: SimulationEngine, stats: HospitalStatistics, redraw_charts: bool = True) -> None:
        """Update KPI cards, live queue table, flow summary, department availability, and mini-charts."""
        # KPI Cards
        self._kpi_widgets["total"]["value"].configure(text=str(stats.total_arrived))
        self._kpi_widgets["total"]["desc"].configure(
            text=f"In treatment now: {stats.total_in_treatment}"
        )

        self._kpi_widgets["treated"]["value"].configure(text=str(stats.total_treated))
        self._kpi_widgets["treated"]["desc"].configure(
            text=f"{stats.completion_rate_pct:.1f}% completion rate"
        )

        self._kpi_widgets["waiting"]["value"].configure(text=str(stats.total_waiting))
        self._kpi_widgets["waiting"]["desc"].configure(
            text=f"Max queue: {stats.max_queue_length}  |  Avg: {stats.avg_queue_length:.1f}"
        )

        self._kpi_widgets["abandoned"]["value"].configure(text=str(stats.total_abandoned))
        self._kpi_widgets["abandoned"]["desc"].configure(
            text=f"{stats.abandonment_rate_pct:.1f}% abandonment rate"
        )

        self._kpi_widgets["avg_wait"]["value"].configure(text=f"{stats.avg_waiting_time:.1f} min")
        self._kpi_widgets["avg_wait"]["desc"].configure(
            text=f"Median: {stats.median_waiting_time:.1f} | P90: {stats.p90_waiting_time:.1f} min"
        )

        self._kpi_widgets["doc_util"]["value"].configure(text=f"{stats.doctor_utilization_pct:.1f}%")
        self._kpi_widgets["doc_util"]["desc"].configure(
            text=f"Nurses: {stats.nurse_utilization_pct:.1f}% | Diag: {stats.diagnostic_utilization_pct:.1f}%"
        )

        # Live priority queue preview (active Waiting + In Treatment, top 10)
        now = engine.current_time
        active = [
            p
            for p in engine.patients
            if p.status in (PatientStatus.WAITING, PatientStatus.IN_TREATMENT)
        ]
        active.sort(
            key=lambda p: (
                0 if p.status == PatientStatus.WAITING else 1,
                p.priority_rank,
                p.arrival_seq,
            )
        )
        self.live_tree.delete(*self.live_tree.get_children())
        for p in active[:12]:
            self.live_tree.insert(
                "",
                "end",
                values=(
                    p.patient_id,
                    p.department.value,
                    p.triage_level.value,
                    f"{p.current_waiting_time(now):.1f}m",
                    p.assigned_resource or "Queued",
                    p.status.value,
                ),
                tags=(p.status.value,),
            )

        # Patient flow summary
        self._flow_counts = (
            stats.total_arrived,
            stats.total_waiting,
            stats.total_in_treatment,
            stats.total_treated,
            stats.total_abandoned,
        )
        self._draw_flow_diagram()
        self.sl_badge.configure(
            text=f"Service Level: {stats.service_level_pct:.1f}% (<= {stats.service_level_target:.0f}m)"
        )
        self.flow_footer.configure(
            text=(
                f"Avg Service Time: {stats.avg_service_time:.1f} min  |  "
                f"Avg Time in Hospital: {stats.avg_time_in_hospital:.1f} min  |  "
                f"Avg Queue Length: {stats.avg_queue_length:.2f}"
            )
        )

        # Staff availability & department meters
        for role_key in ("Doctors", "Nurses", "Diagnostic"):
            rs = stats.by_resource_role[role_key]
            self._role_badges[role_key].configure(text=f"{rs.available_count} / {rs.count}")

        for dkey, widgets in self._dept_bars.items():
            ds = stats.by_department[dkey]
            widgets["info"].configure(
                text=f"Waiting: {ds.patients_waiting}  |  Busy: {ds.busy_resources}/{ds.total_resources}  |  {ds.utilization_pct:.1f}%"
            )
            widgets["pbar"].configure(value=ds.utilization_pct)
            if ds.utilization_pct >= 85.0:
                widgets["pbar"].configure(style="Red.Horizontal.TProgressbar")
            elif ds.utilization_pct >= 55.0:
                widgets["pbar"].configure(style="Orange.Horizontal.TProgressbar")
            else:
                widgets["pbar"].configure(style="Teal.Horizontal.TProgressbar")

        if redraw_charts:
            self._redraw_mini_charts(engine, stats)

    def _redraw_mini_charts(self, engine: SimulationEngine, stats: HospitalStatistics) -> None:
        # Chart 1: Queue Length Over Time
        ax1 = self.ax_queue
        ax1.clear()
        ax1.set_facecolor(Theme.SURFACE)
        times = [pt.time for pt in engine.timeline]
        q_lens = [pt.total_waiting for pt in engine.timeline]
        if len(times) >= 2:
            ax1.plot(times, q_lens, color=Theme.NAVY, linewidth=2.0)
            ax1.fill_between(times, q_lens, color=Theme.CYAN, alpha=0.22)
        else:
            ax1.text(
                0.5, 0.5, "Start simulation\nto plot queue",
                ha="center", va="center", transform=ax1.transAxes,
                fontsize=8.5, color=Theme.TEXT_MUTED,
            )
        ax1.set_title("Queue Length Over Time", fontsize=9.5, fontweight="bold", color=Theme.TEXT_PRIMARY)
        ax1.set_xlabel("Time (min)", fontsize=8, color=Theme.TEXT_SECONDARY)
        ax1.set_ylabel("Waiting", fontsize=8, color=Theme.TEXT_SECONDARY)
        ax1.tick_params(labelsize=7.5, colors=Theme.TEXT_MUTED)
        ax1.grid(True, linestyle="--", alpha=0.35)
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)

        # Chart 2: Patient Outcomes Donut
        ax2 = self.ax_outcome
        ax2.clear()
        counts = []
        labels = []
        colors = []
        for lbl, val, clr in (
            ("Treated", stats.total_treated, Theme.GREEN),
            ("Abandoned", stats.total_abandoned, Theme.RED),
            ("Waiting", stats.total_waiting, Theme.ORANGE),
            ("In Tx", stats.total_in_treatment, Theme.BLUE),
        ):
            if val > 0:
                labels.append(f"{lbl} ({val})")
                counts.append(val)
                colors.append(clr)

        if counts:
            ax2.pie(
                counts,
                labels=None,
                colors=colors,
                autopct="%1.0f%%",
                pctdistance=0.76,
                startangle=90,
                wedgeprops={"width": 0.44, "edgecolor": "white", "linewidth": 1.5},
                textprops={"fontsize": 7.5, "color": Theme.TEXT_PRIMARY, "fontweight": "bold"},
            )
            ax2.legend(
                labels,
                loc="lower center",
                bbox_to_anchor=(0.5, -0.18),
                ncol=2,
                fontsize=7,
                frameon=False,
            )
        else:
            ax2.text(
                0.5, 0.5, "No patient\noutcomes yet",
                ha="center", va="center", transform=ax2.transAxes,
                fontsize=8.5, color=Theme.TEXT_MUTED,
            )
            ax2.set_axis_off()
        ax2.set_title("Patient Outcomes", fontsize=9.5, fontweight="bold", color=Theme.TEXT_PRIMARY)

        self.canvas_fig.draw_idle()
