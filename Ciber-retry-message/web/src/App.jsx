import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import GhostCursor from './components/GhostCursor';
import LogoLoop from './components/LogoLoop';
import { getApps, getHealth, listen, refreshApps, sendCommand } from './api';

const QUICK = [
  ['Chrome', 'open chrome'],
  ['Spotify', 'open spotify'],
  ['Discord', 'open discord'],
  ['WhatsApp', 'open whatsapp'],
  ['Instagram', 'open instagram'],
  ['VS Code', 'open vscode'],
  ['Terminal', 'open terminal'],
  ['Steam', 'open steam'],
  ['Notepad', 'open notepad'],
  ['Calculator', 'open calculator'],
  ['YouTube', 'play lofi beats'],
  ['Google', 'open google'],
  ['Screenshot', 'screenshot'],
  ['Time', 'what time is it'],
];

export default function App() {
  const [view, setView] = useState('assistant');
  const [messages, setMessages] = useState([
    { role: 'assistant', text: "Hello! I'm CIBER. Move your mouse to see the ghost trail. Ask me to open apps, search, or use the mic." },
  ]);
  const [input, setInput] = useState('');
  const [status, setStatus] = useState('Connecting…');
  const [aiOnline, setAiOnline] = useState(false);
  const [appCount, setAppCount] = useState(0);
  const [apps, setApps] = useState([]);
  const [filter, setFilter] = useState('');
  const [typing, setTyping] = useState(false);
  const [listening, setListening] = useState(false);
  const chatRef = useRef(null);

  const scrollBottom = () => {
    requestAnimationFrame(() => {
      if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight;
    });
  };

  const refreshHealth = useCallback(async () => {
    try {
      const h = await getHealth();
      setAppCount(h.app_count);
      setAiOnline(h.ai_ready);
      setStatus(h.status || `Ready · ${h.app_count} apps`);
    } catch {
      setStatus('API offline — run: python server.py');
    }
  }, []);

  const loadApps = useCallback(async () => {
    try {
      const data = await getApps();
      setApps(data.apps || []);
    } catch { /* ignore */ }
  }, []);

  useEffect(() => {
    refreshHealth();
    loadApps();
    const t = setInterval(refreshHealth, 8000);
    return () => clearInterval(t);
  }, [refreshHealth, loadApps]);

  useEffect(scrollBottom, [messages, typing]);

  const submit = useCallback(async (text) => {
    const cmd = (text || input).trim();
    if (!cmd) return;
    setInput('');
    setMessages((m) => [...m, { role: 'user', text: cmd }]);
    setTyping(true);
    setStatus('Processing…');
    try {
      const res = await sendCommand(cmd);
      setMessages((m) => [...m, { role: 'assistant', text: res.message }]);
      if (res.history) {
        setMessages(res.history.map((h) => ({ role: h.role === 'assistant' ? 'assistant' : 'user', text: h.text })));
      }
      refreshHealth();
    } catch {
      setMessages((m) => [...m, { role: 'assistant', text: 'Could not reach CIBER API. Start python server.py' }]);
    }
    setTyping(false);
  }, [input, refreshHealth]);

  const loopLogos = useMemo(
    () =>
      QUICK.map(([label, cmd]) => ({
        node: (
          <button type="button" className="loop-pill" onClick={() => submit(cmd)}>
            {label}
          </button>
        ),
        title: label,
      })),
    [submit]
  );

  const onListen = async () => {
    if (listening) return;
    setListening(true);
    setStatus('🎙 Listening…');
    try {
      const { text } = await listen();
      if (text) await submit(text);
      else setStatus('No speech detected');
    } catch {
      setStatus('Mic error');
    }
    setListening(false);
    refreshHealth();
  };

  const filteredApps = apps.filter((a) => !filter || a.includes(filter.toLowerCase()));

  return (
    <div className="ciber-root">
      <GhostCursor
        color="#00f0ff"
        brightness={1.1}
        edgeIntensity={0.15}
        trailLength={50}
        inertia={0.5}
        grainIntensity={0.05}
        bloomStrength={0.15}
        bloomRadius={1}
        bloomThreshold={0.025}
        fadeDelayMs={1000}
        fadeDurationMs={1500}
        mixBlendMode="screen"
        zIndex={1}
      />

      <div className="ciber-app">
        <header className="titlebar">
          <span className="logo">◆ CIBER</span>
          <span className="sub">— AI Desktop Assistant</span>
        </header>

        <div className="body">
          <aside className="sidebar">
            <div className="sb-title">CIBER</div>
            <div className="sb-sub">AI Desktop Assistant</div>

            <nav className="nav">
              <button type="button" className={view === 'assistant' ? 'active' : ''} onClick={() => setView('assistant')}>💬 Assistant</button>
              <button type="button" className={view === 'apps' ? 'active' : ''} onClick={() => setView('apps')}>⊞ Apps</button>
              <button type="button" className={view === 'settings' ? 'active' : ''} onClick={() => setView('settings')}>⚙ Settings</button>
            </nav>

            <div className="qa-label">Quick Actions</div>
            <button type="button" className="qa-btn" onClick={() => submit('screenshot')}>📸 Screenshot</button>
            <button type="button" className="qa-btn" onClick={() => submit('what time is it')}>⏱ Time</button>
            <button type="button" className="qa-btn" onClick={() => submit('open google')}>🔍 Google</button>

            <div className="sb-footer">{appCount} apps installed</div>
          </aside>

          <main className="main">
            <div className="main-header">
              <h1 className="main-title"><span>{view[0].toUpperCase()}</span>{view.slice(1)}</h1>
              {view === 'assistant' && (
                <button type="button" className="clear-btn" onClick={() => setMessages([{ role: 'assistant', text: 'Chat cleared.' }])}>Clear Chat</button>
              )}
              {view === 'apps' && (
                <button type="button" className="clear-btn" onClick={async () => { await refreshApps(); loadApps(); refreshHealth(); }}>↻ Refresh</button>
              )}
            </div>

            <div className="content">
              {view === 'assistant' && (
                <div className="chat" ref={chatRef}>
                  {messages.map((m, i) => (
                    <div key={i} className={`msg ${m.role}`}>
                      <div className="msg-label">{m.role === 'user' ? 'You' : 'CIBER'}</div>
                      <div className="bubble">{m.text}</div>
                    </div>
                  ))}
                  {typing && (
                    <div className="msg bot">
                      <div className="bubble typing"><span /><span /><span /></div>
                    </div>
                  )}
                </div>
              )}

              {view === 'apps' && (
                <>
                  <input
                    placeholder="Filter apps…"
                    value={filter}
                    onChange={(e) => setFilter(e.target.value)}
                    style={{ width: '100%', marginBottom: 12, padding: 10, borderRadius: 8, border: '1px solid var(--border)', background: 'var(--bg3)', color: 'var(--text)' }}
                  />
                  <div className="apps-grid">
                    {filteredApps.map((name) => (
                      <button key={name} type="button" className="app-tile" onClick={() => { setView('assistant'); submit(`open ${name}`); }}>
                        {name.replace(/\b\w/g, (c) => c.toUpperCase())}
                      </button>
                    ))}
                  </div>
                </>
              )}

              {view === 'settings' && (
                <div className="settings-card">
                  <h3 style={{ color: 'var(--c)', marginBottom: 8 }}>Desktop mode</h3>
                  <p style={{ color: 'var(--muted)', fontSize: 13, lineHeight: 1.5 }}>
                    This React UI uses GhostCursor + your Python engine via API.<br />
                    Run <code>python server.py</code> in another terminal for dev, or use <code>python main.py --web</code> for the packaged window.
                  </p>
                  <p style={{ marginTop: 12, color: 'var(--muted)', fontSize: 12 }}>
                    Set GROQ_API_KEY in your environment for AI chat. Classic tray/hotkey UI: <code>python main.py</code>
                  </p>
                </div>
              )}
            </div>

            {view === 'assistant' && (
              <>
                <div className="ql-bar">
                  <div className="ql-label">Quick Launch</div>
                  <div className="logo-loop-wrap">
                    <LogoLoop
                      logos={loopLogos}
                      speed={100}
                      direction="left"
                      logoHeight={30}
                      gap={36}
                      hoverSpeed={0}
                      scaleOnHover
                      fadeOut
                      fadeOutColor="#070b18"
                      ariaLabel="Quick launch commands"
                    />
                  </div>
                </div>
                <div className="input-bar">
                  <input
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && submit()}
                    placeholder="Ask CIBER anything…"
                  />
                  <button type="button" className={`mic-btn ${listening ? 'active' : ''}`} onClick={onListen} title="Voice">🎙</button>
                  <button type="button" className="send-btn" onClick={() => submit()}>SEND</button>
                </div>
              </>
            )}

            <footer className="statusbar">
              <span>{status}</span>
              <span className={aiOnline ? 'online' : ''}>{aiOnline ? '● AI online' : '● AI offline'}</span>
            </footer>
          </main>
        </div>
      </div>
    </div>
  );
}
