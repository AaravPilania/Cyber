"""System tray, global hotkey, and wake-word for CIBER."""

from __future__ import annotations

import re
import threading
import time
from typing import Callable

import speech_recognition as sr
from PIL import Image, ImageDraw

from config import load_config, save_config

try:
    import keyboard
except ImportError:
    keyboard = None

try:
    import pystray
    from pystray import MenuItem as TrayItem
except ImportError:
    pystray = None


def make_tray_image(size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    r = size // 3
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    draw.polygon(pts, fill=(232, 237, 245, 255))
    draw.polygon(pts, outline=(255, 255, 255, 140))
    return img


def extract_command_after_wake(text: str, phrases: list[str]) -> str | None:
    """If user said 'hey ciber open chrome', return 'open chrome'."""
    t = text.lower().strip()
    for phrase in sorted(phrases, key=len, reverse=True):
        if phrase in t:
            rest = t.replace(phrase, "", 1).strip(" ,.-!?")
            if len(rest) >= 2:
                return rest
    m = re.search(
        r"\b(?:hey|ok|hi|a)\s+(?:ciber|cyber|saber|cipher)\b[,:]?\s*(.+)",
        t,
    )
    if m:
        rest = m.group(1).strip(" ,.-!?")
        if len(rest) >= 2:
            return rest
    return None


def matches_wake(text: str, phrases: list[str]) -> bool:
    """Flexible match — speech often hears 'cyber', 'saber', etc."""
    t = text.lower().strip()
    if not t:
        return False

    for phrase in phrases:
        if phrase in t:
            return True

    # "hey ciber" / "ok ciber" style
    if re.search(r"\b(hey|ok|hi|a)\s+(cib|cyb|sib|cyber|saber|ciber)", t):
        return True

    # any word that sounds like ciber
    for word in re.findall(r"[a-z]+", t):
        if word in ("ciber", "cyber", "saber", "fiber", "cipher"):
            return True
        if word.startswith(("cib", "cyb", "sib")) and len(word) >= 4:
            return True

    return False


class WakeWordListener:
    def __init__(
        self,
        app,
        on_wake: Callable[[], None],
        phrases: list[str] | None = None,
        on_status: Callable[[str], None] | None = None,
    ):
        self.app = app
        self.on_wake = on_wake
        self.on_status = on_status or (lambda _s: None)
        self.phrases = [p.lower() for p in (phrases or ["hey ciber", "ciber", "ok ciber"])]
        self._running = False
        self._cooldown_until = 0.0
        self._hold = False
        self._recognizer = sr.Recognizer()
        self._recognizer.dynamic_energy_threshold = True
        self._recognizer.energy_threshold = 280
        self._recognizer.pause_threshold = 0.7
        self._recognizer.phrase_threshold = 0.25

    def start(self):
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="ciber-wake").start()
        self.on_status("Wake word on — say 'hey ciber'")

    def stop(self):
        self._running = False
        self.on_status("Wake word off")

    def set_hold(self, held: bool) -> None:
        """Pause wake loop while command microphone is active."""
        self._hold = held

    def _paused(self) -> bool:
        if self._hold:
            return True
        if getattr(self.app, "_listening", False):
            return True
        if getattr(self.app, "_processing_command", False):
            return True
        return time.time() < self._cooldown_until

    def _loop(self):
        time.sleep(0.5)  # let UI finish startup
        while self._running:
            if self._paused():
                time.sleep(0.25)
                continue

            try:
                with sr.Microphone() as source:
                    self._recognizer.adjust_for_ambient_noise(source, duration=0.4)
                    # Short timeout so we can stop cleanly; retries quickly = always listening
                    audio = self._recognizer.listen(
                        source, timeout=1.2, phrase_time_limit=6
                    )

                if not self._running or self._paused():
                    continue

                text = self._recognizer.recognize_google(audio)
                if matches_wake(text, self.phrases):
                    self._cooldown_until = time.time() + 3.0
                    self.on_status(f"Heard: {text}")
                    cmd = extract_command_after_wake(text, self.phrases)
                    try:
                        self.on_wake(cmd)
                    except TypeError:
                        self.on_wake()

            except sr.WaitTimeoutError:
                continue
            except sr.UnknownValueError:
                continue
            except sr.RequestError:
                time.sleep(2)
            except Exception as exc:
                self.on_status(f"Wake mic error: {exc}")
                time.sleep(1.5)


class TrayService:
    def __init__(
        self,
        on_show: Callable[[], None],
        on_listen: Callable[[], None],
        on_quit: Callable[[], None],
    ):
        self.on_show = on_show
        self.on_listen = on_listen
        self.on_quit = on_quit
        self.icon = None

    def start(self):
        if pystray is None:
            return
        menu = pystray.Menu(
            TrayItem("Show CIBER", self._show, default=True),
            TrayItem("Voice command", self._listen),
            pystray.Menu.SEPARATOR,
            TrayItem("Quit", self._quit),
        )
        self.icon = pystray.Icon("CIBER", make_tray_image(), "CIBER Assistant", menu)
        threading.Thread(target=self.icon.run, daemon=True, name="ciber-tray").start()

    def notify(self, title: str, message: str):
        if self.icon:
            try:
                self.icon.notify(message, title)
            except Exception:
                pass

    def stop(self):
        if self.icon:
            try:
                self.icon.stop()
            except Exception:
                pass

    def _show(self, _icon=None, _item=None):
        self.on_show()

    def _listen(self, _icon=None, _item=None):
        self.on_listen()

    def _quit(self, _icon=None, _item=None):
        self.on_quit()


class HotkeyService:
    def __init__(self, hotkey: str, callback: Callable[[], None]):
        self.hotkey = hotkey
        self.callback = callback
        self._registered = False

    def start(self):
        if keyboard is None:
            return
        try:
            keyboard.add_hotkey(self.hotkey, self.callback, suppress=False)
            self._registered = True
        except Exception:
            self._registered = False

    def stop(self):
        if keyboard is None or not self._registered:
            return
        try:
            keyboard.remove_hotkey(self.hotkey)
        except Exception:
            pass
        self._registered = False


def _schedule(app, delay_sec: float, callback) -> None:
    """Run callback after delay — works with Tk (after) or pywebview controller (Timer)."""
    ms = int(delay_sec * 1000)
    if hasattr(app, "after"):
        app.after(ms, callback)
    else:
        threading.Timer(delay_sec, callback).start()


class DesktopServices:
    def __init__(self, app):
        self.app = app
        self.cfg = load_config()
        self.tray: TrayService | None = None
        self.hotkey: HotkeyService | None = None
        self.wake: WakeWordListener | None = None

    def setup(self):
        self.tray = TrayService(
            on_show=self.app.show_window,
            on_listen=self.app.hotkey_listen,
            on_quit=self.app.quit_app,
        )
        self.tray.start()

        if self.cfg.get("hotkey_enabled", True):
            hk = self.cfg.get("hotkey", "ctrl+shift+c")
            self.hotkey = HotkeyService(hk, self.app.hotkey_listen)
            self.hotkey.start()

        if self.cfg.get("wake_word_enabled", True):
            self._start_wake()

    def _start_wake(self):
        if self.wake:
            self.wake.stop()
            time.sleep(0.3)
        self.wake = WakeWordListener(
            self.app,
            self.app.wake_word_triggered,
            phrases=self.cfg.get("wake_phrases"),
            on_status=self.app._set_status,
        )
        self.wake.start()

    def reload(self):
        self.cfg = load_config()
        if self.hotkey:
            self.hotkey.stop()
        if self.wake:
            self.wake.stop()
            self.wake = None
        if self.cfg.get("hotkey_enabled", True):
            self.hotkey = HotkeyService(
                self.cfg.get("hotkey", "ctrl+shift+c"), self.app.hotkey_listen
            )
            self.hotkey.start()
        if self.cfg.get("wake_word_enabled", True):
            _schedule(self.app, 0.4, self._start_wake)

    def shutdown(self):
        if self.hotkey:
            self.hotkey.stop()
        if self.wake:
            self.wake.stop()
        if self.tray:
            self.tray.stop()

    def update_config(self, **kwargs):
        self.cfg.update(kwargs)
        save_config(self.cfg)
        self.reload()
