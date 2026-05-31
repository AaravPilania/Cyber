# CIBER — AI Desktop Assistant

Cyber-style voice + chat assistant for Windows. Open apps, search the web, screenshots, and AI chat.

## Quick start (default — unified desktop app)

```powershell
cd "c:\Users\Harshan Jay\Ciber"
pip install -r requirements.txt
python main.py
```

This launches:

- **Neural splash** + monochrome assistant UI (`ciber.html`)
- **Ghost cursor** trail + scrolling quick-launch bar
- **System tray** (always running in background)
- **Wake word** — say “hey ciber” (enabled by default)
- **Hotkey** — `Ctrl+Shift+C` to open and listen
- Real commands: open apps, screenshot, time, Groq AI (`GROQ_API_KEY`)

Close the window → minimizes to tray (does not quit). Use tray **Quit** to exit.

| Mode | Command |
|------|---------|
| Default app | `python main.py` |
| Classic CustomTkinter UI | `python main.py --ctk` |
| React + GhostCursor build | `python main.py --web` |
| Terminal only | `python main.py --cli` |

## React web UI (optional)

Animated cyan ghost cursor follows your mouse across the whole app.

### One-time setup

```powershell
cd web
npm install
npm run build
cd ..
pip install fastapi uvicorn pywebview
```

### Run (one command — recommended)

Close any old `python server.py` window first, then:

```powershell
python main.py --web
```

This starts the API + opens the CIBER window (or your browser as fallback).

### Or: server + browser

```powershell
python server.py
```

Then open http://127.0.0.1:8765 in Chrome/Edge.

### Development (hot reload)

Terminal 1:

```powershell
python server.py
```

Terminal 2:

```powershell
cd web
npm run dev
```

Open http://localhost:5173

> Do **not** run `server.py` and `main.py --web` at the same time unless the API is already up — both use port **8765**.

## Desktop app mode (tray + hotkey + wake word)

| Feature | How |
|---------|-----|
| **Global hotkey** | `Ctrl+Shift+C` — show CIBER and start listening |
| **System tray** | Close button hides to tray; right-click icon for Show / Voice / Quit |
| **Wake word** | Enable in **Settings → Desktop integration** — say *"hey ciber"* |
| **Start in tray** | `python main.py --tray` or enable in Settings |

### Settings (in app)

Open **Settings** tab:

- Groq API key (AI chat)
- Voice on/off
- Global hotkey on/off
- Wake word on/off
- Minimize to tray on close
- Start hidden in tray

## Build a real `.exe`

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

Then run:

```text
dist\CIBER\CIBER.exe
```

Create a desktop shortcut:

```powershell
powershell -ExecutionPolicy Bypass -File install_shortcut.ps1
```

Pin `CIBER.exe` to taskbar for one-click access.

## Custom hotkey (Windows)

1. Build or locate `CIBER.exe`
2. Open **Settings** in CIBER to confirm hotkey (`ctrl+shift+c`)
3. Optional: use [PowerToys Keyboard Manager](https://learn.microsoft.com/en-us/windows/powertoys/keyboard-manager) to remap to any key you want

> Global hotkey uses the `keyboard` library. Run terminal/IDE as normal user; some apps may need admin for global hooks.

## API key

Get a free key at [console.groq.com](https://console.groq.com), then paste in **Settings** or:

```powershell
$env:GROQ_API_KEY = "your-key-here"
```

## Commands

| Say or type | Action |
|-------------|--------|
| `open spotify` | Launch app |
| `open whatsapp` | Launch Store/desktop app |
| `search cats` | Google search |
| `play lofi beats` | YouTube search |
| `screenshot` | Save PNG |
| `what time is it` | Tell time |

## Terminal mode

```powershell
python main.py --cli
```
