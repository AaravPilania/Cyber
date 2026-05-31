"""Launch CIBER React UI + GhostCursor in a desktop window."""

from __future__ import annotations

import json
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "web" / "dist"
DEFAULT_PORT = 8765


def api_url(port: int) -> str:
    return f"http://127.0.0.1:{port}"


def check_api(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"{api_url(port)}/api/health", timeout=2) as resp:
            data = json.loads(resp.read().decode())
            return bool(data.get("ok"))
    except (urllib.error.URLError, OSError, json.JSONDecodeError, TimeoutError):
        return False


def wait_for_api(port: int, seconds: float = 12.0) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        if check_api(port):
            return True
        time.sleep(0.2)
    return False


def start_api_thread(port: int) -> None:
    from server import mount_web_dist, run_server

    if DIST.is_dir():
        mount_web_dist(DIST)

    def _run():
        run_server(port=port)

    threading.Thread(target=_run, daemon=True, name="ciber-api").start()


def open_window(url: str) -> None:
    try:
        import webview

        print("Opening CIBER window…")
        webview.create_window(
            "CIBER — AI Desktop Assistant",
            url,
            width=1220,
            height=760,
            min_size=(980, 620),
        )
        webview.start()
        return
    except ImportError:
        print("pywebview not installed.")
    except Exception as exc:
        print(f"Native window failed: {exc}")

    print(f"Opening in browser: {url}")
    webbrowser.open(url)
    print("Press Ctrl+C to stop the server.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopped.")


def run_web_app(port: int = DEFAULT_PORT) -> None:
    print("=" * 50)
    print("  CIBER — Web UI (GhostCursor + LogoLoop)")
    print("=" * 50)

    if not DIST.is_dir():
        print("\nWeb build missing. Run first:")
        print("  cd web")
        print("  npm install")
        print("  npm run build")
        print("\nDev mode instead:")
        print("  Terminal 1: python server.py")
        print("  Terminal 2: cd web && npm run dev")
        sys.exit(1)

    url = api_url(port)

    if check_api(port):
        print(f"\nUsing API already running on port {port}")
    else:
        print(f"\nStarting API on port {port}…")
        start_api_thread(port)
        if not wait_for_api(port):
            print(f"\nERROR: API did not start on port {port}.")
            print("Port may be in use. Close other CIBER/server windows, then retry.")
            print("Or run only:  python server.py")
            sys.exit(1)
        print("API ready.")

    print(f"\nUI: {url}\n")
    open_window(url)


if __name__ == "__main__":
    run_web_app()
