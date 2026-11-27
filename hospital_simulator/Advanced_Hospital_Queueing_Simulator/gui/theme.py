"""Modern healthcare design system, color palette, ttk styles, and Canvas vector icons."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Optional


class Theme:
    """Consistent healthcare UI palette and typography constants."""

    # Core healthcare colors
    NAVY = "#0F2942"
    NAVY_DARK = "#091B2C"
    NAVY_LIGHT = "#1E3A5F"
    TEAL = "#0D9488"
    TEAL_DARK = "#0F766E"
    TEAL_SOFT = "#CCFBF1"
    CYAN = "#38BDF8"
    CYAN_SOFT = "#E0F2FE"

    BG = "#F1F5F9"
    SURFACE = "#FFFFFF"
    SURFACE_ALT = "#F8FAFC"
    BORDER = "#CBD5E1"
    BORDER_LIGHT = "#E2E8F0"

    TEXT_PRIMARY = "#0F172A"
    TEXT_SECONDARY = "#475569"
    TEXT_MUTED = "#64748B"
    TEXT_ON_DARK = "#F8FAFC"

    # Status semantic colors
    GREEN = "#16A34A"
    GREEN_BG = "#DCFCE7"
    ORANGE = "#D97706"
    ORANGE_BG = "#FEF3C7"
    RED = "#DC2626"
    RED_BG = "#FEE2E2"
    BLUE = "#0284C7"
    BLUE_BG = "#E0F2FE"
    GREY = "#64748B"
    GREY_BG = "#E2E8F0"

    # Triage colors
    TRIAGE_COLORS = {
        "Critical": ("#DC2626", "#FEE2E2"),
        "High": ("#EA580C", "#FFEDD5"),
        "Medium": ("#D97706", "#FEF3C7"),
        "Low": ("#0D9488", "#CCFBF1"),
    }

    STATUS_COLORS = {
        "Waiting": ("#B45309", "#FEF3C7"),
        "In Treatment": ("#0369A1", "#E0F2FE"),
        "Completed": ("#15803D", "#DCFCE7"),
        "Treated": ("#15803D", "#DCFCE7"),
        "Abandoned": ("#B91C1C", "#FEE2E2"),
        "Still Waiting": ("#B45309", "#FEF3C7"),
        "Idle": ("#475569", "#E2E8F0"),
        "Running": ("#15803D", "#DCFCE7"),
        "Paused": ("#B45309", "#FEF3C7"),
    }

    FONT_FAMILY = "Segoe UI"
    FONT_TITLE = (FONT_FAMILY, 16, "bold")
    FONT_PAGE_TITLE = (FONT_FAMILY, 15, "bold")
    FONT_SUBTITLE = (FONT_FAMILY, 10)
    FONT_CARD_TITLE = (FONT_FAMILY, 11, "bold")
    FONT_KPI_VALUE = (FONT_FAMILY, 22, "bold")
    FONT_KPI_TITLE = (FONT_FAMILY, 9, "bold")
    FONT_BODY = (FONT_FAMILY, 10)
    FONT_BODY_BOLD = (FONT_FAMILY, 10, "bold")
    FONT_SMALL = (FONT_FAMILY, 9)
    FONT_MONO = ("Consolas", 11, "bold")


def configure_ttk_styles(root: tk.Tk) -> None:
    """Configure professional ttk widget styles across the application."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        ".",
        background=Theme.BG,
        foreground=Theme.TEXT_PRIMARY,
        font=Theme.FONT_BODY,
    )
    style.configure("TFrame", background=Theme.BG)
    style.configure("Card.TFrame", background=Theme.SURFACE)

    # Treeview tables
    style.configure(
        "Hospital.Treeview",
        background=Theme.SURFACE,
        foreground=Theme.TEXT_PRIMARY,
        fieldbackground=Theme.SURFACE,
        rowheight=28,
        borderwidth=0,
        font=Theme.FONT_SMALL,
    )
    style.configure(
        "Hospital.Treeview.Heading",
        background=Theme.NAVY,
        foreground=Theme.TEXT_ON_DARK,
        relief="flat",
        font=(Theme.FONT_FAMILY, 9, "bold"),
        padding=(8, 6),
    )
    style.map(
        "Hospital.Treeview.Heading",
        background=[("active", Theme.NAVY_LIGHT)],
    )
    style.map(
        "Hospital.Treeview",
        background=[("selected", Theme.CYAN_SOFT)],
        foreground=[("selected", Theme.NAVY)],
    )

    # Progressbars
    style.configure(
        "Teal.Horizontal.TProgressbar",
        troughcolor=Theme.BORDER_LIGHT,
        background=Theme.TEAL,
        borderwidth=0,
        thickness=8,
    )
    style.configure(
        "Orange.Horizontal.TProgressbar",
        troughcolor=Theme.BORDER_LIGHT,
        background=Theme.ORANGE,
        borderwidth=0,
        thickness=8,
    )
    style.configure(
        "Red.Horizontal.TProgressbar",
        troughcolor=Theme.BORDER_LIGHT,
        background=Theme.RED,
        borderwidth=0,
        thickness=8,
    )
    style.configure(
        "Green.Horizontal.TProgressbar",
        troughcolor=Theme.BORDER_LIGHT,
        background=Theme.GREEN,
        borderwidth=0,
        thickness=8,
    )

    # Combobox
    style.configure(
        "Hospital.TCombobox",
        fieldbackground=Theme.SURFACE,
        background=Theme.SURFACE,
        foreground=Theme.TEXT_PRIMARY,
        padding=4,
    )


def draw_vector_icon(
    canvas: tk.Canvas,
    icon_type: str,
    fg: str,
    bg: str,
    size: int = 38,
) -> None:
    """Draw crisp vector-style medical and analytics icons on a Tkinter Canvas."""
    canvas.delete("all")
    canvas.configure(width=size, height=size, bg=bg, highlightthickness=0)
    pad = 4
    w = size

    if icon_type == "hospital_cross":
        # Rounded badge with medical cross
        canvas.create_oval(2, 2, w - 2, w - 2, fill=bg, outline=fg, width=2)
        t = w * 0.22
        m = w * 0.5
        canvas.create_rectangle(m - t / 2, pad + 4, m + t / 2, w - pad - 4, fill=fg, outline="")
        canvas.create_rectangle(pad + 4, m - t / 2, w - pad - 4, m + t / 2, fill=fg, outline="")
    elif icon_type == "patients":
        canvas.create_oval(2, 2, w - 2, w - 2, fill=bg, outline="")
        # Two stylized patient silhouettes
        canvas.create_oval(w * 0.28, w * 0.22, w * 0.50, w * 0.44, fill=fg, outline="")
        canvas.create_arc(
            w * 0.16, w * 0.46, w * 0.62, w * 0.86, start=0, extent=180, fill=fg, outline=""
        )
        canvas.create_oval(w * 0.54, w * 0.28, w * 0.72, w * 0.46, fill=fg, outline="")
        canvas.create_arc(
            w * 0.46, w * 0.48, w * 0.82, w * 0.84, start=0, extent=180, fill=fg, outline=""
        )
    elif icon_type == "treated":
        canvas.create_oval(3, 3, w - 3, w - 3, fill=bg, outline=fg, width=2)
        canvas.create_line(
            w * 0.28, w * 0.52, w * 0.45, w * 0.68, w * 0.73, w * 0.34,
            fill=fg, width=3, capstyle=tk.ROUND, joinstyle=tk.ROUND,
        )
    elif icon_type == "waiting":
        canvas.create_oval(3, 3, w - 3, w - 3, fill=bg, outline=fg, width=2)
        canvas.create_line(w * 0.5, w * 0.24, w * 0.5, w * 0.52, fill=fg, width=2.5, capstyle=tk.ROUND)
        canvas.create_line(w * 0.5, w * 0.52, w * 0.70, w * 0.62, fill=fg, width=2.5, capstyle=tk.ROUND)
    elif icon_type == "abandoned":
        canvas.create_oval(3, 3, w - 3, w - 3, fill=bg, outline=fg, width=2)
        canvas.create_line(w * 0.33, w * 0.33, w * 0.67, w * 0.67, fill=fg, width=2.5, capstyle=tk.ROUND)
        canvas.create_line(w * 0.67, w * 0.33, w * 0.33, w * 0.67, fill=fg, width=2.5, capstyle=tk.ROUND)
    elif icon_type == "clock":
        canvas.create_oval(3, 3, w - 3, w - 3, fill=bg, outline=fg, width=2)
        canvas.create_line(w * 0.5, w * 0.24, w * 0.5, w * 0.52, fill=fg, width=2.5, capstyle=tk.ROUND)
        canvas.create_line(w * 0.5, w * 0.52, w * 0.68, w * 0.52, fill=fg, width=2.5, capstyle=tk.ROUND)
    elif icon_type == "doctor":
        canvas.create_oval(3, 3, w - 3, w - 3, fill=bg, outline=fg, width=2)
        # Pulse / heartbeat ECG line
        canvas.create_line(
            w * 0.16, w * 0.54,
            w * 0.34, w * 0.54,
            w * 0.43, w * 0.30,
            w * 0.53, w * 0.72,
            w * 0.63, w * 0.44,
            w * 0.70, w * 0.54,
            w * 0.84, w * 0.54,
            fill=fg, width=2.2, capstyle=tk.ROUND, joinstyle=tk.ROUND,
        )
    elif icon_type == "diagnostic":
        canvas.create_oval(3, 3, w - 3, w - 3, fill=bg, outline=fg, width=2)
        canvas.create_rectangle(w * 0.28, w * 0.26, w * 0.72, w * 0.74, outline=fg, width=2)
        canvas.create_line(w * 0.35, w * 0.44, w * 0.65, w * 0.44, fill=fg, width=2)
        canvas.create_line(w * 0.35, w * 0.58, w * 0.58, w * 0.58, fill=fg, width=2)
    else:
        canvas.create_oval(3, 3, w - 3, w - 3, fill=bg, outline=fg, width=2)


class CardFrame(tk.Frame):
    """Clean white card container with subtle border and optional top accent strip."""

    def __init__(
        self,
        parent: tk.Widget,
        accent_color: Optional[str] = None,
        padx: int = 14,
        pady: int = 12,
        **kwargs,
    ) -> None:
        super().__init__(
            parent,
            bg=Theme.SURFACE,
            highlightbackground=Theme.BORDER_LIGHT,
            highlightthickness=1,
            bd=0,
            **kwargs,
        )
        if accent_color:
            strip = tk.Frame(self, bg=accent_color, height=3)
            strip.pack(fill="x", side="top")
        self.body = tk.Frame(self, bg=Theme.SURFACE, padx=padx, pady=pady)
        self.body.pack(fill="both", expand=True)


class ScrollableFrame(tk.Frame):
    """Responsive vertically scrollable container for dense analytics and settings pages."""

    def __init__(self, parent: tk.Widget, bg: str = Theme.BG) -> None:
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)

        self.inner_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)

    def _on_inner_configure(self, _event: tk.Event) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event: tk.Event) -> None:
        self.canvas.itemconfigure(self.inner_id, width=event.width)

    def _on_mousewheel(self, event: tk.Event) -> None:
        if event.delta:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _bind_mousewheel(self, _event: tk.Event) -> None:
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, _event: tk.Event) -> None:
        self.canvas.unbind_all("<MouseWheel>")
