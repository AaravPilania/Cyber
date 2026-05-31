"""Shared window focus, clipboard typing, and UI Automation helpers."""

from __future__ import annotations

import re
import time
from typing import Callable

import pyautogui
import pyperclip

from config import load_config, save_config

try:
    import pygetwindow as gw
except Exception:
    gw = None

_BROWSER_HINTS = ("chrome", "edge", "firefox", "mozilla", "opera", "brave")
SEARCH_FIELD_HINTS = (
    "search", "find", "filter", "query", "to:", "recipient", "compose",
    "new message", "new chat", "people", "lookup",
)
COMPOSE_FIELD_HINTS = (
    "message", "type a", "write a", "send a", "reply", "compose", "say",
    "text", "chat",
)


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def is_browser_title(title: str) -> bool:
    low = norm(title)
    return any(b in low for b in _BROWSER_HINTS)


def app_keywords(app_name: str) -> list[str]:
    key = norm(app_name)
    aliases = {
        "whatsapp": ["whatsapp", "wa"],
        "instagram": ["instagram"],
        "telegram": ["telegram"],
        "discord": ["discord"],
        "messenger": ["messenger", "facebook"],
        "signal": ["signal"],
        "teams": ["teams", "microsoft teams"],
        "slack": ["slack"],
        "viber": ["viber"],
        "skype": ["skype"],
        "line": ["line"],
        "snapchat": ["snapchat"],
    }
    for canon, words in aliases.items():
        if key == canon or key in words:
            return words
    return [key] if key else []


def window_matches(title: str, app_name: str, desktop_only: bool = False) -> bool:
    low = norm(title)
    if not low:
        return False
    if desktop_only and is_browser_title(title):
        return False
    for kw in app_keywords(app_name):
        if kw in low:
            return True
    return norm(app_name) in low


def focus_app(app_name: str, desktop_only: bool = False) -> bool:
    if gw is None:
        return False
    try:
        target = None
        for title in gw.getAllTitles():
            if window_matches(title, app_name, desktop_only):
                target = title
                break
        if not target:
            return False
        w = gw.getWindowsWithTitle(target)[0]
        if w.isMinimized:
            w.restore()
        try:
            w.maximize()
        except Exception:
            pass
        w.activate()
        time.sleep(0.35)
        return True
    except Exception:
        return False


def get_window_rect(app_name: str, desktop_only: bool = False) -> tuple[int, int, int, int] | None:
    if gw is None:
        return None
    try:
        for title in gw.getAllTitles():
            if not window_matches(title, app_name, desktop_only):
                continue
            w = gw.getWindowsWithTitle(title)[0]
            if w.width < 240 or w.height < 200:
                continue
            return (w.left, w.top, w.width, w.height)
    except Exception:
        pass
    return None


def is_app_active(app_name: str, desktop_only: bool = False) -> bool:
    if gw is None:
        return True
    try:
        active = gw.getActiveWindow()
        title = active.title if active else ""
        return window_matches(title, app_name, desktop_only)
    except Exception:
        return False


def paste_text(text: str) -> None:
    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.18)


def clear_field() -> None:
    pyautogui.hotkey("ctrl", "a")
    time.sleep(0.05)
    pyautogui.press("backspace")
    time.sleep(0.08)


def get_cached_point(app_name: str, *keys: str) -> tuple[float, float] | None:
    cfg = load_config()
    cache = cfg.get("ui_cache", {})
    if not isinstance(cache, dict):
        return None
    app_map = cache.get(norm(app_name), {})
    if not isinstance(app_map, dict):
        return None
    for key in keys:
        val = app_map.get(key)
        if isinstance(val, (list, tuple)) and len(val) == 2:
            return float(val[0]), float(val[1])
    return None


def save_cached_point(app_name: str, key: str, fx: float, fy: float) -> None:
    cfg = load_config()
    cache = cfg.get("ui_cache", {})
    if not isinstance(cache, dict):
        cache = {}
    app_key = norm(app_name) or "app"
    app_map = cache.get(app_key, {})
    if not isinstance(app_map, dict):
        app_map = {}
    app_map[key] = [round(fx, 4), round(fy, 4)]
    cache[app_key] = app_map
    cfg["ui_cache"] = cache
    save_config(cfg)


def click_fraction(
    rect: tuple[int, int, int, int], fx: float, fy: float
) -> None:
    left, top, width, height = rect
    pyautogui.click(left + int(width * fx), top + int(height * fy))


def _rect_ok(node) -> bool:
    try:
        r = node.BoundingRectangle
        return r.width() > 8 and r.height() > 8
    except Exception:
        return False


def _score_field(node, hints: tuple[str, ...]) -> int:
    if not _rect_ok(node):
        return -1
    score = 10
    name = (getattr(node, "Name", None) or "").lower()
    aid = (getattr(node, "AutomationId", None) or "").lower()
    ctype = (getattr(node, "ControlTypeName", None) or "").lower()
    if "edit" in ctype:
        score += 8
    for h in hints:
        if h in name:
            score += 12
        if h in aid:
            score += 8
    if node.IsEnabled is False:
        score -= 30
    return score


def _walk_controls(root, max_depth: int = 40):
    def walk(node, depth: int = 0):
        if depth > max_depth:
            return
        yield node
        try:
            children = node.GetChildren()
        except Exception:
            return
        for child in children:
            yield from walk(child, depth + 1)

    yield from walk(root)


def find_app_window_control(app_name: str, desktop_only: bool = False):
    try:
        import uiautomation as auto
    except ImportError:
        return None, "uiautomation not installed"

    keywords = app_keywords(app_name)
    for ctrl in auto.GetRootControl().GetChildren():
        if ctrl.ControlTypeName != "WindowControl":
            continue
        name = (ctrl.Name or "").lower()
        if desktop_only and is_browser_title(ctrl.Name or ""):
            continue
        if not any(k in name for k in keywords):
            continue
        return ctrl, None
    return None, f"{app_name} window not found (uia)"


def uia_search_contact(app_name: str, query: str, desktop_only: bool = False) -> tuple[bool, str | None]:
    win, err = find_app_window_control(app_name, desktop_only)
    if not win:
        return False, err
    try:
        win.SetFocus()
        time.sleep(0.45)
        best = None
        best_score = 0
        for node in _walk_controls(win):
            ctype = (getattr(node, "ControlTypeName", None) or "").lower()
            if "edit" not in ctype:
                continue
            score = _score_field(node, SEARCH_FIELD_HINTS)
            if score > best_score:
                best_score = score
                best = node
        if not best:
            return False, "uia: no search field"
        best.Click()
        time.sleep(0.25)
        clear_field()
        paste_text(query)
        time.sleep(0.9)
        pyautogui.press("down")
        time.sleep(0.15)
        pyautogui.press("enter")
        time.sleep(0.55)
        if is_app_active(app_name, desktop_only):
            rect = get_window_rect(app_name, desktop_only)
            if rect:
                save_cached_point(app_name, "search_box", 0.5, 0.12)
            return True, None
        return False, "uia: search did not open chat"
    except Exception as exc:
        return False, str(exc)


def has_active_chat(app_name: str, desktop_only: bool = False) -> bool:
    """True if a message compose field is visible (chat likely open)."""
    win, err = find_app_window_control(app_name, desktop_only)
    if not win:
        return False
    try:
        for node in _walk_controls(win):
            ctype = (getattr(node, "ControlTypeName", None) or "").lower()
            if "edit" not in ctype:
                continue
            if _score_field(node, COMPOSE_FIELD_HINTS) >= 15:
                return True
        return False
    except Exception:
        return False


def uia_click_button(
    app_name: str, label: str, desktop_only: bool = False
) -> tuple[bool, str | None]:
    """Click a button whose name contains label (case-insensitive)."""
    win, err = find_app_window_control(app_name, desktop_only)
    if not win:
        return False, err
    needle = (label or "").lower().strip()
    if not needle:
        return False, "empty button label"
    try:
        win.SetFocus()
        time.sleep(0.35)
        for node in _walk_controls(win):
            ctype = (getattr(node, "ControlTypeName", None) or "").lower()
            if "button" not in ctype and "hyperlink" not in ctype:
                continue
            name = (getattr(node, "Name", None) or "").lower()
            if needle not in name:
                continue
            if node.IsEnabled is False:
                continue
            node.Click()
            time.sleep(0.55)
            return True, None
        return False, f"uia: button '{label}' not found"
    except Exception as exc:
        return False, str(exc)


def uia_send_message(app_name: str, message: str, desktop_only: bool = False) -> tuple[bool, str | None]:
    win, err = find_app_window_control(app_name, desktop_only)
    if not win:
        return False, err
    try:
        win.SetFocus()
        time.sleep(0.3)
        best = None
        best_score = 0
        for node in _walk_controls(win):
            ctype = (getattr(node, "ControlTypeName", None) or "").lower()
            if "edit" not in ctype:
                continue
            score = _score_field(node, COMPOSE_FIELD_HINTS)
            if score > best_score:
                best_score = score
                best = node
        if best and best_score >= 15:
            best.Click()
            time.sleep(0.2)
        else:
            rect = get_window_rect(app_name, desktop_only)
            if rect:
                pt = get_cached_point(app_name, "chat_input", "message_input")
                if pt:
                    click_fraction(rect, pt[0], pt[1])
                else:
                    click_fraction(rect, 0.52, 0.91)
                time.sleep(0.25)
        clear_field()
        paste_text(message)
        time.sleep(0.15)
        pyautogui.press("enter")
        time.sleep(0.35)
        if is_app_active(app_name, desktop_only):
            return True, None
        return False, "uia: send not confirmed"
    except Exception as exc:
        return False, str(exc)
