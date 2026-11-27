"""Analytics & Statistical Reports page with 6 embedded Matplotlib visualizations."""

from __future__ import annotations

import tkinter as tk
from typing import Dict, List
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from gui.theme import CardFrame, ScrollableFrame, Theme
from simulation.engine import SimulationEngine
from simulation.statistics import HospitalStatistics


class AnalyticsPage(ScrollableFrame):
    """Displays complete queueing statistics and 6 synchronized Matplotlib charts."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=Theme.BG)
        self._stat_labels: Dict[str, tk.Label] = {}
        self._figures: Dict[str, Figure] = {}
        self._canvases: Dict[str, FigureCanvasTkAgg] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        wrap = tk.Frame(self.inner, bg=Theme.BG)
        wrap.pack(fill="both", expand=True, padx=2, pady=2)

        header = tk.Frame(wrap, bg=Theme.BG)
        header.pack(fill="x", pady=(0, 12))
        tk.Label(
            header,
            text="Queue Analytics & Performance Metrics",
            font=Theme.FONT_PAGE_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.BG,
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Live statistical breakdown and visualizations computed directly from discrete-event simulation data",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.BG,
        ).pack(anchor="w")

        # 4 Statistical Summary Cards
        stats_row = tk.Frame(wrap, bg=Theme.BG)
        stats_row.pack(fill="x", pady=(0, 14))
        for col in range(4):
            stats_row.grid_columnconfigure(col, weight=1, uniform="stat_col")

        groups = [
            (
                "Patient Outcomes",
                Theme.NAVY,
                [
                    ("arrived", "Total Arrived"),
                    ("treated", "Total Treated"),
                    ("abandoned", "Total Abandoned"),
                    ("waiting", "Remaining in Queue"),
                    ("in_tx", "In Treatment"),
                    ("comp_rate", "Completion Rate"),
                    ("aband_rate", "Abandonment Rate"),
                ],
            ),
            (
                "Waiting Time Stats",
                Theme.TEAL,
                [
                    ("wait_avg", "Average Wait"),
                    ("wait_med", "Median Wait"),
                    ("wait_min", "Minimum Wait"),
                    ("wait_max", "Maximum Wait"),
                    ("wait_std", "Std Deviation"),
                    ("wait_p90", "90th Percentile"),
                    ("wait_treated", "Avg Wait (Treated)"),
                ],
            ),
            (
                "Service & Queue Stats",
                Theme.BLUE,
                [
                    ("svc_avg", "Avg Service Time"),
                    ("svc_med", "Median Service Time"),
                    ("stay_avg", "Avg Time in Hospital"),
                    ("stay_max", "Max Time in Hospital"),
                    ("q_avg", "Avg Queue Length"),
                    ("q_max", "Max Queue Length"),
                    ("sys_avg", "Avg in System"),
                ],
            ),
            (
                "Resources & Service Level",
                Theme.ORANGE,
                [
                    ("u_doc", "Doctor Utilization"),
                    ("u_nurse", "Nurse Utilization"),
                    ("u_diag", "Diagnostic Utilization"),
                    ("u_all", "Overall Utilization"),
                    ("busy_t", "Total Busy Time"),
                    ("idle_t", "Total Idle Time"),
                    ("sl_pct", "Service Level Compliance"),
                ],
            ),
        ]

        for col_idx, (title, accent, items) in enumerate(groups):
            card = CardFrame(stats_row, accent_color=accent, padx=12, pady=10)
            card.grid(
                row=0,
                column=col_idx,
                sticky="nsew",
                padx=(0 if col_idx == 0 else 5, 5 if col_idx < 3 else 0),
            )
            tk.Label(
                card.body,
                text=title,
                font=Theme.FONT_CARD_TITLE,
                fg=Theme.TEXT_PRIMARY,
                bg=Theme.SURFACE,
                anchor="w",
            ).pack(fill="x", pady=(0, 6))

            for skey, slabel in items:
                r = tk.Frame(card.body, bg=Theme.SURFACE)
                r.pack(fill="x", pady=2)
                tk.Label(r, text=slabel, font=Theme.FONT_SMALL, fg=Theme.TEXT_SECONDARY, bg=Theme.SURFACE).pack(
                    side="left"
                )
                val = tk.Label(r, text="0", font=(Theme.FONT_FAMILY, 9, "bold"), fg=Theme.TEXT_PRIMARY, bg=Theme.SURFACE)
                val.pack(side="right")
                self._stat_labels[skey] = val

        # 6 Graphs in a 3x2 grid
        charts_grid = tk.Frame(wrap, bg=Theme.BG)
        charts_grid.pack(fill="both", expand=True)
        charts_grid.grid_columnconfigure(0, weight=1, uniform="chart_col")
        charts_grid.grid_columnconfigure(1, weight=1, uniform="chart_col")

        chart_defs = [
            ("outcomes", "Graph 1: Patient Outcomes", 0, 0),
            ("wait_hist", "Graph 2: Patient Waiting Time Distribution", 0, 1),
            ("queue_time", "Graph 3: Queue Length Over Simulation Time", 1, 0),
            ("dept_cmp", "Graph 4: Department Performance Comparison", 1, 1),
            ("res_util", "Graph 5: Resource Utilization by Role", 2, 0),
            ("arr_treat", "Graph 6: Patient Arrivals vs Treatments Over Time", 2, 1),
        ]

        for ckey, ctitle, row, col in chart_defs:
            card = CardFrame(charts_grid, padx=10, pady=10)
            card.grid(
                row=row,
                column=col,
                sticky="nsew",
                padx=(0 if col == 0 else 6, 6 if col == 0 else 0),
                pady=(0, 12),
            )
            tk.Label(
                card.body,
                text=ctitle,
                font=Theme.FONT_CARD_TITLE,
                fg=Theme.TEXT_PRIMARY,
                bg=Theme.SURFACE,
                anchor="w",
            ).pack(fill="x", pady=(0, 4))

            fig = Figure(figsize=(5.4, 3.2), dpi=95, facecolor=Theme.SURFACE)
            canvas = FigureCanvasTkAgg(fig, master=card.body)
            canvas.get_tk_widget().pack(fill="both", expand=True)
            self._figures[ckey] = fig
            self._canvases[ckey] = canvas

    def _empty_axis(self, fig: Figure, msg: str = "Run simulation to view chart") -> None:
        fig.clear()
        ax = fig.add_subplot(111)
        ax.set_facecolor(Theme.SURFACE_ALT)
        ax.text(0.5, 0.5, msg, ha="center", va="center", fontsize=10, color=Theme.TEXT_MUTED)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(Theme.BORDER_LIGHT)

    def refresh(self, engine: SimulationEngine, stats: HospitalStatistics, redraw_charts: bool = True) -> None:
        """Update all statistical numbers and redraw all 6 Matplotlib charts."""
        # Update metric readouts
        self._stat_labels["arrived"].configure(text=str(stats.total_arrived))
        self._stat_labels["treated"].configure(text=str(stats.total_treated))
        self._stat_labels["abandoned"].configure(text=str(stats.total_abandoned))
        self._stat_labels["waiting"].configure(text=str(stats.total_waiting))
        self._stat_labels["in_tx"].configure(text=str(stats.total_in_treatment))
        self._stat_labels["comp_rate"].configure(text=f"{stats.completion_rate_pct:.1f}%")
        self._stat_labels["aband_rate"].configure(text=f"{stats.abandonment_rate_pct:.1f}%")

        self._stat_labels["wait_avg"].configure(text=f"{stats.avg_waiting_time:.2f} min")
        self._stat_labels["wait_med"].configure(text=f"{stats.median_waiting_time:.2f} min")
        self._stat_labels["wait_min"].configure(text=f"{stats.min_waiting_time:.2f} min")
        self._stat_labels["wait_max"].configure(text=f"{stats.max_waiting_time:.2f} min")
        self._stat_labels["wait_std"].configure(text=f"{stats.std_waiting_time:.2f} min")
        self._stat_labels["wait_p90"].configure(text=f"{stats.p90_waiting_time:.2f} min")
        self._stat_labels["wait_treated"].configure(text=f"{stats.avg_waiting_time_treated:.2f} min")

        self._stat_labels["svc_avg"].configure(text=f"{stats.avg_service_time:.2f} min")
        self._stat_labels["svc_med"].configure(text=f"{stats.median_service_time:.2f} min")
        self._stat_labels["stay_avg"].configure(text=f"{stats.avg_time_in_hospital:.2f} min")
        self._stat_labels["stay_max"].configure(text=f"{stats.max_time_in_hospital:.2f} min")
        self._stat_labels["q_avg"].configure(text=f"{stats.avg_queue_length:.2f}")
        self._stat_labels["q_max"].configure(text=str(stats.max_queue_length))
        self._stat_labels["sys_avg"].configure(text=f"{stats.avg_patients_in_system:.2f}")

        self._stat_labels["u_doc"].configure(text=f"{stats.doctor_utilization_pct:.1f}%")
        self._stat_labels["u_nurse"].configure(text=f"{stats.nurse_utilization_pct:.1f}%")
        self._stat_labels["u_diag"].configure(text=f"{stats.diagnostic_utilization_pct:.1f}%")
        self._stat_labels["u_all"].configure(text=f"{stats.overall_utilization_pct:.1f}%")
        self._stat_labels["busy_t"].configure(text=f"{stats.total_busy_time:.1f} min")
        self._stat_labels["idle_t"].configure(text=f"{stats.total_idle_time:.1f} min")
        self._stat_labels["sl_pct"].configure(
            text=f"{stats.service_level_pct:.1f}% (<= {stats.service_level_target:.0f}m)"
        )

        if not redraw_charts:
            return

        self._draw_outcomes(stats)
        self._draw_waiting_hist(stats)
        self._draw_queue_over_time(engine)
        self._draw_department_comparison(stats)
        self._draw_resource_utilization(stats)
        self._draw_arrivals_vs_treated(engine)

        for canvas in self._canvases.values():
            canvas.draw_idle()

    def _draw_outcomes(self, stats: HospitalStatistics) -> None:
        fig = self._figures["outcomes"]
        slices: List[int] = []
        labels: List[str] = []
        colors: List[str] = []
        for name, count, color in (
            ("Treated", stats.total_treated, Theme.GREEN),
            ("Abandoned", stats.total_abandoned, Theme.RED),
            ("Still Waiting", stats.total_waiting, Theme.ORANGE),
            ("In Treatment", stats.total_in_treatment, Theme.BLUE),
        ):
            if count > 0:
                slices.append(count)
                labels.append(f"{name}: {count}")
                colors.append(color)

        if not slices:
            self._empty_axis(fig, "No patient arrivals recorded yet")
            return

        fig.clear()
        ax = fig.add_subplot(111)
        ax.pie(
            slices,
            colors=colors,
            autopct="%1.1f%%",
            pctdistance=0.76,
            startangle=90,
            wedgeprops={"width": 0.44, "edgecolor": "white", "linewidth": 1.8},
            textprops={"fontsize": 8.5, "fontweight": "bold", "color": Theme.TEXT_PRIMARY},
        )
        ax.text(
            0,
            0,
            f"Total\n{stats.total_arrived}",
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color=Theme.NAVY,
        )
        ax.legend(labels, loc="center left", bbox_to_anchor=(0.90, 0.5), frameon=False, fontsize=8.5)
        fig.subplots_adjust(left=0.04, right=0.68, top=0.92, bottom=0.08)

    def _draw_waiting_hist(self, stats: HospitalStatistics) -> None:
        fig = self._figures["wait_hist"]
        waits = stats.waiting_times_list
        if not waits:
            self._empty_axis(fig, "No waiting-time observations yet")
            return

        fig.clear()
        ax = fig.add_subplot(111)
        bins = min(20, max(5, int(np.sqrt(len(waits)))))
        ax.hist(waits, bins=bins, color=Theme.TEAL, edgecolor="white", alpha=0.88, label="Patients")
        ax.axvline(
            stats.avg_waiting_time,
            color=Theme.NAVY,
            linestyle="--",
            linewidth=1.8,
            label=f"Mean ({stats.avg_waiting_time:.1f}m)",
        )
        ax.axvline(
            stats.p90_waiting_time,
            color=Theme.ORANGE,
            linestyle=":",
            linewidth=1.8,
            label=f"P90 ({stats.p90_waiting_time:.1f}m)",
        )
        ax.set_xlabel("Waiting Time (minutes)", fontsize=8.5, color=Theme.TEXT_SECONDARY)
        ax.set_ylabel("Number of Patients", fontsize=8.5, color=Theme.TEXT_SECONDARY)
        ax.tick_params(labelsize=8, colors=Theme.TEXT_MUTED)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(fontsize=8, frameon=False)
        fig.subplots_adjust(left=0.12, right=0.96, top=0.92, bottom=0.17)

    def _draw_queue_over_time(self, engine: SimulationEngine) -> None:
        fig = self._figures["queue_time"]
        pts = engine.timeline
        if len(pts) < 2:
            self._empty_axis(fig, "Queue time-series updates once simulation progresses")
            return

        fig.clear()
        ax = fig.add_subplot(111)
        t = [p.time for p in pts]
        ax.plot(t, [p.total_waiting for p in pts], color=Theme.NAVY, linewidth=2.2, label="Total Queue")
        ax.plot(t, [p.emergency_waiting for p in pts], color=Theme.RED, linewidth=1.3, alpha=0.85, label="Emergency")
        ax.plot(t, [p.opd_waiting for p in pts], color=Theme.BLUE, linewidth=1.3, alpha=0.85, label="OPD")
        ax.plot(t, [p.diagnostics_waiting for p in pts], color=Theme.TEAL, linewidth=1.3, alpha=0.85, label="Diagnostics")
        ax.set_xlabel("Simulation Time (minutes)", fontsize=8.5, color=Theme.TEXT_SECONDARY)
        ax.set_ylabel("Patients Waiting", fontsize=8.5, color=Theme.TEXT_SECONDARY)
        ax.tick_params(labelsize=8, colors=Theme.TEXT_MUTED)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(fontsize=7.5, ncol=2, frameon=False)
        fig.subplots_adjust(left=0.12, right=0.96, top=0.92, bottom=0.17)

    def _draw_department_comparison(self, stats: HospitalStatistics) -> None:
        fig = self._figures["dept_cmp"]
        fig.clear()
        depts = ["Emergency", "OPD", "Diagnostics"]
        short = ["ED", "OPD", "Diag"]
        waits = [stats.by_department[d].avg_waiting_time for d in depts]
        treated = [stats.by_department[d].patients_treated for d in depts]
        utils = [stats.by_department[d].utilization_pct for d in depts]

        if stats.elapsed_time <= 0 and stats.total_arrived == 0:
            self._empty_axis(fig, "Run simulation to compare departments")
            return

        panels = [
            ("Avg Wait (min)", waits, Theme.ORANGE, "{:.1f}"),
            ("Patients Treated", treated, Theme.GREEN, "{:d}"),
            ("Utilization (%)", utils, Theme.TEAL, "{:.1f}%"),
        ]
        for idx, (ptitle, vals, color, fmt) in enumerate(panels, start=1):
            ax = fig.add_subplot(1, 3, idx)
            bars = ax.bar(short, vals, color=color, width=0.58, alpha=0.90)
            ax.set_title(ptitle, fontsize=8.5, fontweight="bold", color=Theme.TEXT_PRIMARY)
            ymax = max(vals) if vals else 1.0
            ax.set_ylim(0, max(ymax * 1.25, 1.0 if idx != 3 else 105.0))
            ax.tick_params(labelsize=7.5, colors=Theme.TEXT_MUTED)
            ax.grid(axis="y", linestyle="--", alpha=0.3)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            for bar, v in zip(bars, vals):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + ax.get_ylim()[1] * 0.02,
                    fmt.format(v),
                    ha="center",
                    va="bottom",
                    fontsize=7.2,
                    fontweight="bold",
                    color=Theme.TEXT_PRIMARY,
                )

        fig.subplots_adjust(left=0.07, right=0.98, top=0.86, bottom=0.14, wspace=0.32)

    def _draw_resource_utilization(self, stats: HospitalStatistics) -> None:
        fig = self._figures["res_util"]
        if stats.elapsed_time <= 0:
            self._empty_axis(fig, "Run simulation to view resource utilization")
            return

        fig.clear()
        ax = fig.add_subplot(111)
        roles = ["Doctors", "Nurses", "Diagnostic\nResources"]
        vals = [
            stats.doctor_utilization_pct,
            stats.nurse_utilization_pct,
            stats.diagnostic_utilization_pct,
        ]
        colors = [Theme.NAVY, Theme.TEAL, Theme.BLUE]
        bars = ax.bar(roles, vals, color=colors, width=0.46, alpha=0.92)
        ax.axhline(85.0, color=Theme.RED, linestyle="--", linewidth=1.2, label="85% High-Load Threshold")
        ax.set_ylim(0, 110)
        ax.set_ylabel("Utilization (%)", fontsize=8.5, color=Theme.TEXT_SECONDARY)
        ax.tick_params(labelsize=8.5, colors=Theme.TEXT_MUTED)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(fontsize=8, frameon=False, loc="upper right")

        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                v + 2.5,
                f"{v:.1f}%",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color=Theme.TEXT_PRIMARY,
            )

        fig.subplots_adjust(left=0.12, right=0.96, top=0.92, bottom=0.16)

    def _draw_arrivals_vs_treated(self, engine: SimulationEngine) -> None:
        fig = self._figures["arr_treat"]
        pts = engine.timeline
        if len(pts) < 2:
            self._empty_axis(fig, "Arrivals & treatments timeline updates during run")
            return

        fig.clear()
        ax = fig.add_subplot(111)
        t = [p.time for p in pts]
        ax.plot(t, [p.cumulative_arrivals for p in pts], color=Theme.NAVY, linewidth=2.0, label="Arrivals")
        ax.plot(t, [p.cumulative_treated for p in pts], color=Theme.GREEN, linewidth=2.0, label="Completed Treatments")
        ax.plot(t, [p.cumulative_abandoned for p in pts], color=Theme.RED, linewidth=1.6, linestyle="--", label="Abandoned")
        ax.set_xlabel("Simulation Time (minutes)", fontsize=8.5, color=Theme.TEXT_SECONDARY)
        ax.set_ylabel("Cumulative Patients", fontsize=8.5, color=Theme.TEXT_SECONDARY)
        ax.tick_params(labelsize=8, colors=Theme.TEXT_MUTED)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(fontsize=8, frameon=False)
        fig.subplots_adjust(left=0.12, right=0.96, top=0.92, bottom=0.17)
