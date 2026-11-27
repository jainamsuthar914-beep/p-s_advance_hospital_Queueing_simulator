"""Main Tkinter desktop application shell with sidebar navigation and safe after() simulation loop."""

from __future__ import annotations

from pathlib import Path
import time
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict

from gui.about_page import AboutPage
from gui.analytics_page import AnalyticsPage
from gui.dashboard import DashboardPage
from gui.department_page import DepartmentPage
from gui.queue_page import QueuePage
from gui.records_page import RecordsPage
from gui.settings_page import SettingsPage
from gui.theme import Theme, configure_ttk_styles, draw_vector_icon
from simulation.engine import SimulationConfig, SimulationEngine, SimulationState
from simulation.statistics import compute_statistics


class HospitalSimulatorApp(tk.Tk):
    """Main desktop GUI window for the Advanced Hospital Queueing Simulator."""

    TICK_INTERVAL_MS = 50
    CHART_REDRAW_INTERVAL_SEC = 0.45

    def __init__(self) -> None:
        super().__init__()
        self.title("Advanced Hospital Queueing Simulator")
        self.geometry("1380x840")
        self.minsize(1140, 700)
        self.configure(bg=Theme.BG)

        self._set_window_icon()
        configure_ttk_styles(self)

        self.config_obj = SimulationConfig()
        self.engine = SimulationEngine(self.config_obj)
        self._tick_job: str | None = None
        self._last_tick_wall: float = time.perf_counter()
        self._last_chart_redraw_wall: float = 0.0
        self._active_page: str = "dashboard"
        self._nav_buttons: Dict[str, tk.Button] = {}
        self._nav_indicators: Dict[str, tk.Frame] = {}

        self._build_shell()
        self._show_page("dashboard")
        self._refresh_all(redraw_charts=True)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _set_window_icon(self) -> None:
        icon_path = Path(__file__).resolve().parent.parent / "assets" / "icons" / "hospital_logo.png"
        if icon_path.exists():
            try:
                self._app_icon = tk.PhotoImage(file=str(icon_path))
                self.iconphoto(True, self._app_icon)
            except tk.TclError:
                pass

    def _build_shell(self) -> None:
        # Left Sidebar
        self.sidebar = tk.Frame(self, bg=Theme.NAVY, width=236)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Brand / Medical Logo Header
        brand = tk.Frame(self.sidebar, bg=Theme.NAVY_DARK, padx=16, pady=18)
        brand.pack(fill="x")
        logo_canvas = tk.Canvas(brand, bg=Theme.NAVY_DARK, highlightthickness=0)
        logo_canvas.pack(side="left", padx=(0, 10))
        draw_vector_icon(logo_canvas, "hospital_cross", Theme.CYAN, Theme.NAVY, size=42)

        brand_txt = tk.Frame(brand, bg=Theme.NAVY_DARK)
        brand_txt.pack(side="left", fill="x")
        tk.Label(
            brand_txt,
            text="MediQueue",
            font=(Theme.FONT_FAMILY, 13, "bold"),
            fg=Theme.TEXT_ON_DARK,
            bg=Theme.NAVY_DARK,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            brand_txt,
            text="Hospital Simulator",
            font=(Theme.FONT_FAMILY, 9),
            fg=Theme.CYAN,
            bg=Theme.NAVY_DARK,
            anchor="w",
        ).pack(fill="x")

        tk.Frame(self.sidebar, bg=Theme.NAVY_LIGHT, height=1).pack(fill="x", pady=(0, 10))

        nav_items = [
            ("dashboard", "  Dashboard"),
            ("queue", "  Patient Queue"),
            ("departments", "  Departments"),
            ("settings", "  Simulation Settings"),
            ("analytics", "  Analytics"),
            ("records", "  Patient Records"),
            ("about", "  About Project"),
        ]

        for key, label in nav_items:
            row = tk.Frame(self.sidebar, bg=Theme.NAVY)
            row.pack(fill="x", pady=2, padx=8)
            indicator = tk.Frame(row, bg=Theme.NAVY, width=4)
            indicator.pack(side="left", fill="y")

            btn = tk.Button(
                row,
                text=label,
                font=(Theme.FONT_FAMILY, 10, "bold"),
                fg="#CBD5E1",
                bg=Theme.NAVY,
                activebackground=Theme.NAVY_LIGHT,
                activeforeground=Theme.TEXT_ON_DARK,
                bd=0,
                anchor="w",
                padx=14,
                pady=10,
                cursor="hand2",
                command=lambda k=key: self._show_page(k),
            )
            btn.pack(side="left", fill="x", expand=True)
            self._nav_buttons[key] = btn
            self._nav_indicators[key] = indicator

        # Sidebar footer
        footer = tk.Frame(self.sidebar, bg=Theme.NAVY_DARK, padx=14, pady=12)
        footer.pack(side="bottom", fill="x")
        tk.Label(
            footer,
            text="Discrete-Event Engine",
            font=(Theme.FONT_FAMILY, 9, "bold"),
            fg=Theme.CYAN,
            bg=Theme.NAVY_DARK,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            footer,
            text="BTech IT Python Mini-Project",
            font=(Theme.FONT_FAMILY, 8),
            fg="#94A3B8",
            bg=Theme.NAVY_DARK,
            anchor="w",
        ).pack(fill="x")

        # Main Right Area (Top Bar + Active Page)
        right_area = tk.Frame(self, bg=Theme.BG)
        right_area.pack(side="left", fill="both", expand=True)

        # Top Navigation / Control Bar
        topbar = tk.Frame(
            right_area,
            bg=Theme.SURFACE,
            height=68,
            highlightbackground=Theme.BORDER_LIGHT,
            highlightthickness=1,
            padx=20,
            pady=10,
        )
        topbar.pack(fill="x", side="top")

        title_box = tk.Frame(topbar, bg=Theme.SURFACE)
        title_box.pack(side="left")
        tk.Label(
            title_box,
            text="Advanced Hospital Queueing Simulator",
            font=Theme.FONT_TITLE,
            fg=Theme.NAVY,
            bg=Theme.SURFACE,
        ).pack(anchor="w")
        self.subtitle_lbl = tk.Label(
            title_box,
            text="Real-time hospital triage & clinical capacity analytics",
            font=Theme.FONT_SMALL,
            fg=Theme.TEXT_MUTED,
            bg=Theme.SURFACE,
        )
        self.subtitle_lbl.pack(anchor="w")

        # Right side controls inside top bar
        controls = tk.Frame(topbar, bg=Theme.SURFACE)
        controls.pack(side="right")

        # Status badge & simulation clock
        clock_box = tk.Frame(controls, bg=Theme.SURFACE_ALT, padx=12, pady=4, highlightbackground=Theme.BORDER_LIGHT, highlightthickness=1)
        clock_box.pack(side="left", padx=(0, 12))

        clock_top = tk.Frame(clock_box, bg=Theme.SURFACE_ALT)
        clock_top.pack(fill="x")
        self.status_badge = tk.Label(
            clock_top,
            text="Idle",
            font=(Theme.FONT_FAMILY, 8, "bold"),
            fg=Theme.GREY,
            bg=Theme.GREY_BG,
            padx=7,
            pady=1,
        )
        self.status_badge.pack(side="left", padx=(0, 8))
        self.clock_label = tk.Label(
            clock_top,
            text="0.0 / 480.0 min",
            font=Theme.FONT_MONO,
            fg=Theme.NAVY,
            bg=Theme.SURFACE_ALT,
        )
        self.clock_label.pack(side="left")

        self.clock_bar = ttk.Progressbar(
            clock_box,
            style="Teal.Horizontal.TProgressbar",
            orient="horizontal",
            mode="determinate",
            maximum=100,
            value=0,
            length=190,
        )
        self.clock_bar.pack(fill="x", pady=(3, 0))

        # Speed quick selector
        tk.Label(controls, text="Speed:", font=Theme.FONT_SMALL, fg=Theme.TEXT_MUTED, bg=Theme.SURFACE).pack(
            side="left", padx=(0, 4)
        )
        self.speed_var = tk.StringVar(value=f"{int(self.config_obj.simulation_speed)}x")
        self.speed_cb = ttk.Combobox(
            controls,
            textvariable=self.speed_var,
            values=("1x", "5x", "15x", "30x", "60x", "120x"),
            state="readonly",
            width=6,
            style="Hospital.TCombobox",
        )
        self.speed_cb.pack(side="left", padx=(0, 10))
        self.speed_cb.bind("<<ComboboxSelected>>", self._on_speed_changed)

        # Action buttons
        self.start_btn = tk.Button(
            controls,
            text="Start Simulation",
            font=Theme.FONT_BODY_BOLD,
            bg=Theme.TEAL,
            fg=Theme.TEXT_ON_DARK,
            activebackground=Theme.TEAL_DARK,
            activeforeground=Theme.TEXT_ON_DARK,
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            command=self._start_or_resume,
        )
        self.start_btn.pack(side="left", padx=3)

        self.pause_btn = tk.Button(
            controls,
            text="Pause Simulation",
            font=Theme.FONT_BODY_BOLD,
            bg=Theme.ORANGE,
            fg=Theme.TEXT_ON_DARK,
            activebackground="#B45309",
            activeforeground=Theme.TEXT_ON_DARK,
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            command=self._pause_sim,
            state="disabled",
        )
        self.pause_btn.pack(side="left", padx=3)

        self.instant_btn = tk.Button(
            controls,
            text="Run Instant",
            font=Theme.FONT_BODY,
            bg=Theme.NAVY,
            fg=Theme.TEXT_ON_DARK,
            activebackground=Theme.NAVY_LIGHT,
            activeforeground=Theme.TEXT_ON_DARK,
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
            command=self._run_instant,
        )
        self.instant_btn.pack(side="left", padx=3)

        self.reset_btn = tk.Button(
            controls,
            text="Reset Simulation",
            font=Theme.FONT_BODY,
            bg=Theme.BG,
            fg=Theme.NAVY,
            activebackground=Theme.BORDER_LIGHT,
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2",
            command=self._reset_sim,
        )
        self.reset_btn.pack(side="left", padx=(3, 0))

        # Page container
        self.page_host = tk.Frame(right_area, bg=Theme.BG, padx=18, pady=16)
        self.page_host.pack(fill="both", expand=True)

        self.pages: Dict[str, tk.Frame] = {
            "dashboard": DashboardPage(self.page_host, on_navigate=self._show_page),
            "queue": QueuePage(self.page_host),
            "departments": DepartmentPage(self.page_host),
            "settings": SettingsPage(self.page_host, self.config_obj, on_apply_config=self._apply_new_config),
            "analytics": AnalyticsPage(self.page_host),
            "records": RecordsPage(self.page_host),
            "about": AboutPage(self.page_host),
        }

    def _show_page(self, key: str) -> None:
        self._active_page = key
        for name, frame in self.pages.items():
            if name == key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()

        for name, btn in self._nav_buttons.items():
            if name == key:
                btn.configure(bg=Theme.NAVY_LIGHT, fg=Theme.TEXT_ON_DARK)
                self._nav_indicators[name].configure(bg=Theme.CYAN)
            else:
                btn.configure(bg=Theme.NAVY, fg="#CBD5E1")
                self._nav_indicators[name].configure(bg=Theme.NAVY)

        self._refresh_active_page(redraw_charts=True)

    # ------------------------------------------------------------------
    # Simulation controls
    # ------------------------------------------------------------------
    def _on_speed_changed(self, _event: tk.Event) -> None:
        raw = self.speed_var.get().replace("x", "").strip()
        try:
            spd = float(raw)
            if spd > 0:
                self.config_obj.simulation_speed = spd
                self.engine.config.simulation_speed = spd
                self.pages["settings"].set_form_from_config(self.config_obj)
        except ValueError:
            pass

    def _start_or_resume(self) -> None:
        if self.engine.state == SimulationState.COMPLETED:
            return
        if self.engine.state == SimulationState.IDLE:
            self.engine.start()
        elif self.engine.state == SimulationState.PAUSED:
            self.engine.resume()
        self._last_tick_wall = time.perf_counter()
        self._update_top_controls()
        self._schedule_tick()

    def _pause_sim(self) -> None:
        self.engine.pause()
        self._cancel_tick()
        self._refresh_all(redraw_charts=True)

    def _reset_sim(self) -> None:
        self._cancel_tick()
        self.engine.reset(self.config_obj)
        self._refresh_all(redraw_charts=True)

    def _run_instant(self) -> None:
        self._cancel_tick()
        self.engine.run_until_end()
        self._refresh_all(redraw_charts=True)

    def _apply_new_config(self, new_cfg: SimulationConfig) -> None:
        self._cancel_tick()
        self.config_obj = new_cfg
        self.speed_var.set(f"{int(round(new_cfg.simulation_speed))}x")
        self.engine.reset(new_cfg)
        self._refresh_all(redraw_charts=True)

    def _schedule_tick(self) -> None:
        if self._tick_job is None and self.engine.state == SimulationState.RUNNING:
            self._tick_job = self.after(self.TICK_INTERVAL_MS, self._on_tick)

    def _cancel_tick(self) -> None:
        if self._tick_job is not None:
            try:
                self.after_cancel(self._tick_job)
            except tk.TclError:
                pass
            self._tick_job = None

    def _on_tick(self) -> None:
        self._tick_job = None
        if self.engine.state != SimulationState.RUNNING:
            return

        now_wall = time.perf_counter()
        dt_wall = min(0.25, max(0.01, now_wall - self._last_tick_wall))
        self._last_tick_wall = now_wall

        sim_dt = dt_wall * self.engine.config.simulation_speed
        self.engine.advance_to(self.engine.current_time + sim_dt)

        redraw = (now_wall - self._last_chart_redraw_wall) >= self.CHART_REDRAW_INTERVAL_SEC
        if self.engine.state == SimulationState.COMPLETED:
            redraw = True
        if redraw:
            self._last_chart_redraw_wall = now_wall

        self._refresh_all(redraw_charts=redraw)

        if self.engine.state == SimulationState.RUNNING:
            self._schedule_tick()

    def _update_top_controls(self) -> None:
        state = self.engine.state
        fg, bg = Theme.STATUS_COLORS.get(state.value, (Theme.TEAL_DARK, Theme.TEAL_SOFT))
        if state == SimulationState.COMPLETED:
            fg, bg = Theme.GREEN, Theme.GREEN_BG
        self.status_badge.configure(text=state.value, fg=fg, bg=bg)

        dur = self.engine.config.simulation_duration
        cur = self.engine.current_time
        pct = min(100.0, (cur / dur * 100.0)) if dur > 0 else 0.0
        self.clock_label.configure(text=f"{cur:5.1f} / {dur:.1f} min")
        self.clock_bar.configure(value=pct)

        if state == SimulationState.IDLE:
            self.start_btn.configure(text="Start Simulation", state="normal", bg=Theme.TEAL)
            self.pause_btn.configure(state="disabled")
            self.instant_btn.configure(state="normal")
        elif state == SimulationState.RUNNING:
            self.start_btn.configure(text="Running...", state="disabled", bg=Theme.GREY)
            self.pause_btn.configure(state="normal")
            self.instant_btn.configure(state="normal")
        elif state == SimulationState.PAUSED:
            self.start_btn.configure(text="Resume Simulation", state="normal", bg=Theme.TEAL)
            self.pause_btn.configure(state="disabled")
            self.instant_btn.configure(state="normal")
        elif state == SimulationState.COMPLETED:
            self.start_btn.configure(text="Completed", state="disabled", bg=Theme.GREY)
            self.pause_btn.configure(state="disabled")
            self.instant_btn.configure(state="disabled")

    def _refresh_active_page(self, redraw_charts: bool = True) -> None:
        stats = compute_statistics(self.engine)
        page = self.pages[self._active_page]
        if self._active_page in ("dashboard", "analytics"):
            page.refresh(self.engine, stats, redraw_charts=redraw_charts)  # type: ignore[call-arg]
        elif self._active_page in ("queue", "departments", "records"):
            page.refresh(self.engine, stats)  # type: ignore[call-arg]

    def _refresh_all(self, redraw_charts: bool = True) -> None:
        self._update_top_controls()
        self._refresh_active_page(redraw_charts=redraw_charts)

    def _on_close(self) -> None:
        self._cancel_tick()
        try:
            self.update_idletasks()
        except tk.TclError:
            pass
        self.destroy()
