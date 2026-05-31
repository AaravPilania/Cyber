"""Local API — connects React UI to CiberEngine."""

from __future__ import annotations

import re
import threading
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import load_config, save_config
from engine import CiberEngine

engine = CiberEngine()
_status = {"text": "Starting..."}
_lock = threading.Lock()
_web_mounted = False


def _status_cb(text: str):
    _status["text"] = text


engine.on_status = _status_cb


@asynccontextmanager
async def lifespan(_app: FastAPI):
    import os

    cfg = load_config()
    engine.voice_enabled = cfg.get("voice_enabled", True)
    saved_key = (cfg.get("groq_api_key") or "").strip()
    if saved_key:
        engine.set_api_key(saved_key)
    elif os.environ.get("GROQ_API_KEY", "").strip():
        engine.set_api_key(os.environ["GROQ_API_KEY"].strip())
    threading.Thread(target=engine.refresh_apps, daemon=True, name="ciber-scan").start()
    yield


app = FastAPI(title="CIBER API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class CommandBody(BaseModel):
    text: str


class ConfigBody(BaseModel):
    groq_api_key: str | None = None
    wake_word_enabled: bool | None = None
    hotkey_enabled: bool | None = None
    minimize_to_tray: bool | None = None
    start_in_tray: bool | None = None
    voice_enabled: bool | None = None


def _plain_speech(text: str) -> str:
    """Strip HTML/markup for TTS."""
    t = re.sub(r"<[^>]+>", " ", text or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t


@app.get("/api/health")
def health():
    cfg = load_config()
    base = _status["text"] or "Ready"
    wake = " · wake on" if cfg.get("wake_word_enabled", True) else ""
    if "wake" not in base.lower():
        base = f"{base}{wake}"
    from ui_vision import vision_enabled

    return {
        "ok": True,
        "app_count": engine.app_count,
        "ai_ready": engine.ai_ready,
        "vision_ready": vision_enabled() and engine.ai_ready,
        "intelligent": cfg.get("intelligent_routing", True),
        "status": base,
        "wake_word_enabled": cfg.get("wake_word_enabled", True),
    }


@app.get("/api/apps")
def list_apps():
    return {"apps": sorted(engine.installed_apps.keys())}


@app.post("/api/command")
def run_command(body: CommandBody):
    cfg = load_config()
    with _lock:
        result = engine.process(body.text)
    data = asdict(result)
    if result.action != "exit":
        data["history"] = [
            {"role": m.role, "text": m.text, "time": m.timestamp}
            for m in engine.chat_history[-40:]
        ]
    if (
        cfg.get("voice_enabled", True)
        and engine.voice_enabled
        and result.success
        and result.message
    ):
        spoken = _plain_speech(result.message)
        if spoken:
            threading.Thread(
                target=engine.speak, args=(spoken,), daemon=True
            ).start()
    return data


@app.post("/api/listen")
def listen():
    try:
        from app import pause_wake_listening, resume_wake_listening

        pause_wake_listening()
    except Exception:
        pass
    try:
        with _lock:
            text, err = engine.listen()
    finally:
        try:
            from app import resume_wake_listening

            resume_wake_listening()
        except Exception:
            pass
    return {"text": text or "", "error": err or ""}


@app.post("/api/speak")
def speak(body: CommandBody):
    threading.Thread(target=engine.speak, args=(body.text,), daemon=True).start()
    return {"ok": True}


@app.get("/api/config")
def get_config():
    cfg = load_config()
    out = dict(cfg)
    key = (out.get("groq_api_key") or "").strip()
    out["groq_api_key_set"] = bool(key)
    # Do not send the full secret to the browser; user re-enters to replace.
    out["groq_api_key"] = ""
    return out


@app.post("/api/config")
def set_config(body: ConfigBody):
    cfg = load_config()
    if body.groq_api_key is not None:
        key = (body.groq_api_key or "").strip()
        engine.set_api_key(key)
        if key:
            cfg["groq_api_key"] = key
        else:
            cfg["groq_api_key"] = ""
    if body.wake_word_enabled is not None:
        cfg["wake_word_enabled"] = body.wake_word_enabled
    if body.hotkey_enabled is not None:
        cfg["hotkey_enabled"] = body.hotkey_enabled
    if body.minimize_to_tray is not None:
        cfg["minimize_to_tray"] = body.minimize_to_tray
    if body.start_in_tray is not None:
        cfg["start_in_tray"] = body.start_in_tray
    if body.voice_enabled is not None:
        cfg["voice_enabled"] = body.voice_enabled
        engine.voice_enabled = body.voice_enabled
    save_config(cfg)
    try:
        from app import notify_config_changed
        notify_config_changed()
    except Exception:
        pass
    return cfg


@app.post("/api/apps/refresh")
def refresh_apps():
    n = engine.refresh_apps()
    return {"count": n}


def mount_ciber_html(root: str | Path) -> bool:
    """Serve ciber.html as the main UI at / (always read fresh from disk)."""
    path = Path(root) / "ciber.html"
    if not path.is_file():
        return False

    @app.get("/", include_in_schema=False)
    def ciber_index():
        html = path.read_text(encoding="utf-8")
        stamp = int(path.stat().st_mtime)
        html = html.replace(
            "<h3>CIBER Settings</h3>",
            f"<h3>CIBER Settings · build {stamp}</h3>",
            1,
        )
        from fastapi.responses import HTMLResponse

        return HTMLResponse(
            html,
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate",
                "Pragma": "no-cache",
            },
        )

    return True


def mount_web_dist(dist_path: str | Path) -> bool:
    global _web_mounted
    path = Path(dist_path)
    if not path.is_dir():
        return False
    if _web_mounted:
        return True
    app.mount("/", StaticFiles(directory=str(path), html=True), name="web")
    _web_mounted = True
    return True


def run_server(host: str = "127.0.0.1", port: int = 8765):
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    if mount_ciber_html(root):
        print(f"Serving UI from {root / 'ciber.html'}")
    elif mount_web_dist(root / "web" / "dist"):
        print("Serving React UI from web/dist")
    print("CIBER API → http://127.0.0.1:8765")
    print("Press Ctrl+C to stop.")
    run_server()
