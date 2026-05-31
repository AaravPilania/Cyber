"""
CIBER unified desktop app — cinematic HTML UI + Python engine + tray + wake word.
"""

from __future__ import annotations

import json
import sys
import threading
import time
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from config import load_config, save_config
from desktop import DesktopServices

ROOT = Path(__file__).resolve().parent
DEFAULT_PORT = 8765
_controller = None


def notify_config_changed() -> None:
    global _controller
    if _controller and _controller.desktop:
        _controller.cfg = load_config()
        _controller.desktop.reload()


def pause_wake_listening() -> None:
    global _controller
    if _controller and _controller.desktop and _controller.desktop.wake:
        _controller.desktop.wake.set_hold(True)
    if _controller:
        _controller._listening = True


def resume_wake_listening() -> None:
    global _controller
    if _controller:
        _controller._listening = False
    if _controller and _controller.desktop and _controller.desktop.wake:
        _controller.desktop.wake.set_hold(False)


def api_url(port: int) -> str:
    return f"http://127.0.0.1:{port}"


def check_api(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"{api_url(port)}/api/health", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            return bool(data.get("ok"))
    except (urllib.error.URLError, OSError, json.JSONDecodeError, TimeoutError):
        return False


def is_ciber_api(port: int) -> bool:
    """True if port serves our FastAPI (not an old/stale process)."""
    try:
        with urllib.request.urlopen(f"{api_url(port)}/api/health", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            return bool(data.get("ok")) and "wake_word_enabled" in data
    except (urllib.error.URLError, OSError, json.JSONDecodeError, TimeoutError):
        return False


def refresh_apps_remote(port: int) -> None:
    try:
        req = urllib.request.Request(
            f"{api_url(port)}/api/apps/refresh",
            method="POST",
            data=b"",
        )
        urllib.request.urlopen(req, timeout=120)
    except Exception:
        pass


def wait_for_api(port: int, seconds: float = 15.0) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        if check_api(port):
            return True
        time.sleep(0.2)
    return False


def _pid_on_port(port: int) -> int | None:
    try:
        proc = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    target = f"127.0.0.1:{port}"
    for line in proc.stdout.splitlines():
        line = line.strip()
        if "LISTENING" not in line or target not in line:
            continue
        parts = line.split()
        if not parts:
            continue
        try:
            return int(parts[-1])
        except ValueError:
            continue
    return None


def stop_api_on_port(port: int) -> bool:
    pid = _pid_on_port(port)
    if not pid:
        return False
    try:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/F"],
            capture_output=True,
            text=True,
            timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return True
    except Exception:
        return False


def start_api(port: int) -> None:
    from server import mount_ciber_html, run_server

    mount_ciber_html(ROOT)

    def _run():
        run_server(port=port)

    threading.Thread(target=_run, daemon=True, name="ciber-api").start()


class CiberController:
    """Bridge between pywebview UI, tray, hotkey, and wake word."""

    def __init__(self, port: int = DEFAULT_PORT):
        self.port = port
        self.window = None
        self._hidden = False
        self._listening = False
        self._processing_command = False
        self.cfg = load_config()
        self.desktop: DesktopServices | None = None
        self._quit = False

    def _set_status(self, text: str) -> None:
        if not self.window:
            return
        try:
            safe = json.dumps(text)
            self.window.evaluate_js(f"window.ciberSetStatus&&ciberSetStatus({safe})")
        except Exception:
            pass

    def show_window(self) -> None:
        self._hidden = False
        if self.window:
            try:
                self.window.show()
                self.window.restore()
            except Exception:
                pass
            self._set_status(self._ready_status())
            try:
                self.window.evaluate_js("window.ciberOnShow&&ciberOnShow()")
            except Exception:
                pass

    def hide_window(self) -> None:
        self._hidden = True
        if self.window:
            try:
                self.window.hide()
            except Exception:
                pass

    def quit_app(self) -> None:
        if self._quit:
            return
        self._quit = True
        if self.desktop:
            self.desktop.shutdown()
        try:
            import webview

            for w in webview.windows:
                w.destroy()
        except Exception:
            pass
        os_exit(0)

    def _ready_status(self) -> str:
        try:
            with urllib.request.urlopen(
                f"{api_url(self.port)}/api/health", timeout=2
            ) as resp:
                data = json.loads(resp.read().decode())
                n = data.get("app_count", 0)
                wake = " · wake on" if self.cfg.get("wake_word_enabled", True) else ""
                return f"Ready · {n} apps{wake}"
        except Exception:
            return "Ready"

    def hotkey_listen(self) -> None:
        self.show_window()
        self._trigger_listen(notify=False)

    def wake_word_triggered(self, command: str | None = None) -> None:
        self.show_window()
        if self.desktop and self.desktop.tray:
            self.desktop.tray.notify(
                "CIBER",
                f"Command: {command}" if command else "Wake word — listening…",
            )
        if command:
            self._run_voice_command(command)
        elif self.cfg.get("auto_listen_on_wake", True):
            self._trigger_listen(notify=True)
        else:
            self._set_status("Wake word detected")

    def _run_voice_command(self, text: str) -> None:
        if not self.window:
            return
        safe = json.dumps(text)
        try:
            self.window.evaluate_js(
                f"window.ciberSendVoice&&ciberSendVoice({safe})"
            )
        except Exception:
            pass

    def _trigger_listen(self, notify: bool = False) -> None:
        if self._listening or not self.window:
            return
        self._listening = True
        try:
            self.window.evaluate_js("window.ciberListen&&ciberListen()")
        except Exception:
            self._listening = False

    def listen_done(self) -> None:
        self._listening = False

    def setup_desktop(self) -> None:
        self.desktop = DesktopServices(self)
        self.desktop.setup()

    def on_window_loaded(self) -> None:
        try:
            self.setup_desktop()
        except Exception as exc:
            print(f"Desktop services error: {exc}")
        threading.Thread(
            target=refresh_apps_remote, args=(self.port,), daemon=True
        ).start()
        # Only hide on launch when explicitly started with --tray
        if getattr(self, "_launch_hidden", False):
            threading.Timer(1.2, self.hide_window).start()


def os_exit(code: int = 0) -> None:
    sys.exit(code)


class WindowApi:
    def __init__(self, ctrl: CiberController):
        self._ctrl = ctrl

    def show(self) -> None:
        self._ctrl.show_window()

    def maximize(self) -> None:
        w = self._ctrl.window
        if not w:
            return
        try:
            w.maximize()
        except Exception:
            pass

    def toggle_fullscreen(self) -> None:
        w = self._ctrl.window
        if not w:
            return
        try:
            w.toggle_fullscreen()
        except Exception:
            pass

    def hide(self) -> None:
        self._ctrl.hide_window()
        if self._ctrl.desktop and self._ctrl.desktop.tray:
            self._ctrl.desktop.tray.notify(
                "CIBER", "Running in the tray. Say “hey ciber” or use Ctrl+Shift+C."
            )

    def close(self) -> None:
        if self._ctrl.cfg.get("minimize_to_tray", True):
            self.hide()
        else:
            self._ctrl.quit_app()

    def quit(self) -> None:
        self._ctrl.quit_app()

    def listen_done(self) -> None:
        self._ctrl.listen_done()


def run_app(port: int = DEFAULT_PORT) -> None:
    global _controller
    print("=" * 52)
    print("  CIBER — Desktop Assistant")
    print("  Tray · Wake word · Neural UI")
    print("=" * 52)

    cfg = load_config()
    changed = False
    if not cfg.get("wake_word_enabled", True):
        cfg["wake_word_enabled"] = True
        changed = True
    # Window should stay open after splash (only --tray hides on launch)
    if cfg.get("start_in_tray"):
        cfg["start_in_tray"] = False
        changed = True
    if changed:
        save_config(cfg)

    if is_ciber_api(port):
        # Always refresh local engine process so new code is picked up.
        print(f"\nRestarting CIBER engine on port {port} to apply latest changes…")
        stop_api_on_port(port)
        time.sleep(0.5)
        start_api(port)
        if not wait_for_api(port):
            print(f"ERROR: API did not restart on {port}.")
            sys.exit(1)
        threading.Thread(
            target=refresh_apps_remote, args=(port,), daemon=True
        ).start()
    elif check_api(port):
        print(f"\nERROR: Port {port} is used by another program (not CIBER).")
        print("Close it, then run:  python main.py")
        sys.exit(1)
    else:
        print(f"\nStarting engine on port {port}…")
        start_api(port)
        if not wait_for_api(port):
            print(f"ERROR: API did not start on {port}.")
            sys.exit(1)
        print("Engine ready.")
        threading.Thread(
            target=refresh_apps_remote, args=(port,), daemon=True
        ).start()

    base = api_url(port)
    html_path = ROOT / "ciber.html"
    if not html_path.is_file():
        print(f"ERROR: Missing {html_path}")
        sys.exit(1)
    build_stamp = int(html_path.stat().st_mtime)
    ui_url = f"{base}/?build={build_stamp}"

    ctrl = CiberController(port=port)
    ctrl._launch_hidden = "--tray" in sys.argv
    _controller = ctrl

    try:
        import webview
    except ImportError:
        print("Install pywebview: pip install pywebview")
        import webbrowser

        webbrowser.open(base)
        print("Opened in browser. Tray/wake require pywebview.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        return

    print(f"\nUI: {ui_url}")
    print(f"     (file {html_path}, build {build_stamp})")
    print("     Settings must show “CIBER Settings · build …” and Groq API key.\n")

    def on_loaded():
        ctrl.on_window_loaded()

    ctrl.window = webview.create_window(
        "CIBER — Cognitive Intelligence Beyond Every Reality",
        ui_url,
        width=1280,
        height=800,
        min_size=(960, 640),
        background_color="#000000",
        frameless=True,
        easy_drag=False,
        js_api=WindowApi(ctrl),
    )
    webview.start(on_loaded)
    ctrl.quit_app()


if __name__ == "__main__":
    run_app()
