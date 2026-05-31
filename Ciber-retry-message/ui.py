"""CIBER desktop UI — cyber style with animations."""

from __future__ import annotations

import os
import threading
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from config import load_config
from desktop import DesktopServices
from engine import CiberEngine, CommandResult
from theme import BG, BG2, BG3, BG4, BORDER, C, C2, C3, DANGER, MUTED, QUICK_CHIPS, SIDEBAR_W, SUCCESS, TEXT, TITLEBAR_H, WARN
from ui_effects import DiamondWidget, ParticleCanvas, animate_slide_in

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class CiberApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.geometry("1220x760")
        self.minsize(980, 620)
        self.overrideredirect(True)
        self.configure(fg_color=BG)

        self.engine = CiberEngine(on_status=self._set_status)
        self._listening = False
        self._app_buttons: list[tuple[str, ctk.CTkButton]] = []
        self._views: dict[str, ctk.CTkFrame] = {}
        self._drag = {"x": 0, "y": 0}
        self._typing_widget: ctk.CTkFrame | None = None
        self._mic_pulse_id: str | None = None
        self._processing_command = False
        self._hidden = False
        self._cfg = load_config()
        self.desktop: DesktopServices | None = None

        self.protocol("WM_DELETE_WINDOW", self._on_close_request)
        self._build()
        self._set_view("assistant")
        self.after(200, self._intro_effect)
        self.after(600, self._setup_desktop)
        threading.Thread(target=self._startup_scan, daemon=True).start()

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_titlebar()
        self._build_body()
        self._build_bg()
        for child in self.winfo_children():
            if child is not self.bg_canvas:
                child.tkraise()

    def _build_bg(self):
        self.bg_canvas = ParticleCanvas(self, bg=BG)
        self.bg_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.bg_canvas.start()

    def _build_titlebar(self):
        bar = ctk.CTkFrame(self, fg_color=BG2, height=TITLEBAR_H, corner_radius=0, border_width=1, border_color=BORDER)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.bind("<Button-1>", self._drag_start)
        bar.bind("<B1-Motion>", self._drag_motion)
        self.titlebar = bar

        left = ctk.CTkFrame(bar, fg_color="transparent")
        left.pack(side="left", padx=12)
        d = DiamondWidget(left, size=12, bg=BG2)
        d.pack(side="left", padx=(0, 8), pady=10)
        ctk.CTkLabel(left, text="CIBER", text_color=C, font=ctk.CTkFont(size=12, weight="bold")).pack(side="left")
        ctk.CTkLabel(left, text=" — AI Desktop Assistant", text_color=MUTED, font=ctk.CTkFont(size=11)).pack(side="left")

        btns = ctk.CTkFrame(bar, fg_color="transparent")
        btns.pack(side="right", padx=8)
        for color, cmd in [(WARN, self._minimize_window), (SUCCESS, self._toggle_max), (DANGER, self._on_close_request)]:
            ctk.CTkButton(
                btns, text="", width=16, height=16, corner_radius=8, fg_color=color, hover_color=color, command=cmd
            ).pack(side="left", padx=4, pady=10)

    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self.sidebar = self._build_sidebar(body)
        self.main = ctk.CTkFrame(body, fg_color=BG, corner_radius=0)
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(1, weight=1)

        self._build_views()
        self._build_statusbar()

    def _build_sidebar(self, parent):
        side = ctk.CTkFrame(parent, width=SIDEBAR_W, fg_color=BG2, corner_radius=0, border_width=1, border_color=BORDER)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)

        logo = ctk.CTkFrame(side, fg_color="transparent")
        logo.pack(fill="x", padx=14, pady=(18, 10))
        DiamondWidget(logo, size=18, bg=BG2).pack(side="left", padx=(0, 8))
        txt = ctk.CTkFrame(logo, fg_color="transparent")
        txt.pack(side="left")
        ctk.CTkLabel(txt, text="CIBER", text_color=C, font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(txt, text="AI Desktop Assistant", text_color=MUTED, font=ctk.CTkFont(size=11)).pack(anchor="w")

        self.nav_btns = {}
        nav = ctk.CTkFrame(side, fg_color="transparent")
        nav.pack(fill="x", padx=10, pady=8)
        for key, text in [("assistant", "💬  Assistant"), ("apps", "⊞  Apps"), ("settings", "⚙  Settings")]:
            b = ctk.CTkButton(
                nav, text=text, anchor="w", height=36, corner_radius=8,
                fg_color="transparent", text_color=MUTED, hover_color=BG3,
                command=lambda k=key: self._set_view(k),
            )
            b.pack(fill="x", pady=3)
            self.nav_btns[key] = b

        ctk.CTkLabel(side, text="Quick Actions", text_color=MUTED, font=ctk.CTkFont(size=10)).pack(anchor="w", padx=16, pady=(10, 6))
        for label, cmd in [
            ("📸 Screenshot", lambda: self._submit("screenshot")),
            ("⏱ Time", lambda: self._submit("what time is it")),
            ("🔍 Google", lambda: self._submit("open google")),
        ]:
            ctk.CTkButton(side, text=label, height=32, corner_radius=8, fg_color=BG3, hover_color=BG4, command=cmd).pack(fill="x", padx=12, pady=3)

        self.side_count = ctk.CTkLabel(side, text="Scanning apps...", text_color=MUTED, font=ctk.CTkFont(size=11))
        self.side_count.pack(side="bottom", pady=14)
        return side

    def _build_views(self):
        self.header = ctk.CTkFrame(self.main, fg_color=BG2, height=58, corner_radius=0, border_width=1, border_color=BORDER)
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.pack_propagate(False)
        self.header_title = ctk.CTkLabel(self.header, text="Assistant", text_color=TEXT, font=ctk.CTkFont(size=22, weight="bold"))
        self.header_title.pack(side="left", padx=24)
        ctk.CTkButton(self.header, text="Clear Chat", width=100, height=30, fg_color=BG3, hover_color=BG4, command=self._clear_chat).pack(side="right", padx=20)

        self.view_host = ctk.CTkFrame(self.main, fg_color="transparent")
        self.view_host.grid(row=1, column=0, sticky="nsew")
        self.view_host.grid_columnconfigure(0, weight=1)
        self.view_host.grid_rowconfigure(0, weight=1)

        self._views["assistant"] = self._build_assistant_view(self.view_host)
        self._views["apps"] = self._build_apps_view(self.view_host)
        self._views["settings"] = self._build_settings_view(self.view_host)

    def _build_assistant_view(self, parent):
        v = ctk.CTkFrame(parent, fg_color="transparent")
        v.grid_columnconfigure(0, weight=1)
        v.grid_rowconfigure(0, weight=1)

        self.chat = ctk.CTkScrollableFrame(v, fg_color=BG2, corner_radius=0, border_width=1, border_color=BORDER)
        self.chat.grid(row=0, column=0, sticky="nsew", padx=20, pady=(14, 10))
        self.chat.grid_columnconfigure(0, weight=1)
        self._add_message("assistant", "Hello! I'm CIBER, your AI desktop assistant. Ask me to open apps, search the web, or use voice commands.")

        ql = ctk.CTkFrame(v, fg_color=BG2, border_width=1, border_color=BORDER, corner_radius=0)
        ql.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        ctk.CTkLabel(ql, text="Quick Launch", text_color=MUTED, font=ctk.CTkFont(size=10)).pack(anchor="w", padx=12, pady=(8, 2))
        chips = ctk.CTkScrollableFrame(ql, fg_color="transparent", height=40)
        chips.pack(fill="x", padx=8, pady=(0, 8))
        for label, cmd in QUICK_CHIPS:
            ctk.CTkButton(chips, text=label, width=95, height=26, corner_radius=14, fg_color=BG3, hover_color=BG4, text_color=C, command=lambda c=cmd: self._submit(c)).pack(side="left", padx=4, pady=4)

        input_bar = ctk.CTkFrame(v, fg_color=BG2, border_width=1, border_color=BORDER, corner_radius=0)
        input_bar.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 14))
        input_bar.grid_columnconfigure(0, weight=1)
        self.entry = ctk.CTkEntry(input_bar, placeholder_text="Ask CIBER anything…", height=42, fg_color=BG3, border_color=BORDER, text_color=TEXT)
        self.entry.grid(row=0, column=0, sticky="ew", padx=(12, 8), pady=10)
        self.entry.bind("<Return>", lambda _e: self._send())
        self.mic = ctk.CTkButton(input_bar, text="🎙", width=42, height=42, corner_radius=21, fg_color=BG3, hover_color=BG4, text_color=C, command=self._listen_toggle)
        self.mic.grid(row=0, column=1, padx=4, pady=10)
        ctk.CTkButton(input_bar, text="SEND", width=88, height=42, fg_color=C2, hover_color=C, text_color="#000", command=self._send).grid(row=0, column=2, padx=(4, 12), pady=10)
        return v

    def _build_apps_view(self, parent):
        v = ctk.CTkFrame(parent, fg_color="transparent")
        v.grid_columnconfigure(0, weight=1)
        v.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(v, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=20, pady=16)
        top.grid_columnconfigure(0, weight=1)
        self.app_search = ctk.CTkEntry(top, placeholder_text="Filter apps...", fg_color=BG3, border_color=BORDER)
        self.app_search.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.app_search.bind("<KeyRelease>", lambda _e: self._filter_apps())
        ctk.CTkButton(top, text="Refresh", width=90, fg_color=BG3, hover_color=BG4, command=self._refresh_apps).grid(row=0, column=1)

        self.apps_grid = ctk.CTkScrollableFrame(v, fg_color=BG2, border_width=1, border_color=BORDER)
        self.apps_grid.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 14))
        return v

    def _build_settings_view(self, parent):
        v = ctk.CTkFrame(parent, fg_color="transparent")
        card = ctk.CTkFrame(v, fg_color=BG2, border_width=1, border_color=BORDER)
        card.pack(fill="x", padx=20, pady=20)
        ctk.CTkLabel(card, text="Groq API Key", text_color=TEXT, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=14, pady=(14, 2))
        ctk.CTkLabel(card, text="Stored for this session only.", text_color=MUTED, font=ctk.CTkFont(size=11)).pack(anchor="w", padx=14)
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=12)
        self.api_entry = ctk.CTkEntry(row, placeholder_text="gsk_...", show="•", fg_color=BG3, border_color=BORDER)
        self.api_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        key = os.environ.get("GROQ_API_KEY", "")
        if key:
            self.api_entry.insert(0, key)
        ctk.CTkButton(row, text="Save", width=80, fg_color=C2, hover_color=C, text_color="#000", command=self._save_key).pack(side="right")

        self.voice_switch = ctk.CTkSwitch(card, text="Voice responses", progress_color=C, button_color=C3, command=self._toggle_voice)
        self.voice_switch.select()
        self.voice_switch.pack(anchor="w", padx=14, pady=(6, 4))

        ctk.CTkLabel(card, text="Desktop integration", text_color=C, font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", padx=14, pady=(12, 4))
        ctk.CTkLabel(
            card, text=f"Global hotkey: {self._cfg.get('hotkey', 'ctrl+shift+c').upper()}",
            text_color=MUTED, font=ctk.CTkFont(size=11),
        ).pack(anchor="w", padx=14)

        self.hotkey_switch = ctk.CTkSwitch(card, text="Enable global hotkey", progress_color=C, button_color=C3)
        if self._cfg.get("hotkey_enabled", True):
            self.hotkey_switch.select()
        self.hotkey_switch.pack(anchor="w", padx=14, pady=4)

        self.wake_switch = ctk.CTkSwitch(
            card, text='Wake word ("hey ciber")', progress_color=C, button_color=C3,
            command=self._toggle_wake_word,
        )
        if self._cfg.get("wake_word_enabled", True):
            self.wake_switch.select()
        self.wake_switch.pack(anchor="w", padx=14, pady=4)

        self.tray_switch = ctk.CTkSwitch(card, text="Minimize to tray on close", progress_color=C, button_color=C3)
        if self._cfg.get("minimize_to_tray", True):
            self.tray_switch.select()
        self.tray_switch.pack(anchor="w", padx=14, pady=4)

        self.start_tray_switch = ctk.CTkSwitch(card, text="Start hidden in tray", progress_color=C, button_color=C3)
        if self._cfg.get("start_in_tray", False):
            self.start_tray_switch.select()
        self.start_tray_switch.pack(anchor="w", padx=14, pady=4)

        ctk.CTkButton(
            card, text="Save desktop settings", height=34, fg_color=C2, hover_color=C, text_color="#000",
            command=self._save_desktop_settings,
        ).pack(anchor="w", padx=14, pady=(10, 14))
        return v

    def _build_statusbar(self):
        self.status = ctk.CTkFrame(self.main, fg_color=BG2, height=30, corner_radius=0, border_width=1, border_color=BORDER)
        self.status.grid(row=2, column=0, sticky="ew")
        self.status.pack_propagate(False)
        self.status_text = ctk.CTkLabel(self.status, text="Ready", text_color=MUTED, font=ctk.CTkFont(size=11))
        self.status_text.pack(side="left", padx=16)
        self.ai_text = ctk.CTkLabel(self.status, text="● AI offline", text_color=DANGER, font=ctk.CTkFont(size=11))
        self.ai_text.pack(side="right", padx=16)

    def _set_view(self, name: str):
        for key, frame in self._views.items():
            frame.grid_forget()
            self.nav_btns[key].configure(
                fg_color=BG3 if key == name else "transparent",
                text_color=C if key == name else MUTED,
            )
        self._views[name].grid(row=0, column=0, sticky="nsew")
        self.header_title.configure(text=name.capitalize())

    def _add_message(self, role: str, text: str):
        wrapper = ctk.CTkFrame(self.chat, fg_color="transparent")
        wrapper.pack(fill="x", pady=6, padx=6)
        is_user = role == "user"
        bubble = ctk.CTkFrame(
            wrapper,
            fg_color="#1a237e" if is_user else BG3,
            border_width=1,
            border_color="#3c2d90" if is_user else BORDER,
            corner_radius=10,
        )
        bubble.pack(anchor="e" if is_user else "w", padx=(70, 6) if is_user else (6, 70))
        ctk.CTkLabel(
            bubble, text="You" if is_user else "CIBER",
            text_color=C3 if is_user else C, font=ctk.CTkFont(size=10, weight="bold"),
        ).pack(anchor="w", padx=12, pady=(8, 0))
        ctk.CTkLabel(
            bubble, text=text, text_color=TEXT, wraplength=560, justify="left",
            font=ctk.CTkFont(size=13),
        ).pack(anchor="w", padx=12, pady=(3, 10))
        animate_slide_in(bubble)
        self.after(50, self._scroll_bottom)

    def _show_typing(self):
        if self._typing_widget is not None:
            return
        row = ctk.CTkFrame(self.chat, fg_color="transparent")
        row.pack(fill="x", pady=6, padx=6)
        bubble = ctk.CTkFrame(row, fg_color=BG3, border_width=1, border_color=BORDER, corner_radius=10)
        bubble.pack(anchor="w", padx=(6, 70))
        ctk.CTkLabel(bubble, text="Thinking...", text_color=C, font=ctk.CTkFont(size=11)).pack(padx=12, pady=8)
        self._typing_widget = row
        self.after(50, self._scroll_bottom)

    def _hide_typing(self):
        if self._typing_widget is not None:
            self._typing_widget.destroy()
            self._typing_widget = None

    def _scroll_bottom(self):
        try:
            self.chat._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    def _send(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._submit(text)

    def _submit(self, text: str):
        self._add_message("user", text)
        self._processing_command = True
        self._set_status("Processing…")
        self._show_typing()
        threading.Thread(target=self._process_thread, args=(text,), daemon=True).start()

    def _process_thread(self, text: str):
        result = self.engine.process(text)
        self.after(0, lambda: self._process_done(result))

    def _process_done(self, result: CommandResult):
        self._processing_command = False
        self._hide_typing()
        self._add_message("assistant", result.message)
        self._set_status(f"Ready · {self.engine.app_count} apps")
        if self.engine.voice_enabled:
            threading.Thread(target=self.engine.speak, args=(result.message,), daemon=True).start()
        if result.action == "exit":
            self.after(700, self.quit_app)

    def _listen_toggle(self):
        if self._listening:
            return
        self._start_listening()

    def _start_listening(self):
        self._listening = True
        self.mic.configure(fg_color=C, text_color="#000")
        self._set_status("🎙 Listening…")
        self._mic_pulse()
        threading.Thread(target=self._listen_thread, daemon=True).start()

    def _mic_pulse(self, step: int = 0):
        if not self._listening:
            return
        palette = [BG3, "#0d4f7a", C2, C]
        self.mic.configure(fg_color=palette[step % len(palette)])
        self._mic_pulse_id = self.after(140, lambda: self._mic_pulse(step + 1))

    def _stop_mic_pulse(self):
        if self._mic_pulse_id:
            self.after_cancel(self._mic_pulse_id)
            self._mic_pulse_id = None

    def _listen_thread(self):
        text, _err = self.engine.listen()
        self.after(0, lambda: self._listen_done(text))

    def _listen_done(self, text: str):
        self._listening = False
        self._stop_mic_pulse()
        self.mic.configure(fg_color=BG3, text_color=C)
        self._set_status(f"Ready · {self.engine.app_count} apps")
        if text:
            self._submit(text)

    def _setup_desktop(self):
        self.desktop = DesktopServices(self)
        self.desktop.setup()

    def show_window(self):
        self._hidden = False
        self.deiconify()
        self.lift()
        self.focus_force()
        self.attributes("-topmost", True)
        self.after(200, lambda: self.attributes("-topmost", False))
        self._intro_effect()

    def hide_window(self):
        self._hidden = True
        self.withdraw()

    def _minimize_window(self):
        if self._cfg.get("minimize_to_tray", True):
            self.hide_window()
            if self.desktop and self.desktop.tray:
                self.desktop.tray.notify("CIBER", "Running in the background. Use hotkey or tray to open.")
        else:
            self.iconify()

    def _on_close_request(self):
        if self._cfg.get("minimize_to_tray", True):
            self.hide_window()
        else:
            self.quit_app()

    def quit_app(self):
        if self.desktop:
            self.desktop.shutdown()
        self.destroy()

    def hotkey_listen(self):
        self.after(0, self._hotkey_activate)

    def _hotkey_activate(self):
        self.show_window()
        self._set_view("assistant")
        if self._cfg.get("auto_listen_on_hotkey", True):
            self.after(400, self._start_listening)

    def wake_word_triggered(self, command: str | None = None):
        self.after(0, lambda: self._wake_activate(command))

    def _wake_activate(self, command: str | None = None):
        self.show_window()
        self._set_view("assistant")
        if self.desktop and self.desktop.tray:
            msg = f"Running: {command}" if command else "Wake word detected — listening…"
            self.desktop.tray.notify("CIBER", msg)
        if command:
            self.after(200, lambda: self._submit(command))
        elif self._cfg.get("auto_listen_on_wake", True):
            self.after(400, self._start_listening)
        else:
            self._add_message("assistant", "Wake word detected. What can I do for you?")

    def _toggle_wake_word(self):
        enabled = bool(self.wake_switch.get())
        if self.desktop:
            self.desktop.update_config(wake_word_enabled=enabled)
        self._cfg = load_config()

    def _save_desktop_settings(self):
        if not self.desktop:
            return
        self.desktop.update_config(
            hotkey_enabled=bool(self.hotkey_switch.get()),
            wake_word_enabled=bool(self.wake_switch.get()),
            minimize_to_tray=bool(self.tray_switch.get()),
            start_in_tray=bool(self.start_tray_switch.get()),
        )
        self._cfg = load_config()
        messagebox.showinfo("CIBER", "Desktop settings saved.")

    def _refresh_apps(self):
        self._set_status("Refreshing apps...")
        threading.Thread(target=self._startup_scan, daemon=True).start()

    def _startup_scan(self):
        self.engine.refresh_apps()
        self.after(0, self._apps_ready)

    def _apps_ready(self):
        self.side_count.configure(text=f"{self.engine.app_count} apps installed")
        wake_on = self._cfg.get("wake_word_enabled", True)
        wake_txt = " · wake word on" if wake_on else ""
        self._set_status(f"Ready · {self.engine.app_count} apps{wake_txt}")
        self.ai_text.configure(
            text="● AI online" if self.engine.ai_ready else "● AI offline",
            text_color=SUCCESS if self.engine.ai_ready else DANGER,
        )
        self._populate_apps()

    def _populate_apps(self):
        for w in self.apps_grid.winfo_children():
            w.destroy()
        self._app_buttons.clear()
        names = sorted(self.engine.installed_apps.keys())
        for idx, name in enumerate(names):
            btn = ctk.CTkButton(
                self.apps_grid, text=name.title(), height=38, fg_color=BG3, hover_color=BG4,
                text_color=TEXT, command=lambda n=name: self._submit(f"open {n}"),
            )
            r, c = divmod(idx, 3)
            btn.grid(row=r, column=c, padx=6, pady=6, sticky="ew")
            self._app_buttons.append((name, btn))
        for c in range(3):
            self.apps_grid.grid_columnconfigure(c, weight=1)

    def _filter_apps(self):
        q = self.app_search.get().lower().strip()
        for name, btn in self._app_buttons:
            if not q or q in name:
                btn.grid()
            else:
                btn.grid_remove()

    def _save_key(self):
        key = self.api_entry.get().strip()
        if not key:
            messagebox.showwarning("CIBER", "Enter API key first.")
            return
        self.engine.set_api_key(key)
        self._apps_ready()
        messagebox.showinfo("CIBER", "API key saved.")

    def _toggle_voice(self):
        self.engine.voice_enabled = bool(self.voice_switch.get())

    def _clear_chat(self):
        for w in self.chat.winfo_children():
            w.destroy()
        self.engine.clear_chat()
        self._add_message("assistant", "Chat cleared. Ready for your next command.")

    def _set_status(self, text: str):
        self.after(0, lambda: self.status_text.configure(text=text))

    def _drag_start(self, event):
        self._drag["x"] = event.x
        self._drag["y"] = event.y

    def _drag_motion(self, event):
        x = self.winfo_x() + event.x - self._drag["x"]
        y = self.winfo_y() + event.y - self._drag["y"]
        self.geometry(f"+{x}+{y}")

    def _toggle_max(self):
        if self.state() == "zoomed":
            self.state("normal")
        else:
            self.state("zoomed")

    def _intro_effect(self):
        self.attributes("-alpha", 0.0)
        def fade(i=0):
            a = min(1.0, i / 12)
            self.attributes("-alpha", a)
            if a < 1.0:
                self.after(20, lambda: fade(i + 1))
        fade()


def run():
    app = CiberApp()
    app.mainloop()
