"""CIBER desktop UI — modern voice + chat assistant."""

from __future__ import annotations

import threading
from tkinter import messagebox

import customtkinter as ctk

from engine import QUICK_APPS, CiberEngine, CommandResult

# --- Theme ---
COLORS = {
    "bg": "#06080f",
    "sidebar": "#0a0e18",
    "card": "#121a2e",
    "card_hover": "#1a2540",
    "accent": "#00e5ff",
    "accent_dim": "#00a8c4",
    "purple": "#a855f7",
    "text": "#eef2ff",
    "muted": "#7b8ab8",
    "user_bubble": "#1a3a5c",
    "bot_bubble": "#161f35",
    "border": "#243049",
    "danger": "#f43f5e",
    "success": "#34d399",
}

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class CiberApp(ctk.CTk):
    WIDTH = 1100
    HEIGHT = 720

    def __init__(self):
        super().__init__()
        self.title("CIBER — AI Desktop Assistant")
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}")
        self.minsize(900, 600)
        self.configure(fg_color=COLORS["bg"])

        self.engine = CiberEngine(on_status=self._set_status)
        self._listening = False
        self._views: dict[str, ctk.CTkFrame] = {}
        self._app_buttons: list[ctk.CTkButton] = []

        self._build_layout()
        self._show_view("assistant")
        threading.Thread(target=self._startup_scan, daemon=True).start()

    # ------------------------------------------------------------------ layout
    def _build_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self.main = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        self.main.grid(row=0, column=1, sticky="nsew", padx=(0, 0), pady=0)
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(0, weight=1)
        self.main.grid_rowconfigure(1, weight=0)

        self._build_assistant_view()
        self._build_apps_view()
        self._build_settings_view()
        self._build_status_bar()

    def _build_sidebar(self):
        side = ctk.CTkFrame(self, width=220, fg_color=COLORS["sidebar"], corner_radius=0)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)

        logo = ctk.CTkFrame(side, fg_color="transparent")
        logo.pack(fill="x", padx=20, pady=(28, 8))
        ctk.CTkLabel(
            logo, text="◆ CIBER", font=ctk.CTkFont(size=26, weight="bold"),
            text_color=COLORS["accent"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            logo, text="AI Desktop Assistant", font=ctk.CTkFont(size=12),
            text_color=COLORS["muted"],
        ).pack(anchor="w")

        self._nav_btns: dict[str, ctk.CTkButton] = {}
        for key, label, icon in [
            ("assistant", "Assistant", "💬"),
            ("apps", "Apps", "⊞"),
            ("settings", "Settings", "⚙"),
        ]:
            btn = ctk.CTkButton(
                side, text=f"  {icon}  {label}", anchor="w",
                height=44, corner_radius=10,
                fg_color="transparent", hover_color=COLORS["card_hover"],
                text_color=COLORS["text"], font=ctk.CTkFont(size=14),
                command=lambda k=key: self._show_view(k),
            )
            btn.pack(fill="x", padx=14, pady=4)
            self._nav_btns[key] = btn

        ctk.CTkFrame(side, fg_color=COLORS["border"], height=1).pack(
            fill="x", padx=20, pady=20
        )

        ctk.CTkLabel(
            side, text="Quick actions", font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLORS["muted"],
        ).pack(anchor="w", padx=22)

        for label, cmd in [
            ("📷 Screenshot", lambda: self._run_command("take screenshot")),
            ("🕐 Time", lambda: self._run_command("what time is it")),
            ("🔍 Google", lambda: self._focus_search()),
        ]:
            ctk.CTkButton(
                side, text=label, height=36, corner_radius=8,
                fg_color=COLORS["card"], hover_color=COLORS["card_hover"],
                text_color=COLORS["text"], font=ctk.CTkFont(size=12),
                command=cmd,
            ).pack(fill="x", padx=14, pady=3)

        self.app_count_label = ctk.CTkLabel(
            side, text="Scanning apps...", font=ctk.CTkFont(size=11),
            text_color=COLORS["muted"],
        )
        self.app_count_label.pack(side="bottom", pady=20)

    def _build_status_bar(self):
        bar = ctk.CTkFrame(self.main, height=36, fg_color=COLORS["sidebar"], corner_radius=0)
        bar.grid(row=1, column=0, sticky="ew")
        self.status_label = ctk.CTkLabel(
            bar, text="Starting...", font=ctk.CTkFont(size=12),
            text_color=COLORS["muted"],
        )
        self.status_label.pack(side="left", padx=16, pady=6)
        self.ai_dot = ctk.CTkLabel(
            bar, text="● AI offline", font=ctk.CTkFont(size=11),
            text_color=COLORS["danger"],
        )
        self.ai_dot.pack(side="right", padx=16)

    def _build_assistant_view(self):
        v = ctk.CTkFrame(self.main, fg_color="transparent")
        v.grid_columnconfigure(0, weight=1)
        v.grid_rowconfigure(1, weight=1)
        self._views["assistant"] = v

        header = ctk.CTkFrame(v, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 8))
        ctk.CTkLabel(
            header, text="Assistant", font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLORS["text"],
        ).pack(side="left")
        ctk.CTkButton(
            header, text="Clear chat", width=100, height=32, corner_radius=8,
            fg_color=COLORS["card"], hover_color=COLORS["card_hover"],
            command=self._clear_chat,
        ).pack(side="right")

        self.chat_frame = ctk.CTkScrollableFrame(
            v, fg_color=COLORS["card"], corner_radius=16,
            border_width=1, border_color=COLORS["border"],
        )
        self.chat_frame.grid(row=1, column=0, sticky="nsew", padx=24, pady=8)
        self.chat_frame.grid_columnconfigure(0, weight=1)

        self._add_message(
            "assistant",
            "Hello! I'm CIBER. Type or tap the mic and say things like "
            '"open spotify", "search python tutorials", or ask me anything.',
        )

        quick = ctk.CTkFrame(v, fg_color="transparent")
        quick.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 6))
        ctk.CTkLabel(
            quick, text="Quick launch", font=ctk.CTkFont(size=11),
            text_color=COLORS["muted"],
        ).pack(anchor="w")
        chips = ctk.CTkFrame(quick, fg_color="transparent")
        chips.pack(fill="x", pady=4)
        for app in QUICK_APPS[:8]:
            ctk.CTkButton(
                chips, text=app.title(), width=90, height=28, corner_radius=14,
                fg_color=COLORS["sidebar"], hover_color=COLORS["accent_dim"],
                text_color=COLORS["accent"], font=ctk.CTkFont(size=11),
                command=lambda a=app: self._run_command(f"open {a}"),
            ).pack(side="left", padx=(0, 6), pady=2)

        input_row = ctk.CTkFrame(v, fg_color="transparent")
        input_row.grid(row=3, column=0, sticky="ew", padx=24, pady=(4, 20))
        input_row.grid_columnconfigure(0, weight=1)

        self.cmd_entry = ctk.CTkEntry(
            input_row, placeholder_text="Type a command or question...",
            height=48, corner_radius=12, border_color=COLORS["border"],
            fg_color=COLORS["sidebar"], text_color=COLORS["text"],
            font=ctk.CTkFont(size=14),
        )
        self.cmd_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.cmd_entry.bind("<Return>", lambda _e: self._send_text())

        self.mic_btn = ctk.CTkButton(
            input_row, text="🎤", width=52, height=48, corner_radius=12,
            fg_color=COLORS["purple"], hover_color=COLORS["accent_dim"],
            font=ctk.CTkFont(size=20), command=self._toggle_listen,
        )
        self.mic_btn.grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            input_row, text="Send", width=80, height=48, corner_radius=12,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_dim"],
            text_color="#001018", font=ctk.CTkFont(size=14, weight="bold"),
            command=self._send_text,
        ).grid(row=0, column=2)

    def _build_apps_view(self):
        v = ctk.CTkFrame(self.main, fg_color="transparent")
        v.grid_columnconfigure(0, weight=1)
        v.grid_rowconfigure(2, weight=1)
        self._views["apps"] = v

        header = ctk.CTkFrame(v, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 8))
        ctk.CTkLabel(
            header, text="Installed Apps", font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLORS["text"],
        ).pack(side="left")
        ctk.CTkButton(
            header, text="↻ Refresh", width=100, height=32, corner_radius=8,
            fg_color=COLORS["card"], hover_color=COLORS["card_hover"],
            command=self._refresh_apps_ui,
        ).pack(side="right")

        search_row = ctk.CTkFrame(v, fg_color="transparent")
        search_row.grid(row=1, column=0, sticky="ew", padx=24, pady=4)
        self.app_search = ctk.CTkEntry(
            search_row, placeholder_text="Filter apps...",
            height=40, corner_radius=10, fg_color=COLORS["sidebar"],
            border_color=COLORS["border"], text_color=COLORS["text"],
        )
        self.app_search.pack(fill="x")
        self.app_search.bind("<KeyRelease>", lambda _e: self._filter_apps())

        self.apps_scroll = ctk.CTkScrollableFrame(
            v, fg_color=COLORS["card"], corner_radius=16,
            border_width=1, border_color=COLORS["border"],
        )
        self.apps_scroll.grid(row=2, column=0, sticky="nsew", padx=24, pady=8)

    def _build_settings_view(self):
        v = ctk.CTkFrame(self.main, fg_color="transparent")
        self._views["settings"] = v

        ctk.CTkLabel(
            v, text="Settings", font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLORS["text"],
        ).pack(anchor="w", padx=24, pady=(24, 16))

        card = ctk.CTkFrame(
            v, fg_color=COLORS["card"], corner_radius=16,
            border_width=1, border_color=COLORS["border"],
        )
        card.pack(fill="x", padx=24, pady=8, ipady=8)

        ctk.CTkLabel(
            card, text="Groq API Key (for AI chat)",
            font=ctk.CTkFont(size=13, weight="bold"), text_color=COLORS["text"],
        ).pack(anchor="w", padx=20, pady=(16, 4))

        ctk.CTkLabel(
            card,
            text="Get a free key at console.groq.com — stored in this session only.",
            font=ctk.CTkFont(size=11), text_color=COLORS["muted"],
        ).pack(anchor="w", padx=20)

        key_row = ctk.CTkFrame(card, fg_color="transparent")
        key_row.pack(fill="x", padx=20, pady=12)
        self.api_entry = ctk.CTkEntry(
            key_row, placeholder_text="gsk_...", height=40, show="•",
            fg_color=COLORS["sidebar"], border_color=COLORS["border"],
        )
        self.api_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        existing = __import__("os").environ.get("GROQ_API_KEY", "")
        if existing:
            self.api_entry.insert(0, existing)

        ctk.CTkButton(
            key_row, text="Save", width=80, height=40, corner_radius=8,
            fg_color=COLORS["accent"], text_color="#001018",
            command=self._save_api_key,
        ).pack(side="right")

        self.voice_switch = ctk.CTkSwitch(
            card, text="Voice responses (text-to-speech)",
            font=ctk.CTkFont(size=13), text_color=COLORS["text"],
            progress_color=COLORS["accent"], button_color=COLORS["purple"],
            command=self._toggle_voice,
        )
        self.voice_switch.select()
        self.voice_switch.pack(anchor="w", padx=20, pady=(8, 20))

        about = ctk.CTkFrame(
            v, fg_color=COLORS["card"], corner_radius=16,
            border_width=1, border_color=COLORS["border"],
        )
        about.pack(fill="x", padx=24, pady=16)
        tips = [
            "open [app] — launch any installed app",
            "search [topic] — Google search",
            "play [song] — YouTube search",
            "screenshot — save screen capture",
            "Mic button — voice commands",
        ]
        ctk.CTkLabel(
            about, text="Voice & text commands", font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["accent"],
        ).pack(anchor="w", padx=20, pady=(16, 8))
        for tip in tips:
            ctk.CTkLabel(
                about, text=f"  • {tip}", font=ctk.CTkFont(size=12),
                text_color=COLORS["muted"], anchor="w",
            ).pack(anchor="w", padx=20, pady=2)
        ctk.CTkLabel(about, text="").pack(pady=8)

    # ------------------------------------------------------------------ views
    def _show_view(self, name: str):
        for key, frame in self._views.items():
            frame.grid_forget()
            btn = self._nav_btns[key]
            if key == name:
                btn.configure(fg_color=COLORS["card"], text_color=COLORS["accent"])
            else:
                btn.configure(fg_color="transparent", text_color=COLORS["text"])

        self._views[name].grid(row=0, column=0, sticky="nsew")
        self._views[name].tkraise()

    def _set_status(self, text: str):
        self.after(0, lambda: self.status_label.configure(text=text))

    def _update_ai_status(self):
        if self.engine.ai_ready:
            self.ai_dot.configure(text="● AI online", text_color=COLORS["success"])
        else:
            self.ai_dot.configure(text="● AI offline", text_color=COLORS["danger"])

    # ------------------------------------------------------------------ chat UI
    def _add_message(self, role: str, text: str):
        bubble_color = COLORS["user_bubble"] if role == "user" else COLORS["bot_bubble"]
        anchor = "e" if role == "user" else "w"
        padx = (60, 12) if role == "user" else (12, 60)

        row = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        row.pack(fill="x", pady=6, padx=8)

        inner = ctk.CTkFrame(row, fg_color=bubble_color, corner_radius=14)
        inner.pack(anchor=anchor, padx=padx)

        label_role = "You" if role == "user" else "CIBER"
        ctk.CTkLabel(
            inner, text=label_role, font=ctk.CTkFont(size=10, weight="bold"),
            text_color=COLORS["accent"] if role == "assistant" else COLORS["purple"],
        ).pack(anchor="w", padx=14, pady=(10, 0))

        ctk.CTkLabel(
            inner, text=text, font=ctk.CTkFont(size=13),
            text_color=COLORS["text"], wraplength=520, justify="left",
        ).pack(anchor="w", padx=14, pady=(4, 12))

        self.after(50, self._scroll_chat_bottom)

    def _scroll_chat_bottom(self):
        self.chat_frame._parent_canvas.yview_moveto(1.0)

    def _clear_chat(self):
        for w in self.chat_frame.winfo_children():
            w.destroy()
        self.engine.clear_chat()
        self._add_message("assistant", "Chat cleared. How can I help?")

    # ------------------------------------------------------------------ commands
    def _send_text(self):
        text = self.cmd_entry.get().strip()
        if not text:
            return
        self.cmd_entry.delete(0, "end")
        self._run_command(text)

    def _run_command(self, text: str):
        self._add_message("user", text)
        self._set_status("Processing...")
        threading.Thread(target=self._process_thread, args=(text,), daemon=True).start()

    def _process_thread(self, text: str):
        result = self.engine.process(text)
        self.after(0, lambda: self._on_command_done(result))

    def _on_command_done(self, result: CommandResult):
        self._add_message("assistant", result.message)
        self._set_status(f"Ready · {self.engine.app_count} apps")
        if self.engine.voice_enabled:
            threading.Thread(
                target=self.engine.speak, args=(result.message,), daemon=True
            ).start()
        if result.action == "exit":
            self.after(800, self.destroy)

    def _toggle_listen(self):
        if self._listening:
            return
        self._listening = True
        self.mic_btn.configure(fg_color=COLORS["danger"], text="⏺")
        threading.Thread(target=self._listen_thread, daemon=True).start()

    def _listen_thread(self):
        text = self.engine.listen()
        self.after(0, lambda: self._after_listen(text))

    def _after_listen(self, text: str):
        self._listening = False
        self.mic_btn.configure(fg_color=COLORS["purple"], text="🎤")
        if text:
            self._run_command(text)

    def _focus_search(self):
        self._show_view("assistant")
        self.cmd_entry.delete(0, "end")
        self.cmd_entry.insert(0, "search ")
        self.cmd_entry.focus()

    # ------------------------------------------------------------------ apps grid
    def _startup_scan(self):
        self.engine.refresh_apps()
        self.after(0, self._on_apps_loaded)

    def _refresh_apps_ui(self):
        self._set_status("Refreshing apps...")
        threading.Thread(target=self._refresh_thread, daemon=True).start()

    def _refresh_thread(self):
        self.engine.refresh_apps()
        self.after(0, self._on_apps_loaded)

    def _on_apps_loaded(self):
        self.app_count_label.configure(text=f"{self.engine.app_count} apps installed")
        self._set_status(f"Ready · {self.engine.app_count} apps")
        self._update_ai_status()
        self._populate_apps()

    def _populate_apps(self):
        for w in self.apps_scroll.winfo_children():
            w.destroy()
        self._app_buttons.clear()

        names = sorted(self.engine.installed_apps.keys())
        cols = 3
        for i, name in enumerate(names):
            display = name.title()
            btn = ctk.CTkButton(
                self.apps_scroll, text=display, height=44, corner_radius=10,
                fg_color=COLORS["sidebar"], hover_color=COLORS["accent_dim"],
                text_color=COLORS["text"], font=ctk.CTkFont(size=12),
                command=lambda n=name: self._open_app_from_grid(n),
            )
            row, col = divmod(i, cols)
            btn.grid(row=row, column=col, padx=6, pady=6, sticky="ew")
            self._app_buttons.append((name, btn))

        for c in range(cols):
            self.apps_scroll.grid_columnconfigure(c, weight=1)

    def _filter_apps(self):
        q = self.app_search.get().lower().strip()
        for name, btn in self._app_buttons:
            if not q or q in name:
                btn.grid()
            else:
                btn.grid_remove()

    def _open_app_from_grid(self, name: str):
        self._show_view("assistant")
        self._run_command(f"open {name}")

    # ------------------------------------------------------------------ settings
    def _save_api_key(self):
        key = self.api_entry.get().strip()
        if not key:
            messagebox.showwarning("CIBER", "Enter an API key first.")
            return
        self.engine.set_api_key(key)
        self._update_ai_status()
        messagebox.showinfo("CIBER", "API key saved for this session.")

    def _toggle_voice(self):
        self.engine.voice_enabled = bool(self.voice_switch.get())


def run():
    app = CiberApp()
    app.mainloop()
