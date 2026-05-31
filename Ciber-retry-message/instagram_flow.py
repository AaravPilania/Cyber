"""Instagram desktop — 7-step DM flow with per-step validation."""

from __future__ import annotations

import time

import pyautogui

from config import load_config, save_config
from message_parse import contact_only
from ui_common import (
    clear_field,
    focus_app,
    get_window_rect,
    paste_text,
    save_cached_point,
    uia_click_button,
    uia_send_message,
)

RAIL_X_MAX = 0.045
STEP_GAP = 1.0
STEP_GAP_AFTER_CHAT = 1.4
MAX_STEP_RETRIES = 2

UI_1920 = {
    "messages_icon": (0.017, 0.391),
    "send_message_btn": (0.586, 0.580),
    "new_message_icon": (0.218, 0.070),
    "new_msg_to_field": (0.50, 0.26),
    "new_msg_result": (0.44, 0.32),
    "new_msg_select_circle": (0.72, 0.32),
    "new_msg_chat_btn": (0.50, 0.77),
    "chat_input": (0.65, 0.945),
}


def _log(step: int, msg: str) -> None:
    print(f"[IG] Step {step}: {msg}", flush=True)


def _gap(seconds: float | None = None) -> None:
    time.sleep(seconds if seconds is not None else STEP_GAP)


def _sanitize_instagram_click_cache() -> None:
    cfg = load_config()
    cache = cfg.get("ui_cache", {})
    if not isinstance(cache, dict):
        return
    ig = cache.get("instagram", {})
    if not isinstance(ig, dict):
        return
    dirty = False
    for key, val in list(ig.items()):
        if not isinstance(val, (list, tuple)) or len(val) != 2:
            continue
        fx = float(val[0])
        if key == "messages_icon" and fx > RAIL_X_MAX:
            del ig[key]
            dirty = True
        if key == "send_message_btn" and fx < 0.50:
            del ig[key]
            dirty = True
    if dirty:
        cache["instagram"] = ig
        cfg["ui_cache"] = cache
        save_config(cfg)


def _ui_point(name: str) -> tuple[float, float]:
    cfg = load_config()
    cache = cfg.get("ui_cache", {})
    if isinstance(cache, dict):
        ig_cache = cache.get("instagram", {})
        if isinstance(ig_cache, dict) and name in ig_cache:
            fx, fy = ig_cache[name]
            fx, fy = float(fx), float(fy)
            if name == "messages_icon" and fx > RAIL_X_MAX:
                pass
            elif name == "send_message_btn" and fx < 0.50:
                pass
            else:
                return fx, fy
    ui = cfg.get("instagram_ui", {})
    if isinstance(ui, dict) and name in ui and isinstance(ui[name], (list, tuple)):
        fx, fy = ui[name]
        return float(fx), float(fy)
    return UI_1920.get(name, (0.5, 0.5))


def _fresh_rect() -> tuple[tuple[int, int, int, int] | None, str | None]:
    focus_app("instagram", desktop_only=True)
    rect = get_window_rect("instagram", desktop_only=True)
    if not rect:
        return None, "Instagram window not found"
    return rect, None


def _click_frac(rect: tuple[int, int, int, int], fx: float, fy: float) -> None:
    left, top, width, height = rect
    pyautogui.click(left + int(width * fx), top + int(height * fy))


def _win_root():
    from ui_common import find_app_window_control

    return find_app_window_control("instagram", desktop_only=True)


def _walk_win(win, depth=0):
    if depth > 50:
        return
    yield win
    try:
        for child in win.GetChildren():
            yield from _walk_win(child, depth + 1)
    except Exception:
        return


def _node_visible(node) -> bool:
    try:
        if getattr(node, "IsOffscreen", False):
            return False
        r = node.BoundingRectangle
        return r.width() > 2 and r.height() > 2
    except Exception:
        return False


def _uia_has_to_field() -> bool:
    win, _ = _win_root()
    if not win:
        return False
    try:
        wr = win.BoundingRectangle
        wh = max(wr.height(), 1)
        for node in _walk_win(win):
            if "edit" not in (getattr(node, "ControlTypeName", None) or "").lower():
                continue
            if not _node_visible(node):
                continue
            try:
                r = node.BoundingRectangle
                if r.width() < 80:
                    continue
                rel_y = (r.top - wr.top) / wh
            except Exception:
                continue
            name = (getattr(node, "Name", None) or "").lower()
            if 0.14 < rel_y < 0.38 and ("to" in name or name in ("", "search")):
                return True
    except Exception:
        pass
    return False


def _uia_to_field_text() -> str:
    win, _ = _win_root()
    if not win:
        return ""
    try:
        wr = win.BoundingRectangle
        wh = max(wr.height(), 1)
        best = None
        best_score = -999
        for node in _walk_win(win):
            if "edit" not in (getattr(node, "ControlTypeName", None) or "").lower():
                continue
            if not _node_visible(node):
                continue
            try:
                r = node.BoundingRectangle
                if r.width() < 80:
                    continue
                rel_y = (r.top - wr.top) / wh
            except Exception:
                continue
            nm = (getattr(node, "Name", None) or "").lower()
            score = 0
            if "to" in nm or nm in ("", "search"):
                score += 50
            if 0.14 < rel_y < 0.38:
                score += 40
            if score > best_score:
                best_score = score
                best = node
        if not best:
            return ""
        try:
            vp = best.GetValuePattern()
            if vp:
                return (vp.Value or "").strip()
        except Exception:
            pass
    except Exception:
        pass
    return ""


def _uia_chat_enabled() -> bool:
    win, _ = _win_root()
    if not win:
        return False
    try:
        wr = win.BoundingRectangle
        wh = max(wr.height(), 1)
        for node in _walk_win(win):
            if "button" not in (getattr(node, "ControlTypeName", None) or "").lower():
                continue
            if (getattr(node, "Name", None) or "").strip().lower() != "chat":
                continue
            if not _node_visible(node):
                continue
            try:
                rel_y = (node.BoundingRectangle.top - wr.top) / wh
            except Exception:
                continue
            if rel_y > 0.65 and node.IsEnabled:
                return True
    except Exception:
        pass
    return False


def _on_messages_view() -> bool:
    try:
        import pygetwindow as gw

        for title in gw.getAllTitles():
            if "instagram" in title.lower() and "message" in title.lower():
                return True
    except Exception:
        pass
    return _uia_click_available("direct messaging") or _uia_has_to_field()


def _uia_click_available(name_contains: str) -> bool:
    win, _ = _win_root()
    if not win:
        return False
    needle = name_contains.lower()
    for node in _walk_win(win):
        if not _node_visible(node):
            continue
        if needle in (getattr(node, "Name", None) or "").lower():
            return True
    return False


def _validate_step(step: int, *, name: str = "", message: str = "") -> tuple[bool, str]:
    if step == 1:
        rect, err = _fresh_rect()
        if not rect:
            return False, err or "window missing"
        if rect[2] < 400 or rect[3] < 300:
            return False, "window too small"
        return True, "ok"
    if step == 2:
        if _on_messages_view():
            return True, "ok"
        return False, "not on Messages view"
    if step == 3:
        if _uia_has_to_field():
            return True, "ok"
        return False, "New message dialog not open"
    if step == 4:
        field = _uia_to_field_text().lower()
        want = name.lower().strip()
        if not want:
            return False, "empty contact name"
        if not field:
            return False, "To field empty"
        if want in field or field.startswith(want.split()[0]):
            if message and message.lower() in field:
                return False, "message leaked into To field"
            return True, "ok"
        return False, f"To field has {field!r}, expected {want!r}"
    if step == 5:
        if _uia_chat_enabled():
            return True, "ok"
        return False, "contact not selected (Chat disabled)"
    if step == 6:
        if not _uia_has_to_field() and not _uia_chat_enabled():
            return True, "ok"
        if _uia_has_to_field():
            return False, "still in compose modal"
        return True, "ok"
    if step == 7:
        return True, "ok"
    return True, "ok"


def _uia_click(
    *,
    name_contains: str = "",
    exact_name: str = "",
    control_types: tuple[str, ...] = ("button", "hyperlink"),
    min_width: int = 0,
    rel_x_max: float | None = None,
    rel_y_range: tuple[float, float] | None = None,
    must_be_enabled: bool = True,
) -> bool:
    win, _ = _win_root()
    if not win:
        return False
    needle = name_contains.lower().strip()
    exact = exact_name.lower().strip()
    try:
        win.SetFocus()
        time.sleep(0.25)
        wr = win.BoundingRectangle
        ww, wh = max(wr.width(), 1), max(wr.height(), 1)
        for node in _walk_win(win):
            if not _node_visible(node):
                continue
            ctype = (getattr(node, "ControlTypeName", None) or "").lower()
            if not any(t in ctype for t in control_types):
                continue
            name = (getattr(node, "Name", None) or "")
            low = name.lower()
            if exact and low != exact:
                continue
            if needle and needle not in low:
                continue
            if must_be_enabled and node.IsEnabled is False:
                continue
            try:
                r = node.BoundingRectangle
                if r.width() < min_width:
                    continue
                rel_x = (r.left - wr.left) / ww
                rel_y = (r.top - wr.top) / wh
            except Exception:
                continue
            if rel_x_max is not None and rel_x > rel_x_max:
                continue
            if rel_y_range and not (rel_y_range[0] <= rel_y <= rel_y_range[1]):
                continue
            node.Click()
            time.sleep(0.45)
            return True
    except Exception:
        pass
    return False


def prepare_window() -> tuple[tuple[int, int, int, int] | None, str | None]:
    _log(1, "prepare Instagram window")
    _sanitize_instagram_click_cache()
    if not focus_app("instagram", desktop_only=True):
        return None, "could not focus Instagram"
    _gap(0.5)
    try:
        import pygetwindow as gw

        for title in gw.getAllTitles():
            if "instagram" not in title.lower():
                continue
            w = gw.getWindowsWithTitle(title)[0]
            if w.isMinimized:
                w.restore()
            w.maximize()
            _gap(0.5)
            break
    except Exception:
        pass
    return _fresh_rect()


def _step2_messages_icon(rect: tuple[int, int, int, int]) -> None:
    _log(2, "Messages (left rail)")
    if _uia_click(
        name_contains="direct messaging",
        control_types=("hyperlink", "button"),
        rel_x_max=0.08,
        rel_y_range=(0.30, 0.50),
    ):
        _gap()
        return
    if _uia_click(
        name_contains="messages",
        control_types=("hyperlink",),
        rel_x_max=0.08,
        rel_y_range=(0.30, 0.50),
    ):
        _gap()
        return
    fx, fy = _ui_point("messages_icon")
    for try_fx in (fx, 0.017, 0.010, 0.020):
        for try_fy in (fy, 0.391, 0.377, 0.400):
            _click_frac(rect, try_fx, try_fy)
            time.sleep(0.3)
    _gap()


def _step3_open_compose(rect: tuple[int, int, int, int]) -> tuple[bool, str | None]:
    _log(3, "Send message / New message")
    if _uia_has_to_field():
        return True, None

    for attempt in (
        lambda: _uia_click(exact_name="send message", control_types=("button",)),
        lambda: uia_click_button("instagram", "send message", desktop_only=True)[0],
        lambda: _uia_click(exact_name="new message", control_types=("button",)),
        lambda: uia_click_button("instagram", "new message", desktop_only=True)[0],
    ):
        if attempt():
            _gap(0.8)
            if _uia_has_to_field():
                return True, None

    for fx, fy in (
        _ui_point("send_message_btn"),
        (0.586, 0.580),
        (0.580, 0.575),
    ):
        _click_frac(rect, fx, fy)
        _gap(0.8)
        if _uia_has_to_field():
            save_cached_point("instagram", "send_message_btn", fx, fy)
            return True, None

    for fx, fy in (_ui_point("new_message_icon"), (0.218, 0.070)):
        _click_frac(rect, fx, fy)
        _gap(0.8)
        if _uia_has_to_field():
            save_cached_point("instagram", "new_message_icon", fx, fy)
            return True, None

    return False, "could not open New message dialog"


def _find_to_edit_node():
    win, _ = _win_root()
    if not win:
        return None
    try:
        wr = win.BoundingRectangle
        wh = max(wr.height(), 1)
        best = None
        best_score = -999
        for node in _walk_win(win):
            if "edit" not in (getattr(node, "ControlTypeName", None) or "").lower():
                continue
            if not _node_visible(node):
                continue
            try:
                r = node.BoundingRectangle
                if r.width() < 80:
                    continue
                rel_y = (r.top - wr.top) / wh
            except Exception:
                continue
            nm = (getattr(node, "Name", None) or "").lower()
            score = 0
            if "to" in nm or nm in ("", "search"):
                score += 50
            if 0.14 < rel_y < 0.38:
                score += 40
            if score > best_score:
                best_score = score
                best = node
        if best and best_score >= 40:
            return best
    except Exception:
        pass
    return None


def _step4_type_contact_only(
    rect: tuple[int, int, int, int], name: str
) -> tuple[bool, str | None]:
    """Step 4: type ONLY the contact name — message is step 7."""
    _log(4, f"To field: contact only {name!r}")
    contact = contact_only(name)
    if not contact:
        return False, "empty contact name"

    node = _find_to_edit_node()
    if node:
        try:
            node.Click()
            time.sleep(0.3)
            clear_field()
            paste_text(contact)
            _gap(1.0)
            ok, why = _validate_step(4, name=contact)
            if ok:
                return True, None
            _log(4, f"retry: {why}")
            clear_field()
            paste_text(contact)
            _gap(0.8)
            ok, why = _validate_step(4, name=contact)
            if ok:
                return True, None
            return False, why
        except Exception as exc:
            _log(4, f"UIA type failed: {exc}")

    for fx, fy in (_ui_point("new_msg_to_field"), (0.50, 0.26)):
        _click_frac(rect, fx, fy)
        time.sleep(0.4)
        clear_field()
        paste_text(contact)
        _gap(1.0)
        ok, why = _validate_step(4, name=contact)
        if ok:
            return True, None
    return False, "could not type contact in To field"


def _uia_click_radio_selection() -> bool:
    """Click the top 'Radio selection' circle beside the first search result."""
    win, _ = _win_root()
    if not win:
        return False
    try:
        wr = win.BoundingRectangle
        wh = max(wr.height(), 1)
        best = None
        best_y = 999999.0
        for node in _walk_win(win):
            if not _node_visible(node):
                continue
            nm = (getattr(node, "Name", None) or "").lower()
            if "radio" not in nm or "selection" not in nm:
                continue
            try:
                r = node.BoundingRectangle
                rel_y = (r.top - wr.top) / wh
            except Exception:
                continue
            if 0.28 < rel_y < 0.55 and rel_y < best_y:
                best_y = rel_y
                best = node
        if best:
            best.Click()
            time.sleep(0.55)
            return True
    except Exception:
        pass
    return False


def _uia_click_result_text(name: str) -> bool:
    """Click a TextControl row matching the contact (username may differ slightly)."""
    q = contact_only(name).lower()
    if not q:
        return False
    prefix = q[: max(3, len(q) // 2)]
    win, _ = _win_root()
    if not win:
        return False
    try:
        wr = win.BoundingRectangle
        wh = max(wr.height(), 1)
        best = None
        best_y = 999999.0
        for node in _walk_win(win):
            if not _node_visible(node):
                continue
            if "text" not in (getattr(node, "ControlTypeName", None) or "").lower():
                continue
            node_name = (getattr(node, "Name", None) or "").lower()
            if len(node_name) < 2:
                continue
            if q not in node_name and prefix not in node_name:
                continue
            try:
                r = node.BoundingRectangle
                rel_y = (r.top - wr.top) / wh
            except Exception:
                continue
            if 0.28 < rel_y < 0.55 and rel_y < best_y:
                best_y = rel_y
                best = node
        if best:
            best.Click()
            time.sleep(0.55)
            return True
    except Exception:
        pass
    return False


def _click_result_from_to_anchor(rect: tuple[int, int, int, int]) -> None:
    """Coordinate click on first result row, anchored below the To: field."""
    to_node = _find_to_edit_node()
    if to_node:
        try:
            r = to_node.BoundingRectangle
            row_y = r.bottom + 24
            left, top, width, height = rect
            for fx in (_ui_point("new_msg_select_circle")[0], 0.72, 0.68):
                pyautogui.click(left + int(width * fx), int(row_y))
                time.sleep(0.35)
            pyautogui.click(
                left + int(width * _ui_point("new_msg_result")[0]),
                int(row_y),
            )
            time.sleep(0.35)
            return
        except Exception:
            pass
    _click_frac(rect, *_ui_point("new_msg_select_circle"))
    time.sleep(0.35)
    _click_frac(rect, *_ui_point("new_msg_result"))


def _step5_select_top_result(rect: tuple[int, int, int, int], name: str) -> None:
    _log(5, "select top result")
    if _uia_chat_enabled():
        return

    for attempt_fn in (
        _uia_click_radio_selection,
        lambda: _uia_click_result_text(name),
    ):
        if attempt_fn():
            _gap(0.5)
            if _uia_chat_enabled():
                return

    _click_result_from_to_anchor(rect)
    _gap(0.5)
    if _uia_chat_enabled():
        return

    focus_app("instagram", desktop_only=True)
    time.sleep(0.2)
    pyautogui.press("down")
    time.sleep(0.25)
    pyautogui.press("enter")
    _gap(0.6)


def _step6_chat_button(rect: tuple[int, int, int, int]) -> tuple[bool, str | None]:
    _log(6, "Chat")
    if not _uia_chat_enabled():
        return False, "Chat button disabled (select a contact first)"

    if _uia_click(
        exact_name="chat",
        control_types=("button",),
        rel_y_range=(0.65, 0.92),
        must_be_enabled=True,
    ):
        _gap(STEP_GAP_AFTER_CHAT)
        return True, None

    ok, err = uia_click_button("instagram", "chat", desktop_only=True)
    if ok:
        _gap(STEP_GAP_AFTER_CHAT)
        return True, None

    _click_frac(rect, *_ui_point("new_msg_chat_btn"))
    _gap(STEP_GAP_AFTER_CHAT)
    if _uia_has_to_field() and _uia_chat_enabled():
        return False, "still in compose modal after Chat click"
    return True, None


def _find_compose_edit_node():
    """Bottom message compose field (not the To: search box)."""
    win, _ = _win_root()
    if not win:
        return None
    try:
        wr = win.BoundingRectangle
        wh = max(wr.height(), 1)
        best = None
        best_score = -999
        for node in _walk_win(win):
            if "edit" not in (getattr(node, "ControlTypeName", None) or "").lower():
                continue
            if not _node_visible(node):
                continue
            try:
                r = node.BoundingRectangle
                if r.width() < 60:
                    continue
                rel_y = (r.top - wr.top) / wh
            except Exception:
                continue
            if rel_y < 0.72:
                continue
            nm = (getattr(node, "Name", None) or "").lower()
            score = 0
            if rel_y > 0.85:
                score += 50
            if rel_y > 0.78:
                score += 30
            for hint in ("message", "type", "write", "reply", "send"):
                if hint in nm:
                    score += 20
            if "to" in nm:
                score -= 80
            if score > best_score:
                best_score = score
                best = node
        if best and best_score >= 30:
            return best
    except Exception:
        pass
    return None


def _step7_paste_message_only(
    rect: tuple[int, int, int, int], message: str
) -> tuple[bool, str | None]:
    """Step 7: paste ONLY the message body and press Enter."""
    _log(7, f"send message only {message!r}")
    body = (message or "").strip()
    if not body:
        return False, "empty message"

    focus_app("instagram", desktop_only=True)
    _gap(STEP_GAP_AFTER_CHAT)

    compose = _find_compose_edit_node()
    if compose:
        try:
            compose.Click()
            time.sleep(0.3)
            clear_field()
            paste_text(body)
            _gap(0.4)
            pyautogui.press("enter")
            _gap(0.5)
            return True, None
        except Exception as exc:
            _log(7, f"compose UIA failed: {exc}")

    ok, err = uia_send_message("instagram", body, desktop_only=True)
    if ok:
        return True, None

    fx, fy = _ui_point("chat_input")
    for try_fx, try_fy in (
        (fx, fy),
        (0.65, 0.945),
        (0.62, 0.94),
        (0.68, 0.95),
    ):
        _click_frac(rect, try_fx, try_fy)
        time.sleep(0.35)
    _gap(0.4)
    clear_field()
    paste_text(body)
    _gap(0.5)
    pyautogui.press("enter")
    _gap(0.5)
    return True, None


def _run_validated(step: int, fn, *args, val_name: str = "", val_message: str = ""):
    """Run fn; on success validate the step. Returns (ok, err)."""
    last_err = None
    for attempt in range(MAX_STEP_RETRIES + 1):
        if attempt:
            _log(step, f"retry {attempt}")
            _gap(0.6)
        try:
            out = fn(*args)
        except Exception as exc:
            last_err = str(exc)
            continue
        if isinstance(out, tuple) and len(out) == 2 and isinstance(out[0], bool):
            step_ok, step_err = out
            if not step_ok:
                last_err = step_err
                continue
        elif isinstance(out, tuple) and len(out) == 2 and step == 1:
            rect, prep_err = out
            if prep_err or not rect:
                last_err = prep_err or "prepare failed"
                continue
        ok_v, why = _validate_step(step, name=val_name, message=val_message)
        if ok_v:
            _log(step, f"validated OK ({why})")
            return True, None
        last_err = why
        _log(step, f"validation failed: {why}")
    return False, last_err or f"step {step} failed"


def instagram_compose_flow(
    rect: tuple[int, int, int, int] | None,
    query: str,
    message: str | None = None,
) -> tuple[bool, str | None]:
    """7 steps: prepare -> Messages -> compose -> contact -> pick -> Chat -> message."""
    try:
        pyautogui.FAILSAFE = True
        contact = contact_only(query, message)
        if not contact:
            return False, "no contact name"

        body = (message or "").strip()

        ok, err = _run_validated(1, prepare_window)
        if not ok:
            return False, err
        rect, err = _fresh_rect()
        if not rect:
            return False, err or "no window"

        for attempt in range(MAX_STEP_RETRIES + 1):
            if attempt:
                _log(2, f"retry {attempt}")
            _step2_messages_icon(rect)
            ok_v, why = _validate_step(2)
            if ok_v:
                _log(2, f"validated OK ({why})")
                break
            _log(2, f"validation failed: {why}")
        else:
            return False, "step 2: could not open Messages"

        rect, _ = _fresh_rect()
        if not rect:
            return False, "lost window after step 2"

        ok, err = _run_validated(3, _step3_open_compose, rect)
        if not ok:
            return False, err

        rect, _ = _fresh_rect()
        if not rect:
            return False, "lost window after step 3"

        ok, err = _run_validated(4, _step4_type_contact_only, rect, contact, val_name=contact)
        if not ok:
            return False, err

        rect, _ = _fresh_rect()
        if not rect:
            return False, "lost window after step 4"

        for attempt in range(MAX_STEP_RETRIES + 1):
            if attempt:
                _log(5, f"retry {attempt}")
            _step5_select_top_result(rect, contact)
            ok_v, why = _validate_step(5, name=contact)
            if ok_v:
                _log(5, f"validated OK ({why})")
                break
            _log(5, f"validation failed: {why}")
        else:
            return False, "step 5: contact not selected"

        ok, err = _run_validated(6, _step6_chat_button, rect)
        if not ok:
            return False, err

        if not body:
            return True, None

        rect, _ = _fresh_rect()
        if not rect:
            return False, "lost window after step 6"

        ok, err = _run_validated(7, _step7_paste_message_only, rect, body, val_message=body)
        if not ok:
            return False, err
        return True, None
    except Exception as exc:
        return False, str(exc)
