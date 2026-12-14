const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

function getAuthHeaders(extraHeaders = {}, tokenOverride = null) {
  const token = tokenOverride || localStorage.getItem("jarvis_token");
  return {
    ...extraHeaders,
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function parseError(res, fallbackMessage) {
  const errData = await res.json().catch(() => ({}));
  return new Error(errData.detail || fallbackMessage);
}

export async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE_URL}/api/health`);
    if (!res.ok) return false;
    const data = await res.json();
    return data.status === "ok";
  } catch {
    return false;
  }
}

export async function sendCommand(text, sessionId = null, token = null) {
  const res = await fetch(`${API_BASE_URL}/api/command`, {
    method: "POST",
    headers: getAuthHeaders({ "Content-Type": "application/json" }, token),
    body: JSON.stringify({ text, session_id: sessionId }),
  });

  if (!res.ok) {
    throw await parseError(res, "Backend request failed");
  }

  return await res.json(); // { reply, action, session_id }
}

export async function getSystemVitals() {
  const res = await fetch(`${API_BASE_URL}/api/system`);
  if (!res.ok) {
    throw await parseError(res, "Failed to fetch system vitals");
  }
  return await res.json(); // { cpu, ram, battery, charging }
}

export async function getHistory(token = null) {
  const res = await fetch(`${API_BASE_URL}/api/history`, {
    headers: getAuthHeaders({}, token),
  });
  if (!res.ok) {
    throw await parseError(res, "Failed to fetch chat history");
  }
  const data = await res.json();
  return data.history ?? data.messages ?? [];
}

export async function clearHistory(token = null) {
  const res = await fetch(`${API_BASE_URL}/api/history`, {
    method: "DELETE",
    headers: getAuthHeaders({}, token),
  });
  if (!res.ok) {
    throw await parseError(res, "Failed to clear chat history");
  }
  return await res.json();
}