"""Full-screen / 1080p calibrated UI automation for messaging apps."""

from __future__ import annotations

import time
from typing import Any, Callable

import pyautogui
import pyperclip
from PIL import ImageGrab

from config import load_config
from ui_common import focus_app, get_window_rect, is_app_active, norm, paste_text, save_cached_point

# Calibrated for 1920x1080, app maximized (window-relative fractions).
UI_1080P: dict[str, dict[str, tuple[float, float]]] = {
    "instagram": {
        "send_message_btn": (0.58, 0.56),
        "search_box": (0.50, 0.16),
        "top_result": (0.44, 0.28),
        "chat_input": (0.65, 0.945),
    },
    "telegram": {
        "search_box": (0.22, 0.06),
        "top_result": (0.22, 0.14),
        "chat_input": (0.55, 0.92),
    },
    "discord": {
        "search_box": (0.28, 0.07),
        "top_result": (0.22, 0.22),
        "chat_input": (0.58, 0.93),
    },
    "slack": {
        "search_box": (0.25, 0.06),
        "top_result": (0.20, 0.18),
        "chat_input": (0.55, 0.92),
    },
    "teams": {
        "search_box": (0.30, 0.08),
        "top_result": (0.25, 0.20),
        "chat_input": (0.50, 0.90),
    },
    "messenger": {
        "search_box": (0.20, 0.08),
        "top_result": (0.20, 0.17),
        "chat_input": (0.52, 0.91),
    },
    "signal": {
        "search_box": (0.18, 0.08),
        "top_result": (0.18, 0.17),
        "chat_input": (0.52, 0.90),
    },
    "default": {
        "search_box": (0.35, 0.08),
        "top_result": (0.35, 0.18),
        "chat_input": (0.50, 0.90),
    },
}


def screen_resolution() -> tuple[int, int]:
    cfg = load_config()
    res = cfg.get("display_resolution")
    if isinstance(res, (list, tuple)) and len(res) == 2:
        return int(res[0]), int(res[1])
    try:
        return pyautogui.size()
    except Exception:
        return 1920, 1080


def capture_rect(app_name: str, desktop_only: bool = False) -> tuple[int, int, int, int]:
    """Prefer maximized app window; fall back to full primary monitor."""
    focus_app(app_name, desktop_only)
    time.sleep(0.3)
    rect = get_window_rect(app_name, desktop_only)
    if rect and rect[2] >= 900 and rect[3] >= 700:
        return rect
    w, h = screen_resolution()
    return (0, 0, w, h)


def capture_screen(app_name: str, desktop_only: bool = False):
    rect = capture_rect(app_name, desktop_only)
    left, top, width, height = rect
    img = ImageGrab.grab(bbox=(left, top, left + width, top + height))
    return img, rect


def _ui_map(app_name: str) -> dict[str, tuple[float, float]]:
    key = norm(app_name)
    for name, pts in UI_1080P.items():
        if name == "default":
            continue
        if name in key or key == name:
            return pts
    return UI_1080P["default"]


def _click_frac(rect: tuple[int, int, int, int], fx: float, fy: float) -> None:
    left, top, width, height = rect
    pyautogui.click(left + int(width * fx), top + int(height * fy))


def _type_in_search(rect: tuple[int, int, int, int], contact: str, pts: dict) -> None:
    _click_frac(rect, *pts["search_box"])
    time.sleep(0.4)
    pyautogui.hotkey("ctrl", "a")
    pyautogui.press("backspace")
    paste_text(contact)
    time.sleep(1.0)


def calibrated_search(
    app_name: str,
    contact: str,
    desktop_only: bool = False,
) -> tuple[bool, str | None]:
    """1080p-tuned: search field → type name → click top result."""
    try:
        pyautogui.FAILSAFE = True
        pts = _ui_map(app_name)
        rect = capture_rect(app_name, desktop_only)
        focus_app(app_name, desktop_only)
        time.sleep(0.35)

        if norm(app_name) == "instagram":
            from instagram_flow import instagram_compose_flow

            ok, err = instagram_compose_flow(rect, contact, message=None)
            if ok:
                return True, None
            return False, err or f"could not open chat for {contact}"

        _type_in_search(rect, contact, pts)
        save_cached_point(app_name, "search_box", pts["search_box"][0], pts["search_box"][1])

        _click_frac(rect, *pts["top_result"])
        time.sleep(0.9)
        save_cached_point(app_name, "top_result", pts["top_result"][0], pts["top_result"][1])

        if is_app_active(app_name, desktop_only):
            return True, None
        return False, f"could not open chat for {contact}"
    except Exception as exc:
        return False, str(exc)


def calibrated_send(
    app_name: str,
    message: str,
    desktop_only: bool = False,
) -> tuple[bool, str | None]:
    try:
        pts = _ui_map(app_name)
        rect = capture_rect(app_name, desktop_only)
        _click_frac(rect, *pts["chat_input"])
        time.sleep(0.3)
        paste_text(message)
        time.sleep(0.15)
        pyautogui.press("enter")
        time.sleep(0.35)
        save_cached_point(app_name, "chat_input", pts["chat_input"][0], pts["chat_input"][1])
        return True, None
    except Exception as exc:
        return False, str(exc)


def screen_search_contact(
    app_name: str,
    contact: str,
    *,
    ai_client: Any = None,
    on_status: Callable[[str], None] | None = None,
) -> tuple[bool, str | None]:
    """Full-screen vision scan, then 1080p calibrated clicks."""
    from messaging_ui import profile_for
    from ui_vision import vision_enabled, vision_search_contact_fullscreen

    status = on_status or (lambda _s: None)
    desktop_only = bool(profile_for(app_name).get("desktop_only"))

    if ai_client and vision_enabled():
        status("Scanning screen for search…")
        ok, err = vision_search_contact_fullscreen(
            ai_client, app_name, contact, on_status
        )
        if ok:
            return True, None

    status("1080p UI map…")
    return calibrated_search(app_name, contact, desktop_only)


def screen_send_message(
    app_name: str,
    contact: str,
    message: str,
    *,
    ai_client: Any = None,
    on_status: Callable[[str], None] | None = None,
) -> tuple[bool, str | None]:
    from messaging_ui import profile_for
    from ui_vision import vision_enabled, vision_send_message_fullscreen

    desktop_only = bool(profile_for(app_name).get("desktop_only"))
    ok, err = screen_search_contact(
        app_name, contact, ai_client=ai_client, on_status=on_status
    )
    if not ok:
        if ai_client and vision_enabled():
            return vision_send_message_fullscreen(
                ai_client, app_name, contact, message, on_status
            )
        return False, err

    on_status = on_status or (lambda _s: None)
    on_status("Sending message…")
    ok2, err2 = calibrated_send(app_name, message, desktop_only)
    if ok2:
        return True, None
    if ai_client and vision_enabled():
        from ui_vision import vision_send_message_fullscreen
        return vision_send_message_fullscreen(
            ai_client, app_name, contact, message, on_status
        )
    return False, err2
