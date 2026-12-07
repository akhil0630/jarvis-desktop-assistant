// Simulates network delay + dummy JARVIS responses for Phase 1 testing
export async function sendDummyCommand(text) {
  await new Promise((resolve) => setTimeout(resolve, 600));

  const lower = text.toLowerCase();

  if (lower.includes("time")) {
    const now = new Date().toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });
    return { reply: `The current time is ${now}.`, action: "get_time" };
  }

  if (lower.includes("status") || lower.includes("system")) {
    return {
      reply: "All frontend systems are online. Waiting for backend link.",
      action: "system_status",
    };
  }

  if (lower.includes("hello") || lower.includes("hi") || lower.includes("jarvis")) {
    return {
      reply: "Hello. JARVIS interface is online and ready for your command.",
      action: "greeting",
    };
  }

  return {
    reply: `I heard you say: "${text}". Connect my backend in Phase 2 to execute real actions.`,
    action: "echo",
  };
}