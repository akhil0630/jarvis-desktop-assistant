export async function sendCommandStream({
  apiBase,
  token,
  text,
  sessionId = null,
  onEvent,
  signal,
}) {
  const authToken = token || localStorage.getItem("jarvis_token");

  const res = await fetch(`${apiBase}/api/command/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
    },
    body: JSON.stringify({ text, session_id: sessionId }),
    signal,
  });

  if (!res.ok || !res.body) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(
      errData.detail || `Stream failed with status ${res.status}`
    );
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  const processFrame = (frame) => {
    const dataLines = frame
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trim());

    if (dataLines.length === 0) return;

    const payload = dataLines.join("\n");
    if (!payload || payload === "[DONE]") return;

    try {
      const event = JSON.parse(payload);
      onEvent?.(event);
    } catch (err) {
      console.warn("[SSE] Failed to parse event payload:", payload, err);
    }
  };

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const frames = buffer.split(/\r?\n\r?\n/);
      buffer = frames.pop() || "";

      for (const frame of frames) {
        processFrame(frame);
      }
    }

    // Flush any remaining bytes and process a trailing frame if present
    buffer += decoder.decode();
    if (buffer.trim()) {
      processFrame(buffer);
    }
  } finally {
    reader.releaseLock();
  }
}