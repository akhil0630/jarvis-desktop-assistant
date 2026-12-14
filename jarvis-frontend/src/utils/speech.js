// Browser Speech-to-Text (Ears)
export function createSpeechRecognizer({
  lang = "en-US",
  interimResults = false,
  continuous = false,
  onStart,
  onResult,
  onError,
  onEnd,
} = {}) {
  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  if (!SpeechRecognition) {
    return null;
  }

  const recognition = new SpeechRecognition();
  recognition.lang = lang;
  recognition.interimResults = interimResults;
  recognition.continuous = continuous;

  recognition.onstart = () => {
    onStart?.();
  };

  recognition.onresult = (event) => {
    const transcript = event.results?.[0]?.[0]?.transcript?.trim();
    if (transcript) {
      onResult?.(transcript);
    }
  };

  recognition.onerror = (event) => {
    onError?.(event.error);
  };

  recognition.onend = () => {
    onEnd?.();
  };

  return recognition;
}

// Stop any active or queued speech
export function stopSpeaking() {
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}

// Browser Text-to-Speech (Mouth)
export function speakText(
  text,
  { lang = "en-US", rate = 1.05, pitch = 1.0, onStart, onEnd } = {}
) {
  const cleaned = (text || "").replace(/[*_`#]+/g, "").trim();

  if (!("speechSynthesis" in window) || !cleaned) {
    onEnd?.();
    return;
  }

  window.speechSynthesis.cancel(); // Clear any previous or queued speech
  const utterance = new SpeechSynthesisUtterance(cleaned);
  utterance.lang = lang;
  utterance.rate = rate;
  utterance.pitch = pitch;

  utterance.onstart = () => onStart?.();
  utterance.onend = () => onEnd?.();
  utterance.onerror = () => onEnd?.();

  window.speechSynthesis.speak(utterance);
}