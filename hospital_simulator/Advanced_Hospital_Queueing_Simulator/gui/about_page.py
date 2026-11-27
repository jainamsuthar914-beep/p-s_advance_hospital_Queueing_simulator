"""About Project page summarizing architecture, triage logic, formulas, and student info."""

from __future__ import annotations

import tkinter as tk

from gui.theme import CardFrame, ScrollableFrame, Theme


class AboutPage(ScrollableFrame):
    """Academic documentation & visual architecture overview inside the desktop app."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=Theme.BG)
        self._build_ui()

    def _build_ui(self) -> None:
        wrap = tk.Frame(self.inner, bg=Theme.BG)
        wrap.pack(fill="both", expand=True, padx=2, pady=2)

        header = tk.Frame(wrap, bg=Theme.BG)
        header.pack(fill="x", pady=(0, 12))
        tk.Label(
            header,
            text="About Advanced Hospital Queueing Simulator",
            font=Theme.FONT_PAGE_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.BG,
        ).pack(anchor="w")
        tk.Label(
            header,
            text="BTech Information Technology Python Mini-Project  |  Discrete-Event Healthcare Simulation",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.BG,
        ).pack(anchor="w")

        # Architecture diagram card
        arch_card = CardFrame(wrap, accent_color=Theme.NAVY, padx=16, pady=14)
        arch_card.pack(fill="x", pady=(0, 12))
        tk.Label(
            arch_card.body,
            text="System Architecture Overview",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(anchor="w", pady=(0, 8))

        self.arch_canvas = tk.Canvas(
            arch_card.body,
            height=135,
            bg=Theme.SURFACE_ALT,
            highlightthickness=1,
            highlightbackground=Theme.BORDER_LIGHT,
        )
        self.arch_canvas.pack(fill="x")
        self.arch_canvas.bind("<Configure>", lambda _e: self._draw_architecture())

        # Two-column explanation cards
        cols = tk.Frame(wrap, bg=Theme.BG)
        cols.pack(fill="x", pady=(0, 12))
        cols.grid_columnconfigure(0, weight=1, uniform="about_col")
        cols.grid_columnconfigure(1, weight=1, uniform="about_col")

        c1 = CardFrame(cols, accent_color=Theme.TEAL, padx=16, pady=14)
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        tk.Label(
            c1.body,
            text="Priority Triage & Queueing Logic",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(anchor="w", pady=(0, 8))
        triage_desc = (
            "Each department (Emergency, OPD, Diagnostics) maintains an independent min-heap priority queue ordered by (priority_rank, arrival_sequence):\n\n"
            "  1. Critical (Rank 1) - Immediate life-threatening priority\n"
            "  2. High     (Rank 2) - Urgent clinical attention\n"
            "  3. Medium   (Rank 3) - Standard clinical urgency\n"
            "  4. Low      (Rank 4) - Routine / non-urgent cases\n\n"
            "Within the same priority rank, strictly increasing arrival_sequence guarantees exact First-In, First-Out (FIFO) fairness. "
            "Each patient's waiting time is computed from exact arrival and service-start (or abandonment) timestamps."
        )
        tk.Label(
            c1.body, text=triage_desc, font=Theme.FONT_SMALL, fg=Theme.TEXT_SECONDARY, bg=Theme.SURFACE, justify="left", wraplength=440
        ).pack(anchor="w")

        c2 = CardFrame(cols, accent_color=Theme.BLUE, padx=16, pady=14)
        c2.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        tk.Label(
            c2.body,
            text="Key Queueing & Statistical Formulas",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(anchor="w", pady=(0, 8))
        formulas_desc = (
            "• Mean Interarrival Time = 60 / Arrival Rate (minutes)\n"
            "• Waiting Time (Treated) = Service Start Time - Arrival Time\n"
            "• Waiting Time (Abandoned) = Abandonment Time - Arrival Time\n"
            "• Time in Hospital = Service End Time - Arrival Time\n"
            "• Time-Avg Queue Length Lq = (1 / T) * Integral(Q(t) dt)\n"
            "• Resource Utilization (%) = Busy Time / (Count * T) * 100\n"
            "• Service Level (%) = (Started <= Target / Total Arrived) * 100\n"
            "• Completion Rate (%) = (Treated / Total Arrived) * 100"
        )
        tk.Label(
            c2.body, text=formulas_desc, font=Theme.FONT_SMALL, fg=Theme.TEXT_SECONDARY, bg=Theme.SURFACE, justify="left", wraplength=440
        ).pack(anchor="w")

        # Tech stack footer card
        tech_card = CardFrame(wrap, padx=16, pady=12)
        tech_card.pack(fill="x")
        tk.Label(
            tech_card.body,
            text="Technology Stack & Modular Design",
            font=Theme.FONT_CARD_TITLE,
            fg=Theme.TEXT_PRIMARY,
            bg=Theme.SURFACE,
        ).pack(anchor="w", pady=(0, 4))
        tk.Label(
            tech_card.body,
            text=(
                "Built in Python 3 using a clean MVC-style separation: simulation/ (pure heapq Discrete-Event Simulation, NumPy random variates, "
                "Pandas analytics), gui/ (Tkinter + ttk modern healthcare dashboard + embedded Matplotlib charts), and utils/ (JSON config & CSV export)."
            ),
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_SECONDARY,
            bg=Theme.SURFACE,
            justify="left",
            wraplength=920,
        ).pack(anchor="w")

    def _draw_architecture(self) -> None:
        c = self.arch_canvas
        c.delete("all")
        w = max(c.winfo_width(), 650)
        h = max(c.winfo_height(), 130)
        cy = h * 0.5

        boxes = [
            (0.13, "Poisson Arrivals\nExp(60 / rate)", Theme.NAVY, "#E2E8F0"),
            (0.37, "Department Routing\nED | OPD | Diag", Theme.BLUE, Theme.BLUE_BG),
            (0.62, "Priority Queue\nCritical > High > Med > Low\n+ Abandonment Check", Theme.ORANGE, Theme.ORANGE_BG),
            (0.87, "Resource Service\n& Statistics Engine\n(Pandas + Matplotlib)", Theme.TEAL, Theme.TEAL_SOFT),
        ]
        bw, bh = max(130, w * 0.19), 74
        edges = []
        for frac, text, border_c, fill_c in boxes:
            cx = w * frac
            x0, y0, x1, y1 = cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2
            c.create_rectangle(x0, y0, x1, y1, fill=fill_c, outline=border_c, width=2)
            c.create_text(cx, cy, text=text, font=(Theme.FONT_FAMILY, 9, "bold"), fill=Theme.TEXT_PRIMARY, justify="center")
            edges.append((x0, x1))

        for i in range(len(edges) - 1):
            c.create_line(edges[i][1] + 2, cy, edges[i + 1][0] - 2, cy, arrow=tk.LAST, width=2, fill=Theme.NAVY)
