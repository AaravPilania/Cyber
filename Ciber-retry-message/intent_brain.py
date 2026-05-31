"""Natural-language intent understanding for CIBER (LLM + offline rules)."""

from __future__ import annotations

import json
import re
from typing import Any

# Mirror engine.MESSAGING_APP_ALIASES (no import — avoids circular dependency).
_MESSAGING_APPS = (
    "whatsapp", "instagram", "telegram", "discord", "messenger",
    "signal", "teams", "slack", "viber", "skype", "line", "snapchat",
)
_APP_ALIASES = {
    "wa": "whatsapp", "whats app": "whatsapp", "whatsup": "whatsapp",
    "insta": "instagram", "ig": "instagram", "insat": "instagram",
    "fb messenger": "messenger", "ms teams": "teams",
}

INTENT_MODEL = "llama-3.3-70b-versatile"
INTENT_MODEL_FAST = "llama-3.1-8b-instant"

SYSTEM_PROMPT = """You are CIBER's intent parser — a Windows desktop AI assistant.
Convert the user's message into ONE JSON object. No markdown, no explanation.

Actions (use exactly one):
- send_message: user wants to DM/text someone in an app (contact + message + app required)
- search_contact: find/open a person in a messaging app (contact + app)
- open_app: launch desktop app (query = app name)
- web_search: Google search ONLY when NO messaging app is involved
- youtube: play/search music on YouTube (query)
- save_contact: save phone for WhatsApp (name, phone in message field)
- save_instagram_contact: save IG handle (name, handle in message field)
- list_contacts: list saved contacts (app optional: whatsapp or instagram)
- time, date, screenshot, exit, retry: literal commands
- chat: general conversation, questions, greetings — NOT for actionable desktop tasks
- clarify: missing info; set reply with ONE short question

CRITICAL RULES:
1. If user mentions whatsapp/instagram/telegram/discord/etc., NEVER use web_search.
2. "search for X on instagram" = search_contact, NOT web_search.
3. Infer app from context: "on insta", "through whatsapp", "in telegram".
4. Extract contact as the person's name (not the app name).
5. For send_message, extract the full message text the user wants sent.
6. Casual phrasing counts: "text raj I'm late", "dm cibistha hi", "tell mom on wa I'll be there".
7. Use session context when user says "him", "her", "retry", "same person", "that message".

JSON schema:
{
  "action": "...",
  "app": "whatsapp|instagram|...|null",
  "contact": "string or null",
  "message": "string or null",
  "query": "string or null",
  "name": "string or null",
  "phone": "string or null",
  "handle": "string or null",
  "reply": "only for clarify/chat short text",
  "confidence": 0.0-1.0
}
"""


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def _canonical_app(token: str) -> str | None:
    t = _norm(token)
    if not t:
        return None
    if t in _MESSAGING_APPS:
        return t
    if t in _APP_ALIASES:
        return _APP_ALIASES[t]
    for app in _MESSAGING_APPS:
        if app in t or t in app:
            return app
    return None


def _find_app_in_text(text: str) -> str | None:
    low = _norm(text)
    for alias in sorted(list(_APP_ALIASES.keys()) + list(_MESSAGING_APPS), key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", low):
            return _canonical_app(alias)
    return None


def _strip_message_prefix(message: str) -> str:
    return re.sub(
        r"^(?:saying|that says|to say|with message)\s+",
        "",
        (message or "").strip(),
        flags=re.IGNORECASE,
    )


def _clean_intent(data: dict[str, Any]) -> dict[str, Any]:
    action = str(data.get("action") or "chat").strip().lower()
    app = data.get("app")
    if app:
        app = _canonical_app(str(app)) or str(app).strip().lower()
    out: dict[str, Any] = {
        "action": action,
        "app": app,
        "contact": (str(data["contact"]).strip() if data.get("contact") else None),
        "message": (
            _strip_message_prefix(str(data["message"]))
            if data.get("message")
            else None
        ),
        "query": (str(data["query"]).strip() if data.get("query") else None),
        "name": (str(data["name"]).strip() if data.get("name") else None),
        "phone": (str(data["phone"]).strip() if data.get("phone") else None),
        "handle": (str(data["handle"]).strip() if data.get("handle") else None),
        "reply": (str(data["reply"]).strip() if data.get("reply") else None),
        "confidence": float(data.get("confidence") or 0.5),
    }
    if out["action"] == "web_search" and out["app"]:
        out["action"] = "search_contact"
    return out


def parse_intent_offline(text: str, context: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Rule-based NLU when LLM unavailable or as fast pre-parser."""
    raw = text.strip()
    if not raw:
        return None
    low = _norm(raw)
    ctx = context or {}
    last = ctx.get("last_message_attempt") or {}

    if low in ("retry", "try again", "resend", "send again", "not sent"):
        return {"action": "retry", "confidence": 0.95}
    if low in ("exit", "quit", "goodbye", "shutdown"):
        return {"action": "exit", "confidence": 0.99}
    if "screenshot" in low:
        return {"action": "screenshot", "confidence": 0.9}
    if re.match(r"^\s*what(?:'s| is)\s+the\s+time", low) or low == "time":
        return {"action": "time", "confidence": 0.9}
    if "date" in low and "update" not in low:
        return {"action": "date", "confidence": 0.85}
    if re.match(r"^\s*list\s+(?:instagram\s+)?contacts", low):
        app = "instagram" if "instagram" in low else "whatsapp"
        return {"action": "list_contacts", "app": app, "confidence": 0.9}

    # Save contacts
    m = re.search(
        r"^\s*(?:save|remember)\s+instagram\s+(.+?)\s+(?:as|is|=)\s*(@?[\w.]+)\s*$",
        raw,
        re.I,
    )
    if m:
        return {
            "action": "save_instagram_contact",
            "name": m.group(1).strip(),
            "handle": m.group(2).strip(),
            "confidence": 0.92,
        }
    m = re.search(
        r"^\s*(?:save|remember)\s+(?:contact\s+)?(.+?)\s+(?:as|is|=)\s*(\+?[\d\s-]{10,18})\s*$",
        raw,
        re.I,
    )
    if m:
        return {
            "action": "save_contact",
            "name": m.group(1).strip(),
            "phone": m.group(2).strip(),
            "confidence": 0.92,
        }

    app = _find_app_in_text(low)

    # Combined: search for X on/in APP and send (them) (a) message/text saying Y
    combined_patterns = [
        re.compile(
            r"(?:search|find)(?:\s+for)?\s+(?P<contact>.+?)\s+"
            r"(?:on|in|via|using|inside)\s+(?:my\s+)?(?P<app>[\w\s]+?)\s+and\s+"
            r"(?:send|text|message|dm)\b.*?"
            r"(?:saying|message|text)\s+(?P<message>.+?)\s*$",
            re.I | re.DOTALL,
        ),
        re.compile(
            r"(?:search|find)(?:\s+for)?\s+(?P<contact>.+?)\s+"
            r"(?:on|in)\s+(?:my\s+)?(?P<app>[\w\s]+?)\s+and\s+"
            r"send\s+(?:them\s+)?(?:a\s+)?(?:text|message)\s+"
            r"(?:saying\s+)?(?P<message>.+?)\s*$",
            re.I | re.DOTALL,
        ),
        re.compile(
            r"open\s+(?P<app>instagram|insta|ig|whatsapp|telegram|discord|slack)\s+"
            r"(?:and\s+)?search\s+(?:for\s+)?(?P<contact>.+?)\s+and\s+"
            r"(?:send|text).*?(?:saying\s+)?(?P<message>.+?)\s*$",
            re.I | re.DOTALL,
        ),
    ]
    for pat in combined_patterns:
        m = pat.search(raw)
        if not m:
            continue
        app_t = _canonical_app(m.group("app")) or app
        contact = (m.group("contact") or "").strip()
        message = _strip_message_prefix((m.group("message") or "").strip())
        try:
            from message_parse import contact_only
            contact = contact_only(contact, message)
        except ImportError:
            pass
        if app_t and contact and message:
            return {
                "action": "send_message",
                "app": app_t,
                "contact": contact,
                "message": message,
                "confidence": 0.95,
            }

    # Flexible send: "text X on Y saying Z", "dm X on insta Z", "send X Z on instagram"
    send_patterns = [
        # "send X a message on APP saying Y" — before generic send patterns
        re.compile(
            r"(?:send|text|message|dm)\s+"
            r"(?P<contact>.+?)\s+(?:a\s+)?message\s+"
            r"(?:on|in|via|using|through)\s+(?P<app>[\w\s]+?)\s+"
            r"(?:saying|that says|with message|message)\s+"
            r"(?P<message>.+)$",
            re.I,
        ),
        re.compile(
            r"^\s*dm\s+(?P<contact>.+?)\s+(?P<message>.+?)\s+on\s+(?P<app>[\w\s]+?)\s*$",
            re.I,
        ),
        re.compile(
            r"(?:send|text|message|dm|ping)\s+(?:a\s+)?(?:message\s+)?to\s+"
            r"(?P<contact>.+?)\s+(?:on|in|via|using|through)\s+"
            r"(?P<app>[\w\s]+?)\s+(?:saying|that says|with|message|to say)\s+"
            r"(?P<message>.+)$",
            re.I,
        ),
        re.compile(
            r"(?:send|text|message|dm)\s+(?P<contact>.+?)\s+"
            r"(?:on|in|via|using|through)\s+(?P<app>[\w\s]+?)\s+"
            r"(?P<message>.+)$",
            re.I,
        ),
        re.compile(
            r"(?:tell|ask|notify)\s+(?P<contact>.+?)\s+"
            r"(?:on|in|via|using)\s+(?P<app>[\w\s]+?)\s+"
            r"(?:that|to|say|saying)?\s*(?P<message>.+)$",
            re.I,
        ),
        re.compile(
            r"^(?P<app>instagram|insta|ig|whatsapp|telegram|discord|slack)\s+"
            r"(?P<contact>.+?)\s+(?:say|saying|message|dm)\s+(?P<message>.+)$",
            re.I,
        ),
        re.compile(
            r"^(?:can you|could you|please|hey ciber,?)\s+"
            r"(?:send|text|message|dm)\s+(?P<contact>.+?)\s+"
            r"(?:on|in)\s+(?P<app>[\w\s]+?)\s+(?:saying\s+)?(?P<message>.+)$",
            re.I,
        ),
    ]
    for pat in send_patterns:
        m = pat.search(raw)
        if not m:
            continue
        g = m.groupdict()
        app_t = _canonical_app(g.get("app") or "") or app
        contact = (g.get("contact") or "").strip().removeprefix("to ").strip()
        message = _strip_message_prefix((g.get("message") or "").strip())
        try:
            from message_parse import contact_only
            contact = contact_only(contact, message if message else None)
        except ImportError:
            contact = re.sub(r"\s+(?:a\s+)?message\s*$", "", contact, flags=re.I).strip()
        if app_t and contact:
            if not message:
                return {
                    "action": "clarify",
                    "app": app_t,
                    "contact": contact,
                    "reply": f"What should I send to {contact} on {app_t}?",
                    "confidence": 0.8,
                }
            return {
                "action": "send_message",
                "app": app_t,
                "contact": contact,
                "message": message,
                "confidence": 0.88,
            }

    # "send contact message on app" — last segment before "on" is contact, after on is app+msg
    m = re.search(
        r"^\s*send\s+(?P<body>.+?)\s+on\s+(?P<app>instagram|insta|ig|whatsapp|telegram|discord|slack|teams|messenger|signal|viber|skype)\s*$",
        raw,
        re.I,
    )
    if m:
        body = m.group("body").strip()
        app_t = _canonical_app(m.group("app")) or app
        parts = body.rsplit(None, 1)
        if len(parts) == 2 and app_t:
            return {
                "action": "send_message",
                "app": app_t,
                "contact": parts[0],
                "message": parts[1],
                "confidence": 0.75,
            }

    # Search in app
    search_patterns = [
        re.compile(
            r"(?:search|find|look\s+up|open)\s+(?:for\s+)?(?P<contact>.+?)\s+"
            r"(?:on|in|via|using|inside)\s+(?:my\s+)?(?P<app>[\w\s]+?)\s*$",
            re.I,
        ),
        re.compile(
            r"^(?:show|find)\s+(?:me\s+)?(?P<contact>.+?)\s+(?:on|in)\s+(?P<app>[\w\s]+?)\s*$",
            re.I,
        ),
    ]
    for pat in search_patterns:
        m = pat.search(raw)
        if m:
            app_t = _canonical_app(m.group("app")) or app
            contact = m.group("contact").strip()
            if app_t and contact:
                return {
                    "action": "search_contact",
                    "app": app_t,
                    "contact": contact,
                    "confidence": 0.86,
                }

    # Follow-up with context
    if last and any(p in low for p in ("him", "her", "them", "that person")):
        msg_m = re.search(
            r"(?:saying|message|text|send)\s+(.+)$", raw, re.I
        )
        if any(k in low for k in ("send", "message", "text")):
            return {
                "action": "send_message",
                "app": last.get("app", "whatsapp"),
                "contact": last.get("contact"),
                "message": (msg_m.group(1).strip() if msg_m else last.get("message", "")),
                "confidence": 0.8,
            }

    # Open app
    m = re.match(r"^\s*(?:open|launch|start|run)\s+(.+?)\s*$", raw, re.I)
    if m and not app:
        q = m.group(1).strip()
        if q and _find_app_in_text(q) is None or len(q.split()) <= 3:
            return {"action": "open_app", "query": q, "confidence": 0.85}

    m = re.match(r"^\s*(?:play)\s+(.+?)\s*$", raw, re.I)
    if m:
        return {"action": "youtube", "query": m.group(1).strip(), "confidence": 0.85}

    # Messaging mentioned but unclear
    if app and any(k in low for k in ("send", "text", "message", "dm", "search", "find")):
        return {
            "action": "clarify",
            "app": app,
            "reply": f"What should I do on {app}? Say who to message and what to send.",
            "confidence": 0.6,
        }

    return None


def parse_intent_llm(
    client: Any,
    text: str,
    context: dict[str, Any] | None = None,
    *,
    fast: bool = False,
) -> dict[str, Any] | None:
    if not client:
        return None
    ctx = context or {}
    user_parts = [f"User said: {text.strip()}"]
    if ctx.get("last_message_attempt"):
        user_parts.append(f"Session context: {json.dumps(ctx['last_message_attempt'])}")
    if ctx.get("chat_snippet"):
        user_parts.append(f"Recent chat: {ctx['chat_snippet']}")

    model = INTENT_MODEL_FAST if fast else INTENT_MODEL
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "\n".join(user_parts)},
            ],
            max_tokens=280,
            temperature=0.05,
            response_format={"type": "json_object"},
        )
        raw = (response.choices[0].message.content or "").strip()
        data = json.loads(raw)
        if isinstance(data, dict):
            intent = _clean_intent(data)
            if intent["confidence"] >= 0.35:
                return intent
    except Exception:
        pass
    return None


def is_messaging_automation_text(text: str) -> bool:
    low = _norm(text)
    app = _find_app_in_text(low)
    if not app:
        return False
    verbs = (
        "send", "message", "text", "dm", "search", "find", "look up",
        "open", "ping", "notify", "tell", "whatsapp", "instagram",
    )
    return any(v in low for v in verbs)


def understand_intent(
    client: Any | None,
    text: str,
    context: dict[str, Any] | None = None,
    *,
    use_llm: bool = True,
) -> dict[str, Any] | None:
    """Offline first for speed; LLM refines or overrides when confident."""
    offline = parse_intent_offline(text, context)
    messaging = is_messaging_automation_text(text)

    # Messaging commands: never let LLM downgrade to chat.
    if messaging and offline and offline.get("action") in (
        "send_message", "search_contact", "retry",
    ):
        return offline

    if not use_llm or not client:
        return offline

    llm = parse_intent_llm(
        client, text, context,
        fast=bool(offline and offline.get("confidence", 0) >= 0.85),
    )
    if messaging and llm and llm.get("action") in ("chat", "web_search"):
        llm = None
    if not offline:
        return llm
    if not llm:
        return offline
    if offline.get("confidence", 0) < 0.8 or offline.get("action") in ("clarify",):
        if llm.get("action") not in ("chat", "none", "web_search") and llm.get("confidence", 0) >= 0.55:
            return llm
    if llm.get("action") == offline.get("action"):
        merged = dict(offline)
        for key in ("contact", "message", "app", "query"):
            if llm.get(key) and not merged.get(key):
                merged[key] = llm[key]
        merged["confidence"] = max(offline.get("confidence", 0), llm.get("confidence", 0))
        return merged
    if messaging and offline.get("action") in ("send_message", "search_contact"):
        return offline
    if llm.get("confidence", 0) >= 0.7 and llm.get("action") not in ("chat", "web_search"):
        return llm
    return offline
