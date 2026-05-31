"""CIBER user settings (hotkey, wake word, tray)."""

from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULTS = {
    "hotkey_enabled": True,
    "hotkey": "ctrl+shift+c",
    "wake_word_enabled": True,
    "wake_phrases": [
        "hey ciber", "ok ciber", "hi ciber", "a ciber", "ciber",
        "hey cyber", "ok cyber", "cyber",
    ],
    "start_in_tray": False,
    "minimize_to_tray": True,
    "auto_listen_on_wake": True,
    "auto_listen_on_hotkey": True,
    "voice_enabled": True,
    "groq_api_key": "",
    "display_resolution": [1920, 1080],
    "screen_scan_enabled": True,
    "contacts": {},
    "instagram_contacts": {},
    # Optional UI click tuning for Instagram desktop (fractions of app window).
    # 1920×1080 — Send message → New message dialog → Chat → send.
    "instagram_ui": {
        "messages_icon": [0.017, 0.391],
        "send_message_btn": [0.586, 0.580],
        "new_message_icon": [0.218, 0.070],
        "new_msg_to_field": [0.50, 0.26],
        "new_msg_result": [0.44, 0.32],
        "new_msg_select_circle": [0.72, 0.32],
        "new_msg_chat_btn": [0.50, 0.77],
        "chat_input": [0.65, 0.945],
    },
    # Learned click positions per app (search_box, chat_input) — filled automatically.
    # Vision agent (Groq Llama 4 Scout) — last resort when keyboard/UIA fail.
    # Natural-language routing (LLM + offline rules) before rigid regex.
    "intelligent_routing": True,
    "vision_agent_enabled": True,
    "vision_model": "meta-llama/llama-4-scout-17b-16e-instruct",
    "vision_max_rounds": 3,
    "ui_cache": {},
}


def config_dir() -> Path:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = Path(base) / "CIBER"
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_path() -> Path:
    return config_dir() / "config.json"


def load_config() -> dict:
    path = config_path()
    if not path.exists():
        return dict(DEFAULTS)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        merged = dict(DEFAULTS)
        merged.update(data)
        return merged
    except (json.JSONDecodeError, OSError):
        return dict(DEFAULTS)


def save_config(data: dict) -> None:
    merged = dict(DEFAULTS)
    merged.update(data)
    config_path().write_text(json.dumps(merged, indent=2), encoding="utf-8")
