"""Animated background + UI helpers for CIBER."""

from __future__ import annotations

import math
import random
import tkinter as tk

from theme import BG, BG2, BORDER, BORDER_HI, C


class ParticleCanvas(tk.Canvas):
    """Floating particles + network nodes (HTML canvas port)."""

    def __init__(self, master, **kwargs):
        kwargs.setdefault("bg", BG)
        super().__init__(master, highlightthickness=0, **kwargs)
        self._running = False
        self._particles: list[dict] = []
        self._nodes: list[dict] = []
        self.bind("<Configure>", self._on_resize)

    def start(self):
        if self._running:
            return
        self._running = True
        self._init_objects()
        self._tick()

    def stop(self):
        self._running = False

    def _on_resize(self, _event=None):
        w = max(self.winfo_width(), 1)
        h = max(self.winfo_height(), 1)
        if not self._particles:
            self._init_objects(w, h)

    def _init_objects(self, w=None, h=None):
        w = w or max(self.winfo_width(), 900)
        h = h or max(self.winfo_height(), 600)
        self._particles = [
            {
                "x": random.random() * w,
                "y": random.random() * h,
                "vx": (random.random() - 0.5) * 0.3,
                "vy": -0.2 - random.random() * 0.4,
                "r": random.random() * 1.5 + 0.5,
                "o": random.random() * 0.5,
                "life": random.random(),
            }
            for _ in range(55)
        ]
        self._nodes = [
            {
                "x": random.random() * w,
                "y": random.random() * h,
                "vx": (random.random() - 0.5) * 0.15,
                "vy": (random.random() - 0.5) * 0.15,
                "r": random.random() * 2 + 1.5,
                "o": random.random() * 0.2 + 0.15,
            }
            for _ in range(16)
        ]

    def _tick(self):
        if not self._running:
            return
        w = max(self.winfo_width(), 1)
        h = max(self.winfo_height(), 1)
        self.delete("all")

        # connections
        for i, a in enumerate(self._nodes):
            for b in self._nodes[i + 1 :]:
                dx, dy = a["x"] - b["x"], a["y"] - b["y"]
                dist = math.hypot(dx, dy)
                if dist < 200:
                    alpha = (1 - dist / 200) * 0.06
                    c = f"#{int(0):02x}{int(240 * alpha * 4):02x}{int(255 * alpha * 4):02x}"
                    self.create_line(a["x"], a["y"], b["x"], b["y"], fill=c, width=1)

        for n in self._nodes:
            n["x"] += n["vx"]
            n["y"] += n["vy"]
            if n["x"] < 0 or n["x"] > w:
                n["vx"] *= -1
            if n["y"] < 0 or n["y"] > h:
                n["vy"] *= -1
            self.create_oval(
                n["x"] - n["r"], n["y"] - n["r"],
                n["x"] + n["r"], n["y"] + n["r"],
                fill=C, outline="",
                stipple="gray50" if n["o"] < 0.25 else "",
            )

        for p in self._particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["life"] += 0.004
            if p["life"] > 1:
                p["life"] = 0
                p["x"] = random.random() * w
                p["y"] = h + 10
            alpha = math.sin(p["life"] * math.pi) * p["o"]
            if alpha > 0.05:
                self.create_oval(
                    p["x"] - p["r"], p["y"] - p["r"],
                    p["x"] + p["r"], p["y"] + p["r"],
                    fill=C, outline="",
                )

        self.after(33, self._tick)


class DiamondWidget(tk.Canvas):
    """Pulsing cyan diamond logo."""

    def __init__(self, master, size=22, **kwargs):
        super().__init__(
            master, width=size + 8, height=size + 8,
            highlightthickness=0, bg=kwargs.pop("bg", BG2), **kwargs,
        )
        self.size = size
        self._phase = 0
        self._animate()

    def _animate(self):
        self.delete("all")
        s = self.size
        cx, cy = s // 2 + 4, s // 2 + 4
        glow = 6 + int(4 * (1 + math.sin(self._phase)))
        pts = [cx, cy - s // 2, cx + s // 2, cy, cx, cy + s // 2, cx - s // 2, cy]
        self.create_polygon(pts, fill=C, outline=C)
        self._phase += 0.08
        self.after(80, self._animate)


def animate_slide_in(widget, start_offset=16, steps=8, step_ms=18):
    """Fade/slide message in by adjusting vertical padding."""
    try:
        widget.pack_info()
    except tk.TclError:
        return

    def step(i=0, offset=start_offset):
        if i >= steps:
            return
        # visual cue: brief brighter border on frames that support it
        if hasattr(widget, "configure") and i == 0:
            try:
                widget.configure(border_color=BORDER_HI)
            except Exception:
                pass
        if i == steps - 1:
            try:
                widget.configure(border_color=BORDER)
            except Exception:
                pass
        widget.after(step_ms, lambda: step(i + 1, max(0, offset - start_offset // steps)))

    step()
