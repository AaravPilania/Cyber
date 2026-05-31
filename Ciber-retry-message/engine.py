"""CIBER core: apps, voice, commands, AI."""

from __future__ import annotations

import os
import re
import json
import difflib
import queue
import subprocess
import threading
import time
import webbrowser
import datetime
import pyperclip
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
from urllib.parse import quote_plus

import pyautogui
import speech_recognition as sr
import pyttsx3
from config import load_config, save_config
from messaging_ui import run_search_pipeline, run_send_pipeline, startup_wait
from ui_vision import vision_enabled

try:
    import pygetwindow as gw
except Exception:
    gw = None  # type: ignore

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None  # type: ignore

WEB_APPS = {
    "youtube": "https://youtube.com",
    "google": "https://google.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "outlook": "https://outlook.live.com",
    "whatsapp web": "https://web.whatsapp.com",
    "instagram web": "https://www.instagram.com",
}

SKIP_APP_KEYWORDS = (
    "uninstall", "readme", "help", "documentation", "license", "website",
    "feedback", "repair", "troubleshoot", "visit", "about", "release notes",
    "quick start", "getting started", "safe mode", "debug",
)

APP_ALIASES = {
    "chrome": "google chrome", "vscode": "visual studio code",
    "vs code": "visual studio code", "code": "visual studio code",
    "edge": "microsoft edge", "cmd": "command prompt",
    "command line": "command prompt", "terminal": "windows terminal",
    "calc": "calculator", "explorer": "file explorer", "files": "file explorer",
    "store": "microsoft store", "teams": "microsoft teams",
    "whatsapp": "whatsapp", "wa": "whatsapp", "whats app": "whatsapp",
    "instagram": "instagram", "insta": "instagram", "ig": "instagram",
}

MIN_MATCH_SCORE = 62
AMBIGUITY_GAP = 10

OPEN_PREFIXES = ("open ", "launch ", "start ", "run ")
SEARCH_PATTERNS = [
    re.compile(r"^search\s+for\s+(.+)$"),
    re.compile(r"^search\s+(.+)$"),
    re.compile(r"^google\s+(.+)$"),
    re.compile(r"^look\s+up\s+(.+)$"),
    re.compile(r"^find\s+(.+)$"),
    re.compile(r"^web\s+search\s+(.+)$"),
]
SEND_MESSAGE_PATTERNS = [
    re.compile(
        r"^\s*(?:send\s+(?:a\s+)?message\s+to|message)\s+"
        r"(?P<contact>.+?)\s+(?:on|via|using)\s+"
        r"(?P<app>[\w .-]+?)\s+"
        r"(?:saying|that says|with message|message)\s*(?::|-)?\s*"
        r"(?P<message>.+?)\s*$",
        re.IGNORECASE,
    ),
    re.compile(
        r"^\s*(?:send\s+(?:a\s+)?message\s+to|message)\s+"
        r"(?P<contact>.+?)\s+(?:on|via|using)\s+"
        r"(?P<app>[\w .-]+?)\s*$",
        re.IGNORECASE,
    ),
]
CONTACT_SEARCH_PATTERNS = [
    re.compile(
        r"^\s*search\s+for\s+(?P<contact>.+?)\s+(?:on|in|via|using)\s+(?P<app>[\w .-]+?)\s*$",
        re.IGNORECASE,
    ),
]
WHATSAPP_SEARCH_PATTERNS = [
    re.compile(
        r"^\s*search(?:\s+for)?\s+(?P<contact>.+?)\s+(?:on|in|via|using)\s+(?:my\s+)?whatsapp(?:\s+.*)?$",
        re.IGNORECASE,
    ),
    re.compile(
        r"^\s*(?:on|in)\s+(?:my\s+)?whatsapp\s+search(?:\s+for)?\s+(?P<contact>.+?)\s*$",
        re.IGNORECASE,
    ),
]
WHATSAPP_SEND_FALLBACK = re.compile(
    r"^\s*(?:send|message)\s+(?P<body>.+?)\s*(?:on|via|using)\s+(?:my\s+)?whatsapp(?:\s+.*)?$",
    re.IGNORECASE,
)
SAVE_CONTACT_PATTERNS = [
    re.compile(
        r"^\s*(?:save|remember|set)\s+(?:contact\s+)?(?P<name>.+?)\s+(?:as|is|=)\s*(?P<number>\+?[\d\s-]{10,18})\s*$",
        re.IGNORECASE,
    ),
]
SAVE_INSTAGRAM_CONTACT_PATTERNS = [
    re.compile(
        r"^\s*(?:save|remember|set)\s+instagram\s+(?:contact\s+)?(?P<name>.+?)\s+(?:as|is|=)\s*(?P<handle>@[\w.]+|[\w.]+)\s*$",
        re.IGNORECASE,
    ),
]
# Apps that support contact search + DM automation (not Google/web search).
MESSAGING_APP_ALIASES = {
    "whatsapp": "whatsapp",
    "wa": "whatsapp",
    "instagram": "instagram",
    "insta": "instagram",
    "ig": "instagram",
    "insat": "instagram",
    "telegram": "telegram",
    "discord": "discord",
    "messenger": "messenger",
    "signal": "signal",
    "teams": "teams",
    "slack": "slack",
    "viber": "viber",
    "skype": "skype",
    "line": "line",
    "snapchat": "snapchat",
}
SEND_SHORTHAND_PATTERN = re.compile(
    r"^\s*send\s+(?P<contact>.+?)\s+(?P<message>.+?)\s+on\s+(?P<app>[\w .-]+?)\s*$",
    re.IGNORECASE,
)

QUICK_APPS = [
    "chrome", "spotify", "discord", "notepad", "calculator",
    "whatsapp", "instagram", "vscode", "steam", "settings",
]
AI_MAX_TURNS = 8
AI_MAX_TOKENS = 180
AI_TEMPERATURE = 0.4


@dataclass
class CommandResult:
    success: bool
    message: str
    action: str = "info"
    detail: str | None = None


@dataclass
class ChatMessage:
    role: str  # user | assistant | system
    text: str
    timestamp: str = field(
        default_factory=lambda: datetime.datetime.now().strftime("%H:%M")
    )


class CiberEngine:
    def __init__(self, on_status: Callable[[str], None] | None = None):
        self.on_status = on_status or (lambda _s: None)
        self.installed_apps: dict[str, str] = {}
        self.voice_enabled = True
        self.chat_history: list[ChatMessage] = []
        self.ai_messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    "You are CIBER, an intelligent desktop AI assistant on Windows. "
                    "You control apps, send messages on WhatsApp/Instagram/Telegram/Discord, "
                    "search contacts, open software, and answer questions. "
                    "When users want actions, be brief — the system executes commands automatically. "
                    "For pure chat, be helpful and concise. Never pretend you sent a message; "
                    "the automation layer handles that separately."
                ),
            }
        ]

        self._recognizer = sr.Recognizer()
        self._speak_queue: queue.Queue[str | None] = queue.Queue()
        self._ai_client = None
        self._last_message_attempt: dict[str, str] | None = None
        self._pending_intent: dict[str, str] | None = None
        self._init_ai()
        threading.Thread(
            target=self._speak_worker, daemon=True, name="ciber-tts"
        ).start()

    def _init_ai(self):
        if OpenAI is None:
            return
        key = os.environ.get("GROQ_API_KEY", "")
        if key:
            self._ai_client = OpenAI(
                api_key=key,
                base_url="https://api.groq.com/openai/v1",
            )

    @property
    def ai_ready(self) -> bool:
        return self._ai_client is not None

    @property
    def app_count(self) -> int:
        return len(self.installed_apps)

    def set_api_key(self, key: str):
        os.environ["GROQ_API_KEY"] = key.strip()
        self._init_ai()

    def refresh_apps(self) -> int:
        self.on_status("Scanning installed apps...")
        self.installed_apps = discover_installed_apps()
        self.on_status(f"Ready · {len(self.installed_apps)} apps")
        return len(self.installed_apps)

    def _speak_worker(self):
        """Own TTS engine on one thread — required for reliable audio on Windows."""
        try:
            tts = pyttsx3.init()
            tts.setProperty("rate", 175)
            voices = tts.getProperty("voices")
            for v in voices or []:
                if "zira" in v.name.lower() or "female" in v.name.lower():
                    tts.setProperty("voice", v.id)
                    break
        except Exception:
            tts = None
        while True:
            text = self._speak_queue.get()
            if text is None:
                break
            if not tts:
                continue
            try:
                tts.say(text[:500])
                tts.runAndWait()
            except Exception:
                pass

    def speak(self, text: str):
        if not self.voice_enabled or not text or not str(text).strip():
            return
        self._speak_queue.put(str(text).strip())

    def listen(self) -> tuple[str, str | None]:
        """Returns (transcript, error_code). error_code is None on success."""
        try:
            with sr.Microphone() as source:
                self.on_status("Listening… speak now")
                self._recognizer.adjust_for_ambient_noise(source, duration=0.5)
                self._recognizer.dynamic_energy_threshold = True
                self._recognizer.pause_threshold = 0.8
                audio = self._recognizer.listen(
                    source, timeout=15, phrase_time_limit=18
                )
        except OSError as exc:
            self.on_status("Microphone unavailable")
            return "", f"mic:{exc}"
        except sr.WaitTimeoutError:
            self.on_status("Ready")
            return "", "timeout"
        try:
            text = self._recognizer.recognize_google(audio).lower().strip()
            self.on_status("Ready")
            return text, None
        except sr.UnknownValueError:
            self.on_status("Ready")
            return "", "unrecognized"
        except sr.RequestError:
            self.on_status("Speech recognition unavailable")
            return "", "network"
        except Exception as exc:
            self.on_status("Listen failed")
            return "", f"error:{exc}"

    def process(self, user: str) -> CommandResult:
        raw_user = user.strip()
        normalized_user = _normalize_voice_text(raw_user)
        user = normalized_user.lower()
        if not raw_user:
            return CommandResult(False, "Empty command", action="noop")

        self.chat_history.append(ChatMessage("user", normalized_user))

        if self._pending_intent and raw_user and len(raw_user.split()) < 120:
            pi = self._pending_intent
            if pi.get("action") == "send_message" and pi.get("app"):
                if pi.get("contact") and not pi.get("message"):
                    r = self._handle_send_message(
                        pi["contact"], pi["app"], normalized_user
                    )
                    self._pending_intent = None
                    self._log_assistant(r.message)
                    return r
                if pi.get("message") and not pi.get("contact"):
                    r = self._handle_send_message(
                        normalized_user, pi["app"], pi["message"]
                    )
                    self._pending_intent = None
                    self._log_assistant(r.message)
                    return r

        contact_only = self._try_single_contact_command(normalized_user)
        if contact_only is not None:
            self._log_assistant(contact_only.message)
            return contact_only

        if any(w in user for w in ("exit", "shutdown", "goodbye", "quit")):
            r = CommandResult(True, "Goodbye! See you later.", action="exit")
            self._log_assistant(r.message)
            return r

        if _is_retry_message_request(user):
            if self._last_message_attempt:
                r = self._handle_send_message(
                    self._last_message_attempt.get("contact", ""),
                    self._last_message_attempt.get("app", "whatsapp"),
                    self._last_message_attempt.get("message", ""),
                )
            else:
                r = CommandResult(
                    False,
                    "I don't have a previous message draft. Say: send a message to <name> on whatsapp saying <text>.",
                    action="message",
                )
            self._log_assistant(r.message)
            return r

        saved_ig = parse_save_instagram_contact_command(normalized_user)
        if saved_ig:
            name, handle = saved_ig
            r = self._save_instagram_contact(name, handle)
            self._log_assistant(r.message)
            return r

        saved = parse_save_contact_command(normalized_user)
        if saved:
            name, number = saved
            r = self._save_contact(name, number)
            self._log_assistant(r.message)
            return r

        if re.match(r"^\s*list\s+(?:whatsapp\s+)?contacts\s*$", user):
            r = self._list_contacts("contacts", "WhatsApp")
            self._log_assistant(r.message)
            return r
        if re.match(r"^\s*list\s+instagram\s+contacts\s*$", user):
            r = self._list_contacts("instagram_contacts", "Instagram")
            self._log_assistant(r.message)
            return r

        if _is_followup_send_request(user):
            if not self._last_message_attempt:
                r = CommandResult(
                    False,
                    "I don't know who 'him/her' refers to yet. First send one message with the contact name.",
                    action="message",
                )
                self._log_assistant(r.message)
                return r
            msg = _extract_followup_message(user) or self._last_message_attempt.get("message", "")
            r = self._handle_send_message(
                self._last_message_attempt.get("contact", ""),
                self._last_message_attempt.get("app", "whatsapp"),
                msg,
            )
            self._log_assistant(r.message)
            return r

        # Messaging automation must run before Google search or AI chat.
        msg_route = self._route_messaging_command(normalized_user)
        if msg_route is not None:
            self._log_assistant(msg_route.message)
            return msg_route

        shorthand = parse_send_shorthand(normalized_user)
        if shorthand:
            contact, message, app_name = shorthand
            r = self._handle_send_message(contact, app_name, message)
            self._log_assistant(r.message)
            return r

        msg_app_intent = parse_messaging_app_intent(normalized_user)
        if msg_app_intent:
            tag = msg_app_intent[0]
            app_name = msg_app_intent[1]
            if tag == "send":
                r = self._handle_send_message(msg_app_intent[2], app_name, msg_app_intent[3])
            else:
                r = self._handle_contact_search(msg_app_intent[2], app_name)
            self._log_assistant(r.message)
            return r

        msg_intent = parse_send_message_command(normalized_user)
        if msg_intent:
            r = self._handle_send_message(*msg_intent)
            self._log_assistant(r.message)
            return r

        # Hard fallback: do not let WhatsApp send requests fall into generic AI chat.
        wa_fallback = parse_whatsapp_send_fallback(normalized_user)
        if wa_fallback:
            r = self._handle_send_message(*wa_fallback)
            self._log_assistant(r.message)
            return r

        wa_search = parse_whatsapp_search_fallback(normalized_user)
        if wa_search:
            r = self._handle_contact_search(wa_search, "whatsapp")
            self._log_assistant(r.message)
            return r

        contact_lookup = parse_contact_search_command(normalized_user)
        if contact_lookup:
            r = self._handle_contact_search(*contact_lookup)
            self._log_assistant(r.message)
            return r

        app_query = parse_open_command(user)
        if app_query:
            r = self._handle_open(app_query)
            self._log_assistant(r.message)
            return r

        search_query = parse_search_command(user)
        if search_query:
            if _detect_messaging_app_in_text(user) or _looks_like_messaging_automation(user):
                r = self._route_messaging_command(normalized_user)
                if r is not None:
                    self._log_assistant(r.message)
                    return r
                contact = _extract_contact_from_app_search(raw_user, _detect_messaging_app_in_text(user) or "whatsapp")
                if contact:
                    r = self._handle_contact_search(contact, _detect_messaging_app_in_text(user) or "whatsapp")
                    self._log_assistant(r.message)
                    return r
                r = CommandResult(
                    False,
                    "That looks like an in-app search, not Google. Say: search for <name> on whatsapp",
                    action="message",
                )
                self._log_assistant(r.message)
                return r
            google_search(search_query)
            r = CommandResult(True, f"Searching Google for {search_query}", action="search")
            self._log_assistant(r.message)
            return r

        if user.startswith("play "):
            query = user.replace("play ", "", 1).strip()
            if query:
                webbrowser.open(
                    f"https://www.youtube.com/results?search_query={quote_plus(query)}"
                )
                r = CommandResult(True, f"Searching YouTube for {query}", action="youtube")
                self._log_assistant(r.message)
                return r

        if "time" in user and "search" not in user:
            t = datetime.datetime.now().strftime("%I:%M %p")
            r = CommandResult(True, f"The time is {t}", action="time")
            self._log_assistant(r.message)
            return r

        if "date" in user:
            d = datetime.datetime.now().strftime("%A, %d %B %Y")
            r = CommandResult(True, f"Today is {d}", action="date")
            self._log_assistant(r.message)
            return r

        if "screenshot" in user:
            path = take_screenshot()
            r = CommandResult(True, "Screenshot saved", action="screenshot", detail=path)
            self._log_assistant(f"Screenshot saved as {path}")
            return r

        if "refresh apps" in user or "rescan apps" in user:
            n = self.refresh_apps()
            r = CommandResult(True, f"Found {n} apps", action="refresh")
            self._log_assistant(r.message)
            return r

        # Single-word app names: "chrome", "spotify" (no "open" prefix)
        if " " not in user and len(user) >= 3 and user not in (
            "help", "hello", "hi", "hey", "yes", "no", "stop", "cancel",
        ):
            r = self._handle_open(user)
            if r.success or r.action == "ambiguous":
                self._log_assistant(r.message)
                return r

        forced_msg = force_messaging_intent(normalized_user)
        if forced_msg:
            tag = forced_msg[0]
            app_name = forced_msg[1]
            if tag == "send":
                r = self._handle_send_message(forced_msg[2], app_name, forced_msg[3])
            elif tag == "search":
                r = self._handle_contact_search(forced_msg[2], app_name)
            elif tag == "ask_send":
                r = CommandResult(
                    True,
                    f"Tell me the contact and message to send on {app_name}.",
                    action="ask",
                )
            else:
                r = CommandResult(
                    True,
                    f"Whom should I search on {app_name}?",
                    action="ask",
                )
            self._log_assistant(r.message)
            return r

        if _looks_like_direct_message_request(normalized_user):
            r = self._route_messaging_command(normalized_user)
            if r is not None:
                self._log_assistant(r.message)
                return r
            r = CommandResult(
                False,
                "Message command detected but missing details. Try: send cibistha hi on instagram",
                action="message",
            )
            self._log_assistant(r.message)
            return r

        if _looks_like_messaging_automation(normalized_user):
            r = self._route_messaging_command(normalized_user)
            if r is not None:
                self._log_assistant(r.message)
                return r

        return self._handle_ai(normalized_user)

    def _try_single_contact_command(self, raw_user: str) -> CommandResult | None:
        """e.g. user says only 'jaat' after a messaging flow — search last app."""
        text = raw_user.strip()
        if not text or len(text) > 50 or len(text.split()) > 3:
            return None
        low = text.lower()
        skip = {
            "help", "hello", "hi", "hey", "yes", "no", "retry", "exit",
            "thanks", "thank you", "ok", "okay", "cancel", "stop",
        }
        if low in skip or parse_open_command(low):
            return None
        if _looks_like_messaging_automation(low):
            return None
        last = self._last_message_attempt
        if not last or not last.get("app"):
            return None
        return self._handle_contact_search(text, last["app"])

    def _route_messaging_command(self, raw_user: str) -> CommandResult | None:
        """Parse and execute messaging/search — never fall through to fake AI sends."""
        if not _looks_like_messaging_automation(raw_user):
            return None
        try:
            from intent_brain import is_messaging_automation_text, parse_intent_offline, understand_intent
        except ImportError:
            return self._route_messaging_regex(raw_user)

        self.on_status("Running message automation…")
        ctx = {
            "last_message_attempt": self._last_message_attempt,
            "chat_snippet": " | ".join(
                f"{m.role}: {m.text}" for m in self.chat_history[-4:]
            ),
        }
        intent = parse_intent_offline(raw_user, ctx)
        if not intent or intent.get("action") in ("clarify",) or (
            intent.get("action") == "search_contact"
            and is_messaging_automation_text(raw_user)
            and any(k in raw_user.lower() for k in ("send", "saying", "message", "text"))
            and not intent.get("message")
        ):
            cfg = load_config()
            if cfg.get("intelligent_routing", True):
                intent = understand_intent(
                    self._ai_client, raw_user, ctx, use_llm=bool(self._ai_client),
                ) or intent

        if intent:
            r = self._execute_intent(intent)
            if r is not None:
                return r

        return self._route_messaging_regex(raw_user)

    def _route_messaging_regex(self, raw_user: str) -> CommandResult | None:
        """Regex fallbacks when intent parser misses."""
        user = raw_user.lower()
        shorthand = parse_send_shorthand(raw_user)
        if shorthand:
            return self._handle_send_message(*shorthand)
        msg_intent = parse_send_message_command(raw_user)
        if msg_intent:
            return self._handle_send_message(*msg_intent)
        wa = parse_whatsapp_send_fallback(raw_user)
        if wa:
            return self._handle_send_message(*wa)
        wa_s = parse_whatsapp_search_fallback(raw_user)
        if wa_s:
            return self._handle_contact_search(wa_s, "whatsapp")
        contact_lookup = parse_contact_search_command(raw_user)
        if contact_lookup:
            return self._handle_contact_search(*contact_lookup)
        forced = force_messaging_intent(raw_user) or force_whatsapp_intent(raw_user)
        if forced:
            tag = forced[0]
            if tag == "send":
                if len(forced) >= 4:
                    return self._handle_send_message(forced[2], forced[1], forced[3])
                if len(forced) == 3:
                    return self._handle_send_message(forced[1], "whatsapp", forced[2])
            if tag == "search":
                if len(forced) >= 3:
                    return self._handle_contact_search(forced[2], forced[1])
                if len(forced) == 2:
                    return self._handle_contact_search(forced[1], "whatsapp")
            if tag == "ask_send":
                return CommandResult(True, f"What should I send on {forced[1]}?", action="ask")
        return CommandResult(
            False,
            "I detected a messaging command but need clearer wording. "
            "Example: search for Alex on instagram and send them a text saying I'll be late",
            action="message",
        )

    def _execute_intent(self, intent: dict) -> CommandResult | None:
        action = (intent.get("action") or "").lower()
        app = intent.get("app")
        if app:
            app = _normalize_app_phrase(str(app))

        if action == "retry":
            if self._last_message_attempt:
                return self._handle_send_message(
                    self._last_message_attempt.get("contact", ""),
                    self._last_message_attempt.get("app", "whatsapp"),
                    self._last_message_attempt.get("message", ""),
                )
            return CommandResult(False, "Nothing to retry yet.", action="message")

        if action == "exit":
            return CommandResult(True, "Goodbye! See you later.", action="exit")

        if action == "send_message":
            contact = intent.get("contact") or ""
            message = intent.get("message") or ""
            if not app:
                app = _detect_messaging_app_in_text(
                    f"{contact} {message}"
                ) or "whatsapp"
            if not contact:
                return CommandResult(
                    True,
                    intent.get("reply") or "Who should I message?",
                    action="ask",
                )
            if not message:
                self._pending_intent = {"action": "send_message", "app": app, "contact": contact}
                return CommandResult(
                    True,
                    intent.get("reply") or f"What should I send to {contact} on {app}?",
                    action="ask",
                )
            self._pending_intent = None
            return self._handle_send_message(contact, app, message)

        if action == "search_contact":
            contact = intent.get("contact") or ""
            if not app:
                return CommandResult(True, "Which app should I search in?", action="ask")
            if not contact:
                return CommandResult(
                    True,
                    intent.get("reply") or f"Who should I find on {app}?",
                    action="ask",
                )
            return self._handle_contact_search(contact, app)

        if action == "open_app":
            q = intent.get("query") or ""
            if q:
                return self._handle_open(q.lower())
            return None

        if action == "web_search":
            q = intent.get("query") or intent.get("message") or ""
            if q and not _detect_messaging_app_in_text(q):
                google_search(q)
                return CommandResult(True, f"Searching Google for {q}", action="search")
            return None

        if action == "youtube":
            q = intent.get("query") or ""
            if q:
                webbrowser.open(
                    f"https://www.youtube.com/results?search_query={quote_plus(q)}"
                )
                return CommandResult(True, f"Searching YouTube for {q}", action="youtube")

        if action == "save_contact":
            name, phone = intent.get("name"), intent.get("phone")
            if name and phone:
                return self._save_contact(name, phone)
            return None

        if action == "save_instagram_contact":
            name, handle = intent.get("name"), intent.get("handle")
            if name and handle:
                return self._save_instagram_contact(name, handle)
            return None

        if action == "list_contacts":
            key = "instagram_contacts" if app == "instagram" else "contacts"
            label = "Instagram" if app == "instagram" else "WhatsApp"
            return self._list_contacts(key, label)

        if action == "time":
            t = datetime.datetime.now().strftime("%I:%M %p")
            return CommandResult(True, f"The time is {t}", action="time")

        if action == "date":
            d = datetime.datetime.now().strftime("%A, %d %B %Y")
            return CommandResult(True, f"Today is {d}", action="date")

        if action == "screenshot":
            path = take_screenshot()
            return CommandResult(True, f"Screenshot saved as {path}", action="screenshot")

        if action == "clarify":
            reply = intent.get("reply") or "Could you say that again with more detail?"
            return CommandResult(True, reply, action="ask")

        if action == "chat":
            return None

        return None

    def _handle_open(self, app_query: str) -> CommandResult:
        kind, target, label = resolve_app_name(app_query, self.installed_apps)

        if kind == "ambiguous":
            a, b = target
            return CommandResult(
                False,
                f"Multiple matches: {a} and {b}. Try the full name.",
                action="ambiguous",
            )

        if kind == "web":
            webbrowser.open(target)
            return CommandResult(True, f"Opening {label} in browser", action="open")

        if kind == "local":
            launch_target(target)
            return CommandResult(True, f"Opening {label}", action="open", detail=label)

        return CommandResult(
            False,
            f"Could not find '{app_query}'. Check Apps tab or use the full Start Menu name.",
            action="open",
        )

    def _handle_ai(self, user: str) -> CommandResult:
        if _looks_like_messaging_automation(user):
            r = self._route_messaging_command(user)
            if r is not None:
                self._log_assistant(r.message)
                return r
            r = CommandResult(
                False,
                "That is a messaging command — I will not simulate sending in chat. "
                "Try: send <name> <message> on whatsapp",
                action="message",
            )
            self._log_assistant(r.message)
            return r

        if not self._ai_client:
            msg = _offline_chat_reply(user)
            self._log_assistant(msg)
            return CommandResult(True, msg, action="ai")

        self.ai_messages.append({"role": "user", "content": user})
        self._trim_ai_context()
        try:
            response = self._ai_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=self.ai_messages,
                max_tokens=AI_MAX_TOKENS,
                temperature=AI_TEMPERATURE,
            )
            reply = response.choices[0].message.content or ""
            if _ai_reply_looks_like_fake_send(reply):
                r = self._route_messaging_command(user)
                if r is not None:
                    self._log_assistant(r.message)
                    return r
                r = CommandResult(
                    False,
                    "I will run the real app automation instead of pretending. "
                    "Rephrase: send <name> <message> on whatsapp",
                    action="message",
                )
                self._log_assistant(r.message)
                return r
            self.ai_messages.append({"role": "assistant", "content": reply})
            self._trim_ai_context()
            self._log_assistant(reply)
            return CommandResult(True, reply, action="ai")
        except Exception as e:
            msg = _offline_chat_reply(user)
            self._log_assistant(msg)
            return CommandResult(True, msg, action="ai", detail=str(e))

    def _handle_send_message(
        self, contact: str, app_name: str, message_text: str
    ) -> CommandResult:
        contact = contact.strip()
        app_name = _normalize_app_phrase(app_name)
        message_text = message_text.strip()
        if not contact or not app_name:
            return CommandResult(
                False,
                "Please provide contact and app name.",
                action="message",
            )
        if not message_text:
            return CommandResult(
                True,
                f"What should I send to {contact} on {app_name}?",
                action="ask",
            )

        open_result = self._handle_open(app_name)
        if not open_result.success:
            return CommandResult(
                False,
                f"{open_result.message} I need the app open before sending a message.",
                action="message",
            )

        time.sleep(startup_wait(app_name))

        ok, err, method = self._send_with_fallback(app_name, contact, message_text)
        if not ok:
            self._last_message_attempt = {
                "contact": contact,
                "app": app_name,
                "message": message_text,
            }
            hint = ""
            if vision_enabled() and not self._ai_client:
                hint = " Add Groq API key in Settings to enable vision assist."
            elif not vision_enabled():
                hint = ""
            return CommandResult(
                False,
                f"Opened {app_name}, but could not auto-send: {err}.{hint} Say 'retry' to try again.",
                action="message",
            )
        self._last_message_attempt = {
            "contact": contact,
            "app": app_name,
            "message": message_text,
        }
        via = _method_label(method)
        confirm = " Check the chat to confirm delivery." if "whatsapp" in app_name else ""
        return CommandResult(
            True,
            f"Sent to {contact} on {app_name}{via}.{confirm} Say 'retry' if it did not go through.",
            action="message",
            detail=method,
        )

    def _handle_contact_search(self, contact: str, app_name: str) -> CommandResult:
        contact = contact.strip()
        app_name = _normalize_app_phrase(app_name)
        if not contact or not app_name:
            return CommandResult(False, "Please provide contact and app name.", action="message")

        open_result = self._handle_open(app_name)
        if not open_result.success:
            return CommandResult(False, open_result.message, action="message")

        time.sleep(startup_wait(app_name))
        ok, err, method = self._search_with_fallback(app_name, contact)
        if not ok:
            return CommandResult(
                False,
                f"Opened {app_name}, but couldn't search contact: {err}",
                action="message",
            )
        via = _method_label(method)
        return CommandResult(
            True,
            f"Opened {app_name} and searched for {contact}{via}.",
            action="message",
            detail=method,
        )

    def open_app_direct(self, name: str) -> CommandResult:
        return self._handle_open(name.lower())

    def _save_instagram_contact(self, name: str, handle: str) -> CommandResult:
        key = _normalize_name(name)
        if not key:
            return CommandResult(False, "Please provide a valid contact name.", action="message")
        username = handle.strip().lstrip("@")
        if not re.fullmatch(r"[\w.]+", username):
            return CommandResult(False, "Instagram handle must be letters, numbers, dots, or underscores.", action="message")
        cfg = load_config()
        ig = cfg.get("instagram_contacts", {})
        if not isinstance(ig, dict):
            ig = {}
        ig[key] = username
        cfg["instagram_contacts"] = ig
        save_config(cfg)
        return CommandResult(True, f"Saved Instagram @{username} for {name}.", action="message")

    def _send_with_fallback(
        self, app_name: str, contact: str, message_text: str
    ) -> tuple[bool, str | None, str]:
        return run_send_pipeline(
            app_name,
            contact,
            message_text,
            specialist_send=_messaging_send_specialist,
            specialist_search=_messaging_search_specialist,
            ai_client=self._ai_client,
            on_status=self.on_status,
        )

    def _search_with_fallback(
        self, app_name: str, contact: str
    ) -> tuple[bool, str | None, str]:
        return run_search_pipeline(
            app_name,
            contact,
            specialist=_messaging_search_specialist,
            ai_client=self._ai_client,
            on_status=self.on_status,
        )

    def _list_contacts(self, key: str, label: str) -> CommandResult:
        cfg = load_config()
        book = cfg.get(key, {})
        if not isinstance(book, dict) or not book:
            return CommandResult(True, f"No saved {label} contacts yet.", action="info")
        lines = [f"{name} → {val}" for name, val in sorted(book.items())]
        return CommandResult(
            True,
            f"Saved {label} contacts ({len(lines)}): " + "; ".join(lines[:12])
            + (" …" if len(lines) > 12 else ""),
            action="info",
        )

    def _save_contact(self, name: str, number: str) -> CommandResult:
        phone = _extract_phone_number(number)
        if not phone:
            return CommandResult(False, "Please provide a valid phone number.", action="message")
        key = _normalize_name(name)
        if not key:
            return CommandResult(False, "Please provide a valid contact name.", action="message")
        cfg = load_config()
        contacts = cfg.get("contacts", {})
        if not isinstance(contacts, dict):
            contacts = {}
        contacts[key] = phone
        cfg["contacts"] = contacts
        save_config(cfg)
        return CommandResult(True, f"Saved contact {name} -> +{phone}.", action="message")

    def _log_assistant(self, text: str):
        self.chat_history.append(ChatMessage("assistant", text))

    def clear_chat(self):
        self.chat_history.clear()
        self.ai_messages = [self.ai_messages[0]]

    def _trim_ai_context(self):
        # Keep only last few turns to reduce latency and token usage.
        max_msgs = 1 + (AI_MAX_TURNS * 2)
        if len(self.ai_messages) > max_msgs:
            self.ai_messages = [self.ai_messages[0], *self.ai_messages[-(max_msgs - 1):]]


# --- App discovery (module-level helpers) ---


def _start_menu_roots():
    roots = []
    for env in ("ProgramData", "APPDATA"):
        base = os.environ.get(env, "")
        if base:
            p = Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
            if p.is_dir():
                roots.append(p)
    return roots


def _normalize_name(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def _name_tokens(text: str) -> set[str]:
    return set(_normalize_name(text).split())


def discover_start_menu_apps() -> dict[str, str]:
    found: dict[str, tuple[str, tuple]] = {}
    for root in _start_menu_roots():
        for shortcut in root.rglob("*.lnk"):
            name = shortcut.stem.lower().strip()
            if len(name) < 2 or any(k in name for k in SKIP_APP_KEYWORDS):
                continue
            depth = len(shortcut.relative_to(root).parts)
            rank = (-depth, len(str(shortcut)))
            if name not in found or rank > found[name][1]:
                found[name] = (str(shortcut), rank)
    return {n: p for n, (p, _) in found.items()}


def discover_uwp_apps() -> dict[str, str]:
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Get-StartApps | ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=90,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (subprocess.TimeoutExpired, OSError):
        return {}
    if proc.returncode != 0 or not proc.stdout.strip():
        return {}
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {}
    if isinstance(data, dict):
        data = [data]
    found: dict[str, tuple[str, tuple]] = {}
    for item in data:
        name = (item.get("Name") or "").strip().lower()
        app_id = (item.get("AppID") or "").strip()
        if len(name) < 2 or not app_id or any(k in name for k in SKIP_APP_KEYWORDS):
            continue
        rank = (2 if app_id.endswith("!App") else 1, -len(name))
        target = f"uwp:{app_id}"
        if name not in found or rank > found[name][1]:
            found[name] = (target, rank)
    return {n: p for n, (p, _) in found.items()}


def discover_installed_apps() -> dict[str, str]:
    apps = discover_uwp_apps()
    apps.update(discover_start_menu_apps())
    return apps


def launch_target(target: str):
    if target.startswith("uri:"):
        os.startfile(target[4:])
        return
    if target.startswith("uwp:"):
        subprocess.Popen(
            ["explorer.exe", f"shell:AppsFolder\\{target[4:]}"],
            shell=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    else:
        os.startfile(target)


def _match_score(query: str, app_name: str) -> int:
    q, n = _normalize_name(query), _normalize_name(app_name)
    if not q or not n:
        return 0
    if q == n:
        return 100
    if n.startswith(q + " ") or n.endswith(" " + q):
        return 95
    if n.startswith(q):
        return 90 - min(len(n) - len(q), 30)
    if _name_tokens(q) and _name_tokens(q) <= _name_tokens(n):
        return 80 + len(_name_tokens(q)) * 3
    if len(q) >= 4 and q in n:
        return 65 - min(len(n) - len(q), 25)
    ratio = difflib.SequenceMatcher(None, q, n).ratio()
    if ratio >= 0.82:
        return int(ratio * 55)
    return 0


def resolve_app_name(query: str, installed_apps: dict[str, str]):
    raw = query.lower().strip()
    if not raw:
        return None, None, None
    q = _normalize_name(APP_ALIASES.get(raw, raw))
    if q in installed_apps:
        return "local", installed_apps[q], q
    scored = [
        (s, n, installed_apps[n])
        for n in installed_apps
        if (s := _match_score(q, n)) >= MIN_MATCH_SCORE
    ]
    scored.sort(key=lambda x: (-x[0], len(x[1]), x[1]))
    if scored:
        if len(scored) >= 2 and scored[0][0] - scored[1][0] < AMBIGUITY_GAP:
            return "ambiguous", [scored[0][1], scored[1][1]], None
        return "local", scored[0][2], scored[0][1]
    if q == "whatsapp":
        return "local", "uri:whatsapp:", "whatsapp"
    if q == "instagram":
        # Never open Instagram in browser — use desktop app only.
        if "instagram" in installed_apps:
            return "local", installed_apps["instagram"], "instagram"
        uwp = discover_uwp_apps()
        if "instagram" in uwp:
            return "local", uwp["instagram"], "instagram"
    if q in WEB_APPS:
        return "web", WEB_APPS[q], q
    return None, None, None


def parse_open_command(user: str) -> str | None:
    for prefix in OPEN_PREFIXES:
        if user.startswith(prefix):
            return user[len(prefix):].strip()
    return None


def parse_search_command(user: str) -> str | None:
    for pattern in SEARCH_PATTERNS:
        m = pattern.match(user)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return None


def parse_send_message_command(user: str) -> tuple[str, str, str] | None:
    for pattern in SEND_MESSAGE_PATTERNS:
        m = pattern.match(user)
        if not m:
            continue
        contact = (m.group("contact") or "").strip()
        app_name = (m.group("app") or "").strip()
        message = (m.groupdict().get("message") or "").strip()
        if contact and app_name:
            return contact, app_name, message
    return None


def parse_whatsapp_send_fallback(user: str) -> tuple[str, str, str] | None:
    m = WHATSAPP_SEND_FALLBACK.match(user)
    if not m:
        return None
    body = (m.group("body") or "").strip()
    if not body:
        return None

    lowered = body.lower()
    splitters = (" saying ", " that says ", " with message ", " message ")
    for marker in splitters:
        if marker in lowered:
            i = lowered.index(marker)
            contact = body[:i].strip().removeprefix("to ").strip()
            message = body[i + len(marker):].strip(" :-")
            if contact and message:
                return contact, "whatsapp", message

    # Allow: "send <contact> on whatsapp" (no text yet) -> ask follow-up.
    contact_only = body.removeprefix("to ").strip()
    if contact_only:
        return contact_only, "whatsapp", ""
    return None


def parse_whatsapp_search_fallback(user: str) -> str | None:
    for pattern in WHATSAPP_SEARCH_PATTERNS:
        m = pattern.match(user)
        if not m:
            continue
        contact = (m.group("contact") or "").strip(" :-")
        if contact:
            return contact
    return None


def parse_save_instagram_contact_command(user: str) -> tuple[str, str] | None:
    for pattern in SAVE_INSTAGRAM_CONTACT_PATTERNS:
        m = pattern.match(user)
        if not m:
            continue
        name = (m.group("name") or "").strip()
        handle = (m.group("handle") or "").strip()
        if name and handle:
            return name, handle
    return None


def parse_save_contact_command(user: str) -> tuple[str, str] | None:
    for pattern in SAVE_CONTACT_PATTERNS:
        m = pattern.match(user)
        if not m:
            continue
        name = (m.group("name") or "").strip()
        number = (m.group("number") or "").strip()
        if name and number:
            return name, number
    return None


def parse_contact_search_command(user: str) -> tuple[str, str] | None:
    for pattern in CONTACT_SEARCH_PATTERNS:
        m = pattern.match(user)
        if not m:
            continue
        contact = (m.group("contact") or "").strip()
        app_name = (m.group("app") or "").strip()
        if contact and app_name:
            return contact, app_name
    return None


def _extract_contact_from_whatsapp_search(user: str) -> str | None:
    return _extract_contact_from_app_search(user, "whatsapp")


def _extract_contact_from_app_search(user: str, app_name: str) -> str | None:
    raw = user.strip()
    low = raw.lower()
    app_norm = _normalize_app_phrase(app_name)
    if app_norm not in low and not any(
        a in low for a, canon in MESSAGING_APP_ALIASES.items() if canon == app_norm
    ):
        return None
    if "search" not in low and "find" not in low and "look up" not in low:
        return None
    cleaned = re.sub(
        rf"\b(?:on|in|via|using)\s+(?:my\s+)?{re.escape(app_norm)}\b",
        "",
        raw,
        flags=re.IGNORECASE,
    )
    for alias, canon in MESSAGING_APP_ALIASES.items():
        if canon == app_norm:
            cleaned = re.sub(
                rf"\b(?:on|in|via|using)\s+(?:my\s+)?{re.escape(alias)}\b",
                "",
                cleaned,
                flags=re.IGNORECASE,
            )
    cleaned = re.sub(r"^\s*(?:search(?:\s+for)?|find|look\s+up)\s+", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip(" :-") or None


def _detect_messaging_app_in_text(text: str) -> str | None:
    low = text.lower()
    for alias in sorted(MESSAGING_APP_ALIASES.keys(), key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", low):
            return MESSAGING_APP_ALIASES[alias]
    return None


def _is_messaging_app(app_name: str) -> bool:
    n = _normalize_app_phrase(app_name)
    return n in set(MESSAGING_APP_ALIASES.values())


def parse_send_shorthand(user: str) -> tuple[str, str, str] | None:
    m = SEND_SHORTHAND_PATTERN.match(user)
    if not m:
        return None
    contact = (m.group("contact") or "").strip().removeprefix("to ").strip()
    message = (m.group("message") or "").strip()
    app_name = _normalize_app_phrase((m.group("app") or "").strip())
    if contact and message and app_name and _is_messaging_app(app_name):
        return contact, message, app_name
    return None


def parse_messaging_app_intent(user: str) -> tuple | None:
    app = _detect_messaging_app_in_text(user)
    if not app:
        return None
    low = user.lower()
    m_send = re.search(
        rf"(?:send\s+(?:a\s+)?message\s+to|message)\s+(.+?)\s+on\s+{re.escape(app)}\s+"
        r"(?:saying|that says|with message|message)\s*(?::|-)?\s*(.+)$",
        user,
        flags=re.IGNORECASE,
    )
    if m_send:
        return ("send", app, m_send.group(1).strip(), m_send.group(2).strip())
    m_search = re.search(
        rf"(?:search(?:\s+for)?|find|look\s+up)\s+(.+?)\s+on\s+{re.escape(app)}$",
        user,
        flags=re.IGNORECASE,
    )
    if m_search:
        return ("search", app, m_search.group(1).strip())
    if any(k in low for k in ("send", "message", "text")):
        m = re.search(
            rf"(?:send|message|text)\s+(?:a\s+message\s+to\s+|to\s+)?(.+?)\s+"
            rf"(?:on|in|via|using)\s+{re.escape(app)}"
            r"(?:\s+(?:saying|that says|with message|message)\s*(?::|-)?\s*(.+))?$",
            user,
            flags=re.IGNORECASE,
        )
        if m and m.group(1).strip():
            return ("send", app, m.group(1).strip().removeprefix("to ").strip(), (m.group(2) or "").strip())
    return None


def force_messaging_intent(user: str) -> tuple | None:
    app = _detect_messaging_app_in_text(user)
    if not app:
        return None
    parsed = parse_messaging_app_intent(user)
    if parsed:
        return parsed
    low = user.lower()
    has_send = any(k in low for k in ("send", "message", "text"))
    has_search = any(k in low for k in ("search", "find", "look up"))
    if has_send:
        m = re.search(
            rf"(?:send|message|text)\s+(?:a\s+message\s+to\s+|to\s+)?(.+?)\s+"
            rf"(?:on|in|via|using)\s+{re.escape(app)}"
            r"(?:\s+(?:saying|that says|with message|message)\s*(?::|-)?\s*(.+))?$",
            user,
            flags=re.IGNORECASE,
        )
        if m and m.group(1).strip():
            return ("send", app, m.group(1).strip().removeprefix("to ").strip(), (m.group(2) or "").strip())
        return ("ask_send", app)
    if has_search:
        m = re.search(
            rf"(?:search(?:\s+for)?|find|look\s+up)\s+(.+?)\s+(?:on|in|via|using)\s+(?:my\s+)?{re.escape(app)}(?:\s+.*)?$",
            user,
            flags=re.IGNORECASE,
        )
        if m and m.group(1).strip():
            return ("search", app, m.group(1).strip())
        return ("ask_search", app)
    return None


def google_search(query: str):
    webbrowser.open(f"https://www.google.com/search?q={quote_plus(query)}")


def take_screenshot() -> str:
    filename = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    pyautogui.screenshot().save(filename)
    return filename


def _contact_search_shortcuts(app_name: str) -> list[tuple[str, ...]]:
    n = _normalize_name(app_name)
    if "whatsapp" in n:
        return [("ctrl", "k"), ("ctrl", "f"), ("ctrl", "e")]
    if "instagram" in n:
        return [("ctrl", "k"), ("ctrl", "f")]
    if "telegram" in n or "discord" in n or "slack" in n:
        return [("ctrl", "k"), ("ctrl", "f")]
    return [("ctrl", "f")]


def _normalize_app_phrase(app_name: str) -> str:
    cleaned = _normalize_name(app_name)
    cleaned = re.sub(r"^(my|the)\s+", "", cleaned).strip()
    cleaned = cleaned.replace("what s app", "whatsapp").replace("whats app", "whatsapp")
    if cleaned in MESSAGING_APP_ALIASES:
        return MESSAGING_APP_ALIASES[cleaned]
    return APP_ALIASES.get(cleaned, cleaned)


def _messaging_search_specialist(app_name: str, contact: str) -> tuple[bool, str | None] | None:
    n = _normalize_name(app_name)
    if "whatsapp" in n:
        return _search_whatsapp_contact(contact)
    if "instagram" in n:
        return _search_instagram_contact(contact)
    return None


def _messaging_send_specialist(
    app_name: str, contact: str, message: str
) -> tuple[bool, str | None] | None:
    n = _normalize_name(app_name)
    if "whatsapp" in n:
        return _send_whatsapp_message(contact, message)
    if "instagram" in n:
        return _send_instagram_message(contact, message)
    return None


def search_contact_via_ui(app_name: str, contact: str) -> tuple[bool, str | None]:
    ok, err, _method = run_search_pipeline(
        app_name,
        contact,
        specialist=_messaging_search_specialist,
    )
    return ok, err


def send_message_via_ui(app_name: str, contact: str, message: str) -> tuple[bool, str | None]:
    ok, err, _method = run_send_pipeline(
        app_name,
        contact,
        message,
        specialist_send=_messaging_send_specialist,
        specialist_search=_messaging_search_specialist,
    )
    return ok, err


def _method_label(method: str) -> str:
    labels = {
        "specialist": "",
        "screen_scan": " (screen scan)",
        "keyboard": "",
        "uia": " (UI automation)",
        "cache": " (saved position)",
        "vision": " (vision assist)",
        "generic": "",
    }
    return labels.get(method, f" ({method})" if method else "")


def _focus_target_window(app_name: str) -> None:
    n = _normalize_name(app_name)
    if gw is None:
        return
    try:
        wins = gw.getAllTitles()
        target = None
        for t in wins:
            low = _normalize_name(t)
            if not low:
                continue
            if n in low:
                target = t
                break
            if "whatsapp" in n and "whatsapp" in low:
                target = t
                break
            if "instagram" in n and "instagram" in low and not _is_browser_window_title(t):
                target = t
                break
            if "telegram" in n and "telegram" in low:
                target = t
                break
            if "discord" in n and "discord" in low:
                target = t
                break
        if target:
            w = gw.getWindowsWithTitle(target)[0]
            if w.isMinimized:
                w.restore()
            try:
                w.maximize()
            except Exception:
                pass
            w.activate()
            time.sleep(0.35)
    except Exception:
        pass


def _is_target_window_active(app_name: str) -> bool:
    n = _normalize_name(app_name)
    if gw is None:
        return False
    try:
        active = gw.getActiveWindow()
        title = _normalize_name(active.title if active else "")
        if not title:
            return False
        if n in title:
            return True
        for key in (
            "whatsapp", "instagram", "telegram", "discord", "messenger",
            "slack", "signal", "teams", "viber", "skype",
        ):
            if key in n and key in title:
                if key == "instagram" and _is_browser_window_title(active.title if active else ""):
                    return False
                return True
        return False
    except Exception:
        return False


def _search_whatsapp_contact(contact: str) -> tuple[bool, str | None]:
    try:
        pyautogui.FAILSAFE = True
        _focus_target_window("whatsapp")
        if not _is_target_window_active("whatsapp"):
            return False, "whatsapp window not focused"
        # WhatsApp Desktop is most reliable with "new chat" flow.
        # 1) Ctrl+N -> type contact -> down -> enter
        pyautogui.hotkey("ctrl", "n")
        time.sleep(0.6)
        pyautogui.hotkey("ctrl", "a")
        pyautogui.press("backspace")
        pyautogui.write(contact, interval=0.03)
        time.sleep(0.9)
        pyautogui.press("down")
        time.sleep(0.2)
        pyautogui.press("enter")
        time.sleep(0.75)
        if _is_target_window_active("whatsapp"):
            return True, None

        # 2) Fallback search shortcuts on variants/builds.
        for combo in [("ctrl", "k"), ("ctrl", "f"), ("ctrl", "e")]:
            pyautogui.hotkey(*combo)
            time.sleep(0.55)
            pyautogui.hotkey("ctrl", "a")
            pyautogui.press("backspace")
            pyautogui.write(contact, interval=0.03)
            time.sleep(1.0)
            pyautogui.press("down")
            time.sleep(0.22)
            pyautogui.press("enter")
            time.sleep(0.75)
            if _is_target_window_active("whatsapp"):
                return True, None

        return False, "could not open contact picker/search in WhatsApp"
    except Exception as exc:
        return False, str(exc)


def _instagram_handle(contact: str) -> str:
    key = _normalize_name(contact)
    cfg = load_config()
    ig = cfg.get("instagram_contacts", {})
    if isinstance(ig, dict) and key in ig:
        return str(ig[key]).lstrip("@")
    # Best guess: compact name as handle (user can save exact handle with save instagram ...)
    return re.sub(r"[^\w.]", "", contact.lower().replace(" ", ""))


def _is_browser_window_title(title: str) -> bool:
    low = _normalize_name(title)
    return any(b in low for b in ("chrome", "edge", "firefox", "mozilla", "opera", "brave"))


def _instagram_window_rect() -> tuple[int, int, int, int] | None:
    if gw is None:
        return None
    try:
        for title in gw.getAllTitles():
            low = _normalize_name(title)
            if "instagram" not in low or _is_browser_window_title(title):
                continue
            w = gw.getWindowsWithTitle(title)[0]
            return (w.left, w.top, w.width, w.height)
    except Exception:
        pass
    return None


def _click_window_fraction(rect: tuple[int, int, int, int], fx: float, fy: float) -> None:
    left, top, width, height = rect
    x = left + int(width * fx)
    y = top + int(height * fy)
    pyautogui.click(x, y)


def _launch_instagram_desktop() -> None:
    """Launch Instagram desktop app (UWP), never the browser."""
    uwp = discover_uwp_apps()
    if "instagram" in uwp:
        launch_target(uwp["instagram"])
        return
    start = discover_start_menu_apps()
    if "instagram" in start:
        launch_target(start["instagram"])


def _ensure_instagram_desktop_ready() -> tuple[bool, str | None]:
    rect = _instagram_window_rect()
    if not rect:
        _launch_instagram_desktop()
        time.sleep(3.5)
        _focus_target_window("instagram")
        rect = _instagram_window_rect()
    if not rect:
        return False, "instagram desktop app window not found (install/login Instagram app)"
    if not _is_target_window_active("instagram"):
        _focus_target_window("instagram")
        time.sleep(0.4)
    return True, None


def _instagram_search_text(contact: str) -> str:
    """Use the name the user said; fall back to saved @ handle."""
    raw = (contact or "").strip()
    if raw:
        return raw
    return _instagram_handle(contact)


def _instagram_uia_search(handle: str) -> tuple[bool, str | None]:
    """Use Windows UI Automation to find Search / New message controls."""
    try:
        import uiautomation as auto
    except ImportError:
        return False, "uiautomation missing"

    win = None
    for ctrl in auto.GetRootControl().GetChildren():
        name = (ctrl.Name or "").lower()
        if ctrl.ControlTypeName != "WindowControl":
            continue
        if "instagram" not in name or _is_browser_window_title(ctrl.Name or ""):
            continue
        win = ctrl
        break
    if not win:
        return False, "uia: instagram window not found"

    win.SetFocus()
    time.sleep(0.7)

    def walk(node, depth=0):
        if depth > 35:
            return
        yield node
        for child in node.GetChildren():
            yield from walk(child, depth + 1)

    # Find search box and type handle.
    for node in walk(win):
        try:
            nm = (node.Name or "").lower()
            if node.ControlTypeName != "EditControl":
                continue
            if "search" in nm or nm in ("", "to:") or "recipient" in nm:
                node.Click()
                time.sleep(0.3)
                pyperclip.copy(handle)
                pyautogui.hotkey("ctrl", "a")
                pyautogui.press("backspace")
                pyautogui.hotkey("ctrl", "v")
                time.sleep(1.2)
                pyautogui.press("down")
                pyautogui.press("enter")
                time.sleep(0.8)
                return True, None
        except Exception:
            continue
    return False, "uia: search field not found"


def _instagram_compose_search(contact: str) -> tuple[bool, str | None]:
    """Search icon → panel → top result → Message."""
    from instagram_flow import instagram_compose_flow

    query = _instagram_search_text(contact)
    if not query:
        return False, "no contact name to search"
    ready, err = _ensure_instagram_desktop_ready()
    if not ready:
        return False, err
    rect = _instagram_window_rect()
    if not rect:
        return False, "instagram desktop window not found"
    _focus_target_window("instagram")
    time.sleep(0.5)
    ok, err = instagram_compose_flow(rect, query, message=None)
    if ok:
        return True, None
    ok2, err2 = _instagram_uia_search(query)
    if ok2:
        from ui_common import uia_click_button

        uia_click_button("instagram", "message", desktop_only=True)
        return True, None
    return False, err or err2 or "instagram search failed"


def _search_instagram_contact(contact: str) -> tuple[bool, str | None]:
    return _instagram_compose_search(contact)


def _send_instagram_message(contact: str, message: str) -> tuple[bool, str | None]:
    from instagram_flow import instagram_compose_flow

    query = _instagram_search_text(contact)
    if not query:
        return False, "no contact name to search"
    ready, err = _ensure_instagram_desktop_ready()
    if not ready:
        return False, err
    rect = _instagram_window_rect()
    if not rect:
        return False, "instagram desktop window not found"
    _focus_target_window("instagram")
    time.sleep(0.5)
    ok, err = instagram_compose_flow(rect, query, message=message)
    if ok:
        return True, None
    ok2, err2 = _instagram_uia_search(query)
    if not ok2:
        return False, err or err2
    from ui_common import uia_click_button, uia_send_message

    uia_click_button("instagram", "message", desktop_only=True)
    time.sleep(0.5)
    return uia_send_message("instagram", message, desktop_only=True)


def _send_whatsapp_message(contact: str, message: str) -> tuple[bool, str | None]:
    phone = _resolve_contact_phone(contact)
    if phone:
        try:
            webbrowser.open(f"https://wa.me/{phone}?text={quote_plus(message)}")
            return True, None
        except Exception as exc:
            return False, f"could not open WhatsApp direct link: {exc}"

    ok, err = _search_whatsapp_contact(contact)
    if not ok:
        pair_hint = (
            "whatsapp may not be paired yet. Open WhatsApp and complete QR/link-device login first, "
            "or use a phone number in the command (e.g. send message to +91XXXXXXXXXX on whatsapp ...)."
        )
        return False, f"{err}; {pair_hint}"
    try:
        _focus_target_window("whatsapp")
        if not _is_target_window_active("whatsapp"):
            return False, "whatsapp window lost focus before send"
        time.sleep(0.25)
        # Paste from clipboard for reliable long/non-ascii content.
        pyperclip.copy(message)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.15)
        pyautogui.press("enter")
        time.sleep(0.35)
        if not _is_target_window_active("whatsapp"):
            return False, "send key may not have gone to whatsapp"
        return True, None
    except Exception as exc:
        return False, str(exc)


def _normalize_voice_text(text: str) -> str:
    t = text.strip()
    t = re.sub(r"\bwhat'?s\s+app\b", "whatsapp", t, flags=re.IGNORECASE)
    t = re.sub(r"\bwhat\s+app\b", "whatsapp", t, flags=re.IGNORECASE)
    t = re.sub(r"\bwhat'?s\s+up\b", "whatsapp", t, flags=re.IGNORECASE)
    t = re.sub(r"\bwhatsup\b", "whatsapp", t, flags=re.IGNORECASE)
    t = re.sub(r"\bwats?app\b", "whatsapp", t, flags=re.IGNORECASE)
    t = re.sub(r"\bmy\s+whatsapp\b", "whatsapp", t, flags=re.IGNORECASE)
    t = re.sub(r"\binsat\b", "instagram", t, flags=re.IGNORECASE)
    t = re.sub(r"\binsta\b", "instagram", t, flags=re.IGNORECASE)
    t = re.sub(r"\bmy\s+instagram\b", "instagram", t, flags=re.IGNORECASE)
    return " ".join(t.split())


def parse_whatsapp_intent(user: str):
    low = user.lower()
    if "whatsapp" not in low:
        return None
    m_send = re.search(
        r"(?:send\s+(?:a\s+)?message\s+to|message)\s+(.+?)\s+on\s+whatsapp\s+(?:saying|that says|with message|message)\s*(?::|-)?\s*(.+)$",
        user,
        flags=re.IGNORECASE,
    )
    if m_send:
        return ("send", m_send.group(1).strip(), m_send.group(2).strip())
    m_search = re.search(
        r"(?:search(?:\s+for)?|find|look\s+up)\s+(.+?)\s+on\s+whatsapp$",
        user,
        flags=re.IGNORECASE,
    )
    if m_search:
        return ("search", m_search.group(1).strip())
    return None


def force_whatsapp_intent(user: str):
    """Best-effort final router so WhatsApp requests never fall to generic AI."""
    low = user.lower()
    if "whatsapp" not in low:
        return None

    # Prefer explicit parser first.
    parsed = parse_whatsapp_intent(user)
    if parsed:
        return parsed

    has_send = any(k in low for k in ("send", "message", "text"))
    has_search = any(k in low for k in ("search", "find", "look up"))
    if has_send:
        # Extract <contact> and <message> from common free-form wording.
        m = re.search(
            r"(?:send|message|text)\s+(?:a\s+message\s+to\s+|to\s+)?(.+?)\s+(?:on|in|via|using)\s+whatsapp(?:\s+(?:saying|that says|with message|message)\s*(?::|-)?\s*(.+))?$",
            user,
            flags=re.IGNORECASE,
        )
        if m:
            contact = (m.group(1) or "").strip().removeprefix("to ").strip()
            message = (m.group(2) or "").strip()
            if contact:
                return ("send", contact, message)
        return ("ask_send", "", "")

    if has_search:
        m = re.search(
            r"(?:search(?:\s+for)?|find|look\s+up)\s+(.+?)\s+(?:on|in|via|using)\s+whatsapp$",
            user,
            flags=re.IGNORECASE,
        )
        if m and m.group(1).strip():
            return ("search", m.group(1).strip())
        return ("ask_search", "")

    return None


def _looks_like_messaging_automation(user: str) -> bool:
    try:
        from intent_brain import is_messaging_automation_text

        return is_messaging_automation_text(user)
    except ImportError:
        low = user.lower()
        app = _detect_messaging_app_in_text(low)
        if not app:
            return False
        return any(
            k in low
            for k in (
                "send", "message", "text", "dm", "search", "find",
                "look up", "ping", "notify", "tell",
            )
        )


def _ai_reply_looks_like_fake_send(reply: str) -> bool:
    low = (reply or "").lower()
    markers = (
        "sending message", "message sent", "i've sent", "i sent",
        "delivered to", "i'll send", "i will send", "sent to",
    )
    apps = ("whatsapp", "instagram", "telegram", "discord", "messenger")
    return any(m in low for m in markers) and any(a in low for a in apps)


def _looks_like_direct_message_request(user: str) -> bool:
    low = user.lower()
    return any(k in low for k in ("send", "message", "text")) and (
        _detect_messaging_app_in_text(low) is not None
        or bool(re.search(r"\+?\d[\d\s-]{7,}", low))
    )


def _is_retry_message_request(user: str) -> bool:
    low = user.lower().strip()
    return low in {
        "not sent",
        "did not send",
        "didn't send",
        "send again",
        "retry",
        "try again",
        "resend",
    }


def _is_followup_send_request(user: str) -> bool:
    low = user.lower()
    if re.search(r"\b(send|text|message)\s+them\b", low):
        return False
    return (
        any(k in low for k in ("send", "message", "text"))
        and bool(re.search(r"\b(him|her)\b", low))
    )


def _extract_followup_message(user: str) -> str:
    m = re.search(
        r"(?:saying|that says|with message|message)\s*(?::|-)?\s*(.+)$",
        user,
        flags=re.IGNORECASE,
    )
    if m and m.group(1).strip():
        return m.group(1).strip()
    return ""


def _offline_chat_reply(user: str) -> str:
    t = (user or "").strip().lower()
    if any(w in t for w in ("hello", "hi", "hey")):
        return (
            "Hey! I am CIBER. Talk naturally — e.g. text Raj on Instagram saying I'm late, "
            "or find someone on WhatsApp. Add a Groq key in Settings for smarter understanding."
        )
    if "how are you" in t:
        return "Running smoothly and ready to help. What should we do next?"
    if "what can you do" in t or "help" == t:
        return (
            "I can open apps, search the web, tell time/date, take screenshots, "
            "and automate messaging on WhatsApp, Instagram, Telegram, Discord, and more."
        )
    if "thanks" in t or "thank you" in t:
        return "Anytime. I am ready for the next command."
    if "time" in t:
        now = datetime.datetime.now().strftime("%I:%M %p")
        return f"It is {now}."
    if "date" in t or "day" in t:
        today = datetime.datetime.now().strftime("%A, %d %B %Y")
        return f"Today is {today}."
    return (
        "I can chat in basic mode without API key. For smarter answers, add your Groq key in Settings. "
        "Meanwhile, tell me a command and I will execute it."
    )


def _extract_phone_number(text: str) -> str | None:
    digits = re.sub(r"[^\d]", "", text or "")
    # Accept 10-15 digits for international/local style numbers.
    if 10 <= len(digits) <= 15:
        return digits
    return None


def _resolve_contact_phone(contact: str) -> str | None:
    direct = _extract_phone_number(contact)
    if direct:
        return direct
    cfg = load_config()
    contacts = cfg.get("contacts", {})
    if not isinstance(contacts, dict):
        return None
    return contacts.get(_normalize_name(contact))
