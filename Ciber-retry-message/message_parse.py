"""Split contact names from message text in natural-language commands."""

from __future__ import annotations

import re

_APP_WORDS = re.compile(
    r"\s+(?:on|in|via|using|through|inside)\s+(?:my\s+)?"
    r"(?:instagram|insta|ig|whatsapp|telegram|discord|slack|teams|messenger|signal|viber|skype)\b.*$",
    re.I,
)
_TRAILING_JUNK = re.compile(
    r"\s+(?:a\s+message|message|msg|dm|text)\s*$",
    re.I,
)
_SEND_TAIL = re.compile(
    r"\s+and\s+(?:send|text|message|dm)\b.*$",
    re.I,
)
_SAYING_TAIL = re.compile(
    r"\s+saying\s+.+$",
    re.I,
)


def contact_only(raw: str, message: str | None = None) -> str:
    """Return just the person's name — never the message body."""
    name = (raw or "").strip()
    if not name:
        return ""

    msg = (message or "").strip()
    if msg:
        for pat in (
            rf"\s+and\s+send\s+.*?\s+saying\s+{re.escape(msg)}\s*$",
            rf"\s+saying\s+{re.escape(msg)}\s*$",
            rf"\s+(?:with\s+)?(?:message|text)\s+{re.escape(msg)}\s*$",
            r"\s+and\s+send\s+.*$",
        ):
            name = re.sub(pat, "", name, flags=re.I).strip()

    name = re.sub(r"^(?:search\s+for\s+|find\s+|look\s+up\s+)", "", name, flags=re.I)
    name = _APP_WORDS.sub("", name)
    name = _SEND_TAIL.sub("", name)
    name = _SAYING_TAIL.sub("", name)
    name = _TRAILING_JUNK.sub("", name)
    name = re.sub(r"^(?:to\s+)", "", name, flags=re.I)
    name = name.strip(" ,:-\"'")

    # Drop message words if they leaked into contact (e.g. "cibistha ill be late")
    if msg:
        low_msg = msg.lower()
        if low_msg in name.lower():
            name = re.sub(re.escape(msg), "", name, flags=re.I).strip()
        # First token(s) of message appended: "cibistha ill be late"
        parts = name.split()
        msg_parts = msg.split()
        while len(parts) > 1 and parts[-1].lower() == msg_parts[0].lower():
            parts.pop()
            msg_parts.pop(0)
        if parts:
            name = " ".join(parts)

    return name.strip()
