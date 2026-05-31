"""Vision-guided UI automation for messaging apps (Groq Llama 4 Scout)."""

from __future__ import annotations

import base64
import io
import json
import os
import time
from typing import Any, Callable

import pyautogui
import pyperclip
from PIL import Image, ImageGrab

from config import load_config, save_config
from screen_agent import capture_rect, capture_screen, screen_resolution
from ui_common import focus_app, get_window_rect, norm as _norm_app

VISION_MODEL_DEFAULT = "meta-llama/llama-4-scout-17b-16e-instruct"

SEARCH_GOAL = (
    "On this screenshot ({width}x{height} desktop), automate {app}:\n"
    "1) Instagram Messages: click blue 'Send message' button (center) OR pencil new-message icon.\n"
    "2) In 'New message' dialog, type in To field: {contact}\n"
    "3) Click the first search result row (or circle on right) to select them.\n"
    "4) Click the blue 'Chat' button at the bottom.\n"
    "5) Stop when DM chat is open.\n"
    "Coordinates 0-1000 on the image."
)

SEND_GOAL = (
    "Chat with {contact} should be open in {app}. "
    "Click the message input at the bottom, paste/send this text, press Enter: {message}"
)

FULL_SEND_GOAL = (
    "On this {width}x{height} screenshot of {app}:\n"
    "1) Send message → New message → To: {contact} → select result → Chat.\n"
    "2) Type in chat: {message} → Enter.\n"
    "Coordinates 0-1000 on the image."
)


def vision_enabled() -> bool:
    cfg = load_config()
    if not cfg.get("vision_agent_enabled", True):
        return False
    return bool(os.environ.get("GROQ_API_KEY", "").strip())


def vision_model_name() -> str:
    cfg = load_config()
    return str(cfg.get("vision_model") or VISION_MODEL_DEFAULT)


def _desktop_only(app_name: str) -> bool:
    from messaging_ui import profile_for

    return bool(profile_for(app_name).get("desktop_only"))


def focus_app_window(app_name: str) -> None:
    focus_app(app_name, _desktop_only(app_name))


def get_app_window_rect(app_name: str) -> tuple[int, int, int, int] | None:
    return get_window_rect(app_name, _desktop_only(app_name))


def capture_app_screenshot(app_name: str) -> tuple[Image.Image, tuple[int, int, int, int]] | None:
    try:
        return capture_screen(app_name, _desktop_only(app_name))
    except Exception:
        return None


def _image_to_b64(img: Image.Image, max_side: int = 1536) -> str:
    w, h = img.size
    if max(w, h) > max_side:
        scale = max_side / float(max(w, h))
        img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _cache_ui_point(app_name: str, label: str, x_norm: int, y_norm: int, rect: tuple[int, int, int, int]) -> None:
    if not label or x_norm < 0 or y_norm < 0:
        return
    left, top, width, height = rect
    if width <= 0 or height <= 0:
        return
    fx = x_norm / 1000.0
    fy = y_norm / 1000.0
    cfg = load_config()
    cache = cfg.get("ui_cache", {})
    if not isinstance(cache, dict):
        cache = {}
    app_key = _norm_app(app_name) or "app"
    app_map = cache.get(app_key, {})
    if not isinstance(app_map, dict):
        app_map = {}
    app_map[label.strip().lower()[:40]] = [round(fx, 4), round(fy, 4)]
    cache[app_key] = app_map
    cfg["ui_cache"] = cache
    save_config(cfg)


def _plan_steps(
    client: Any,
    image_b64: str,
    app_name: str,
    goal: str,
) -> list[dict[str, Any]]:
    model = vision_model_name()
    w, h = screen_resolution()
    system = (
        "You are CIBER, a desktop UI automation planner for Windows messaging apps. "
        f"User display is typically {w}x{h}. "
        "Output ONLY JSON: {\"steps\":[...], \"done\": false}. "
        "Steps: "
        '{"action":"click","x":0-1000,"y":0-1000,"target":"search|top_result|chat_input"}, '
        '{"action":"type","text":"..."}, '
        '{"action":"press","key":"enter|tab|down"}, '
        '{"action":"wait","ms":500}. '
        "Coordinates are 0-1000 on the screenshot (top-left origin). "
        "Always click the visible search control before typing a name. "
        "After typing a name, click the first result OR press down then enter. "
        "Max 14 steps."
    )
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": goal},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                        },
                    ],
                },
            ],
            max_tokens=900,
            temperature=0.05,
            response_format={"type": "json_object"},
        )
        raw = (response.choices[0].message.content or "").strip()
        data = json.loads(raw)
        steps = data.get("steps", [])
        if isinstance(steps, list):
            return [s for s in steps if isinstance(s, dict)]
    except Exception:
        pass
    return []


def _screen_point(x_norm: int, y_norm: int, rect: tuple[int, int, int, int]) -> tuple[int, int]:
    left, top, width, height = rect
    x = left + int(width * max(0, min(1000, x_norm)) / 1000.0)
    y = top + int(height * max(0, min(1000, y_norm)) / 1000.0)
    return x, y


def _execute_steps(
    steps: list[dict[str, Any]],
    rect: tuple[int, int, int, int],
    app_name: str,
) -> None:
    pyautogui.FAILSAFE = True
    for step in steps:
        action = str(step.get("action", "")).lower()
        if action == "wait":
            time.sleep(max(0.05, int(step.get("ms", 300)) / 1000.0))
            continue
        if action == "click":
            x = int(step.get("x", 500))
            y = int(step.get("y", 500))
            px, py = _screen_point(x, y, rect)
            pyautogui.click(px, py)
            label = str(step.get("target") or step.get("label") or "")
            if label:
                _cache_ui_point(app_name, label, x, y, rect)
            time.sleep(0.4)
            continue
        if action == "type":
            text = str(step.get("text", ""))
            if not text:
                continue
            pyperclip.copy(text)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.25)
            continue
        if action == "press":
            key = str(step.get("key", "enter")).lower()
            pyautogui.press(key)
            time.sleep(0.18)
            continue
        if action == "hotkey":
            keys = step.get("keys") or []
            if isinstance(keys, list) and keys:
                pyautogui.hotkey(*[str(k) for k in keys])
                time.sleep(0.15)


def _run_vision_on_rect(
    client: Any,
    app_name: str,
    goal: str,
    rect: tuple[int, int, int, int],
    img,
    on_status: Callable[[str], None] | None,
    rounds: int,
) -> tuple[bool, str | None]:
    status = on_status or (lambda _s: None)
    for round_idx in range(rounds):
        status(f"Screen scan ({round_idx + 1}/{rounds})…")
        steps = _plan_steps(client, _image_to_b64(img), app_name, goal)
        if not steps:
            time.sleep(0.5)
            img, rect = capture_screen(app_name, _desktop_only(app_name))
            continue
        _execute_steps(steps, rect, app_name)
        time.sleep(0.9)
        if any(
            s.get("action") == "press" and str(s.get("key", "")).lower() == "enter"
            for s in steps
        ):
            return True, None
        img, rect = capture_screen(app_name, _desktop_only(app_name))
    return False, "vision could not complete steps on screen"


def _run_vision_task(
    client: Any,
    app_name: str,
    goal: str,
    on_status: Callable[[str], None] | None = None,
) -> tuple[bool, str | None]:
    cfg = load_config()
    max_rounds = int(cfg.get("vision_max_rounds", 4))
    focus_app_window(app_name)
    time.sleep(0.4)
    captured = capture_app_screenshot(app_name)
    if not captured:
        return False, "could not capture screen"
    img, rect = captured
    return _run_vision_on_rect(client, app_name, goal, rect, img, on_status, max_rounds)


def vision_search_contact_fullscreen(
    client: Any,
    app_name: str,
    contact: str,
    on_status: Callable[[str], None] | None = None,
) -> tuple[bool, str | None]:
    w, h = screen_resolution()
    goal = SEARCH_GOAL.format(width=w, height=h, app=app_name, contact=contact)
    return _run_vision_task(client, app_name, goal, on_status)


def vision_send_message_fullscreen(
    client: Any,
    app_name: str,
    contact: str,
    message: str,
    on_status: Callable[[str], None] | None = None,
) -> tuple[bool, str | None]:
    w, h = screen_resolution()
    goal = FULL_SEND_GOAL.format(
        width=w, height=h, app=app_name, contact=contact, message=message
    )
    ok, err = _run_vision_task(client, app_name, goal, on_status)
    if ok:
        return True, None
    ok2, err2 = vision_search_contact_fullscreen(client, app_name, contact, on_status)
    if not ok2:
        return False, err or err2
    goal2 = SEND_GOAL.format(contact=contact, app=app_name, message=message)
    return _run_vision_task(client, app_name, goal2, on_status)


def vision_search_contact(
    client: Any,
    app_name: str,
    contact: str,
    on_status: Callable[[str], None] | None = None,
) -> tuple[bool, str | None]:
    return vision_search_contact_fullscreen(client, app_name, contact, on_status)


def vision_send_message(
    client: Any,
    app_name: str,
    contact: str,
    message: str,
    on_status: Callable[[str], None] | None = None,
) -> tuple[bool, str | None]:
    return vision_send_message_fullscreen(
        client, app_name, contact, message, on_status
    )
