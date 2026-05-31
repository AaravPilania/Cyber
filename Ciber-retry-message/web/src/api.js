const API = '';

export async function getHealth() {
  const r = await fetch(`${API}/api/health`);
  return r.json();
}

export async function getApps() {
  const r = await fetch(`${API}/api/apps`);
  return r.json();
}

export async function sendCommand(text) {
  const r = await fetch(`${API}/api/command`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });
  return r.json();
}

export async function listen() {
  const r = await fetch(`${API}/api/listen`, { method: 'POST' });
  return r.json();
}

export async function refreshApps() {
  const r = await fetch(`${API}/api/apps/refresh`, { method: 'POST' });
  return r.json();
}

export async function saveConfig(patch) {
  const r = await fetch(`${API}/api/config`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(patch),
  });
  return r.json();
}
