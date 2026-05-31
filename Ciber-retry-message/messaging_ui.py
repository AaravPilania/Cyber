"""Unified reliable messaging automation for every supported app."""

from __future__ import annotations

import time
from typing import Any, Callable

import pyautogui

from ui_common import (
    clear_field,
    click_fraction,
    focus_app,
    get_cached_point,
    get_window_rect,
    is_app_active,
    norm,
    paste_text,
    save_cached_point,
    uia_search_contact,
    uia_send_message,
)
from config import load_config
from ui_vision import vision_enabled, vision_search_contact, vision_send_message

# Per-app tuning: shortcuts, waits, desktop-only (no browser).
APP_PROFILES: dict[str, dict[str, Any]] = {
    "whatsapp": {
        "desktop_only": False,
        "startup_wait": 2.8,
        "shortcuts": [
            ("ctrl", "n"),
            ("ctrl", "k"),
            ("ctrl", "f"),
            ("ctrl", "e"),
        ],
        "select_first": True,
    },
    "instagram": {
        "desktop_only": True,
        "startup_wait": 4.0,
        "shortcuts": [],
        "select_first": True,
        # Instagram: UIA/vision before useless keyboard; verify specialist result.
        "search_pipeline": ["specialist", "screen_scan", "uia", "vision", "cache"],
        "verify_specialist": True,
    },
    "telegram": {
        "desktop_only": False,
        "startup_wait": 2.2,
        "shortcuts": [("ctrl", "k"), ("ctrl", "f")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
    "discord": {
        "desktop_only": False,
        "startup_wait": 2.4,
        "shortcuts": [("ctrl", "k"), ("ctrl", "f")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
    "slack": {
        "desktop_only": False,
        "startup_wait": 2.2,
        "shortcuts": [("ctrl", "k"), ("ctrl", "f")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
    "teams": {
        "desktop_only": False,
        "startup_wait": 2.5,
        "shortcuts": [("ctrl", "e"), ("ctrl", "f"), ("ctrl", "k")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
    "messenger": {
        "desktop_only": False,
        "startup_wait": 2.5,
        "shortcuts": [("ctrl", "k"), ("ctrl", "f")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
    "signal": {
        "desktop_only": False,
        "startup_wait": 2.2,
        "shortcuts": [("ctrl", "k"), ("ctrl", "f")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
    "viber": {
        "desktop_only": False,
        "startup_wait": 2.2,
        "shortcuts": [("ctrl", "f"), ("ctrl", "k")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
    "skype": {
        "desktop_only": False,
        "startup_wait": 2.2,
        "shortcuts": [("ctrl", "f"), ("ctrl", "e")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
    "line": {
        "desktop_only": False,
        "startup_wait": 2.2,
        "shortcuts": [("ctrl", "f")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
    "snapchat": {
        "desktop_only": False,
        "startup_wait": 2.5,
        "shortcuts": [("ctrl", "f")],
        "select_first": True,
        "search_pipeline": ["screen_scan", "keyboard", "uia", "vision", "cache"],
    },
}

DEFAULT_PROFILE = {
    "desktop_only": False,
    "startup_wait": 2.0,
    "shortcuts": [("ctrl", "k"), ("ctrl", "f"), ("ctrl", "e")],
    "select_first": True,
}


def profile_for(app_name: str) -> dict[str, Any]:
    key = norm(app_name)
    for name, prof in APP_PROFILES.items():
        if name in key or key == name:
            return {**DEFAULT_PROFILE, **prof}
    return dict(DEFAULT_PROFILE)


SearchSpecialistFn = Callable[[str, str], tuple[bool, str | None] | None]
SendSpecialistFn = Callable[[str, str, str], tuple[bool, str | None] | None]


def _try_specialist(
    specialist: SearchSpecialistFn | None, app_name: str, contact: str
) -> tuple[bool, str | None] | None:
    if not specialist:
        return None
    try:
        result = specialist(app_name, contact)
        if result is None:
            return None
        return result
    except Exception as exc:
        return False, str(exc)


def cached_search(app_name: str, contact: str) -> tuple[bool, str | None]:
    prof = profile_for(app_name)
    desktop_only = bool(prof.get("desktop_only"))
    rect = get_window_rect(app_name, desktop_only)
    if not rect:
        return False, "no window for cached search"
    pt = get_cached_point(app_name, "search_box", "dm_search_box", "dm_search")
    if not pt:
        return False, "no cached search point"
    try:
        pyautogui.FAILSAFE = True
        focus_app(app_name, desktop_only)
        click_fraction(rect, pt[0], pt[1])
        time.sleep(0.35)
        clear_field()
        paste_text(contact)
        time.sleep(0.85)
        if prof.get("select_first"):
            pyautogui.press("down")
            time.sleep(0.12)
        pyautogui.press("enter")
        time.sleep(0.5)
        if is_app_active(app_name, desktop_only):
            return True, None
        return False, "cached search did not stick"
    except Exception as exc:
        return False, str(exc)


def keyboard_search(app_name: str, contact: str) -> tuple[bool, str | None]:
    prof = profile_for(app_name)
    desktop_only = bool(prof.get("desktop_only"))
    shortcuts = prof.get("shortcuts") or DEFAULT_PROFILE["shortcuts"]
    if not shortcuts:
        return False, "keyboard search not configured"
    try:
        pyautogui.FAILSAFE = True
        focus_app(app_name, desktop_only)
        last_err = "keyboard search failed"
        for attempt in range(3):
            for combo in shortcuts:
                focus_app(app_name, desktop_only)
                pyautogui.hotkey(*combo)
                time.sleep(0.4)
                clear_field()
                paste_text(contact)
                time.sleep(0.55)
                if prof.get("select_first"):
                    pyautogui.press("down")
                    time.sleep(0.12)
                pyautogui.press("enter")
                time.sleep(0.55)
                if is_app_active(app_name, desktop_only):
                    rect = get_window_rect(app_name, desktop_only)
                    if rect:
                        save_cached_point(app_name, "search_box", 0.22, 0.10)
                    return True, None
                last_err = f"could not open chat in {app_name}"
            time.sleep(0.6 + attempt * 0.3)
        return False, last_err
    except Exception as exc:
        return False, str(exc)


def generic_send_text(app_name: str, message: str) -> tuple[bool, str | None]:
    prof = profile_for(app_name)
    desktop_only = bool(prof.get("desktop_only"))
    ok, err = uia_send_message(app_name, message, desktop_only)
    if ok:
        return True, None
    try:
        pyautogui.FAILSAFE = True
        focus_app(app_name, desktop_only)
        paste_text(message)
        time.sleep(0.12)
        pyautogui.press("enter")
        time.sleep(0.35)
        if is_app_active(app_name, desktop_only):
            return True, None
        return False, err or "could not confirm message send"
    except Exception as exc:
        return False, str(exc)


def _search_step(
    step: str,
    app_name: str,
    contact: str,
    *,
    specialist: SearchSpecialistFn | None,
    ai_client: Any,
    on_status: Callable[[str], None],
    desktop_only: bool,
    verify_specialist: bool,
) -> tuple[bool, str | None, str] | None:
    if step == "specialist":
        spec = _try_specialist(specialist, app_name, contact)
        if spec is None:
            return None
        ok, err = spec
        if ok and verify_specialist:
            from ui_common import has_active_chat

            if not has_active_chat(app_name, desktop_only):
                return None
        if ok:
            return True, None, "specialist"
        return None
    if step == "keyboard":
        ok, err = keyboard_search(app_name, contact)
        return (ok, err, "keyboard") if ok else None
    if step == "uia":
        ok, err = uia_search_contact(app_name, contact, desktop_only)
        return (ok, err, "uia") if ok else None
    if step == "cache":
        ok, err = cached_search(app_name, contact)
        return (ok, err, "cache") if ok else None
    if step == "screen_scan" and load_config().get("screen_scan_enabled", True):
        from screen_agent import screen_search_contact

        ok, err = screen_search_contact(
            app_name, contact, ai_client=ai_client, on_status=on_status
        )
        return (ok, err, "screen_scan") if ok else None
    if step == "vision" and ai_client and vision_enabled():
        ok, err = vision_search_contact(ai_client, app_name, contact, on_status)
        return (ok, err, "vision") if ok else (False, err, "vision")
    return None


def run_search_pipeline(
    app_name: str,
    contact: str,
    *,
    specialist: SearchSpecialistFn | None = None,
    ai_client: Any = None,
    on_status: Callable[[str], None] | None = None,
) -> tuple[bool, str | None, str]:
    """Per-app ordered search: specialist → UIA → vision → cache → keyboard."""
    status = on_status or (lambda _s: None)
    prof = profile_for(app_name)
    desktop_only = bool(prof.get("desktop_only"))
    verify = bool(prof.get("verify_specialist"))
    order = prof.get("search_pipeline") or [
        "screen_scan", "keyboard", "uia", "cache", "vision",
    ]
    labels = {
        "specialist": "App flow…",
        "screen_scan": "Scanning screen for search…",
        "keyboard": "Searching with shortcuts…",
        "uia": "Searching with UI automation…",
        "cache": "Trying saved position…",
        "vision": "Vision assist…",
    }
    last_err: str | None = None

    for step in order:
        label = labels.get(step, f"{step}…")
        if step != "specialist":
            status(label)
        result = _search_step(
            step,
            app_name,
            contact,
            specialist=specialist,
            ai_client=ai_client,
            on_status=on_status,
            desktop_only=desktop_only,
            verify_specialist=verify,
        )
        if result is None:
            continue
        ok, err, method = result
        if ok:
            return True, None, method
        last_err = err or last_err
        if step == "vision":
            return False, err or last_err, "vision"

    return False, last_err or "all search methods failed", "failed"


def run_send_pipeline(
    app_name: str,
    contact: str,
    message: str,
    *,
    specialist_send: SendSpecialistFn | None = None,
    specialist_search: SearchSpecialistFn | None = None,
    ai_client: Any = None,
    on_status: Callable[[str], None] | None = None,
) -> tuple[bool, str | None, str]:
    """App-specific send → search tiers → compose → vision."""
    status = on_status or (lambda _s: None)
    last_err: str | None = None

    if specialist_send:
        try:
            result = specialist_send(app_name, contact, message)
        except Exception as exc:
            result = (False, str(exc))
        if result is not None:
            ok, err = result
            if ok:
                return True, None, "specialist"
            last_err = err

    ok, err, method = run_search_pipeline(
        app_name,
        contact,
        specialist=specialist_search,
        ai_client=ai_client,
        on_status=on_status,
    )
    if not ok:
        if load_config().get("screen_scan_enabled", True):
            from screen_agent import screen_send_message

            status("Full-screen send…")
            ok2, err2 = screen_send_message(
                app_name, contact, message, ai_client=ai_client, on_status=on_status
            )
            if ok2:
                return True, None, "screen_scan"
        if ai_client and vision_enabled():
            status("Vision assist…")
            ok2, err2 = vision_send_message(ai_client, app_name, contact, message, on_status)
            if ok2:
                return True, None, "vision"
            return False, err2 or err or last_err, "vision"
        return False, err or last_err, method

    status("Sending message…")
    ok, err = generic_send_text(app_name, message)
    if ok:
        return True, None, method or "generic"

    if ai_client and vision_enabled():
        status("Vision assist…")
        ok2, err2 = vision_send_message(ai_client, app_name, contact, message, on_status)
        if ok2:
            return True, None, "vision"
        return False, err2 or err or last_err, "vision"

    return False, err or last_err or "send failed", method or "failed"


def startup_wait(app_name: str) -> float:
    return float(profile_for(app_name).get("startup_wait", 2.0))
