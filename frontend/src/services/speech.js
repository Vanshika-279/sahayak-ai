let player;
export function stopSpeaking() { player?.pause(); window.speechSynthesis?.cancel(); }
/** Plays server audio; otherwise uses the browser voice. Returns a warning string or "". */
export function speak(msg, rate = 0.85) {
  stopSpeaking();
  if (msg.audio) { player = new Audio(msg.audio); player.play().catch(() => {}); return ""; }
  const synth = window.speechSynthesis;
  if (!synth) return "This browser cannot speak.";
  const code = msg.language === "te" ? "te" : "en";
  const voice = synth.getVoices().find((v) => v.lang.toLowerCase().startsWith(code));
  const u = new SpeechSynthesisUtterance(msg.answer.replace(/https?:\/\/\S+/g, ""));
  u.lang = code + "-IN"; u.rate = rate; if (voice) u.voice = voice;
  synth.speak(u);
  return voice || !synth.getVoices().length ? "" : code === "te" ? "ఈ పరికరంలో తెలుగు స్వరం లేదు. (No Telugu voice on this device.)" : "";
}
