const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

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

export async function sendCommand(text) {
  const res = await fetch(`${API_BASE_URL}/api/command`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || "Backend request failed");
  }

  return await res.json(); // { reply, action }
}

export async function getSystemVitals() {
  const res = await fetch(`${API_BASE_URL}/api/system`);
  if (!res.ok) {
    throw new Error("Failed to fetch system vitals");
  }
  return await res.json(); // { cpu, ram, battery, charging }
}

export async function getHistory() {
  const res = await fetch(`${API_BASE_URL}/api/history`);
  if (!res.ok) {
    throw new Error("Failed to fetch chat history");
  }
  const data = await res.json();
  return data.messages || [];
}

export async function clearHistory() {
  const res = await fetch(`${API_BASE_URL}/api/history`, {
    method: "DELETE",
  });
  if (!res.ok) {
    throw new Error("Failed to clear chat history");
  }
  return await res.json();
}