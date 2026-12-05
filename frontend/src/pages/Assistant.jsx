
import { useEffect, useRef, useState } from "react";
import {
  Mic,
  Square,
  Volume2,
  RotateCcw,
  Send,
  Trash2
} from "lucide-react";

import { api } from "../services/api.js";
import { speak, stopSpeaking } from "../services/speech.js";
import { Alert, Sources } from "../components/ui.jsx";

export default function Assistant({ lang, t, chat, setChat }) {
  const [state, setState] = useState("idle");
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const [health, setHealth] = useState(null);
  const [healthLoading, setHealthLoading] = useState(true);

  const rec = useRef(null);
  const { messages = [], sessionId } = chat;

  const useWhisper = Boolean(health?.whisper) && lang !== "te";

  useEffect(() => {
    let live = true;

    api.health()
      .then((r) => {
        if (live) setHealth(r);
      })
      .catch((e) => {
        if (live) setError(e.message);
      })
      .finally(() => {
        if (live) setHealthLoading(false);
      });

    return () => {
      live = false;
      rec.current?.cancel();
      stopSpeaking();
    };
  }, []);

  function done(r) {
    setChat((c) => ({
      sessionId: r.session_id,
      messages: [...c.messages, r]
    }));

    setError(speak(r));
    setState("idle");
  }

  const fail = (e) => {
    setError(e.message);
    setState("idle");
  };

  function ask(q) {
    if (!q.trim() || state === "busy" || state === "recording") return;

    stopSpeaking();
    setState("busy");
    setError("");
    setText("");

    api.chat(q, lang, sessionId).then(done).catch(fail);
  }

  async function startWhisper() {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: true
    });

    let mr;

    try {
      mr = new MediaRecorder(stream);
    } catch (e) {
      stream.getTracks().forEach((track) => track.stop());
      throw e;
    }

    const parts = [];
    let cancelled = false;

    const timer = setTimeout(() => {
      if (mr.state === "recording") mr.stop();
    }, 45000);

    mr.ondataavailable = (e) => {
      if (e.data.size > 0) parts.push(e.data);
    };

    mr.onerror = () => {
      clearTimeout(timer);
      stream.getTracks().forEach((track) => track.stop());
      fail(new Error("Recording failed. Please try again."));
    };

    mr.onstop = () => {
      clearTimeout(timer);
      stream.getTracks().forEach((track) => track.stop());

      if (cancelled) return;

      setState("busy");

      api.voice(
        new Blob(parts, { type: mr.mimeType }),
        lang,
        sessionId
      ).then(done).catch(fail);
    };

    mr.start();

    rec.current = {
      stop: () => mr.state === "recording" && mr.stop(),
      cancel: () => {
        cancelled = true;
        clearTimeout(timer);
        if (mr.state === "recording") mr.stop();
        else stream.getTracks().forEach((track) => track.stop());
      }
    };
  }

  function startBrowser() {
    const SR =
      window.SpeechRecognition ||
      window.webkitSpeechRecognition;

    if (!SR) {
      throw new Error(
        "Voice input is not available in this browser. Please type your question."
      );
    }

    const r = new SR();
    r.lang = lang === "te" ? "te-IN" : "en-IN";

    let heard = "";
    let cancelled = false;
    let failed = false;

    r.onresult = (e) => {
      heard = e.results[0][0].transcript;
    };

    r.onerror = (e) => {
      failed = true;

      if (e.error === "not-allowed") {
        setError("Please allow microphone access in your browser.");
      } else {
        setError("Microphone error: " + e.error);
      }
    };

    r.onend = () => {
      setState("idle");

      if (cancelled || failed) return;

      if (heard) {
        ask(heard);
      } else {
        setError(
          lang === "te"
            ? "మీ మాట వినబడలేదు. మళ్ళీ ప్రయత్నించండి."
            : "I did not hear you. Please try again."
        );
      }
    };

    r.start();

    rec.current = {
      stop: () => r.stop(),
      cancel: () => {
        cancelled = true;
        r.abort();
      }
    };
  }

  async function mic() {
    if (state === "recording") {
      return rec.current?.stop();
    }

    if (state === "busy" || healthLoading) return;

    stopSpeaking();
    setError("");

    try {
      if (useWhisper) {
        await startWhisper();
      } else {
        startBrowser();
      }

      setState("recording");
    } catch (e) {
      fail(
        e.name === "NotAllowedError"
          ? new Error("Please allow the microphone.")
          : e
      );
    }
  }

  const utilityButton =
    "inline-flex items-center gap-2 rounded-xl border border-[#D8E2CE] bg-[#FFFDF6] px-4 py-2.5 text-sm font-medium text-[#454B40] transition-colors hover:bg-[#F5D5C1]";

  return (
    <div className="space-y-7">

      {/* Voice assistant */}
      <section className="rounded-3xl border border-[#D5E2CC] bg-[#FFFDF6] px-5 py-9 text-center sm:px-8">

        <p className="mb-7 text-base font-normal text-[#454B40]">
          {lang === "te"
            ? "ప్రభుత్వ పథకాల గురించి అడగండి"
            : "Ask me about government schemes"}
        </p>

        {/* Microphone */}
        <button
          type="button"
          onClick={mic}
          disabled={state === "busy" || healthLoading || !health}
          aria-label={state === "recording" ? t.stop : t.tap}
          className={`mx-auto flex h-36 w-36 items-center justify-center rounded-full text-white transition-all duration-300 disabled:cursor-not-allowed disabled:opacity-50 sm:h-40 sm:w-40 ${
            state === "recording"
              ? "animate-pulse bg-[#B9512B] ring-8 ring-[#D36135]/20"
              : "bg-[#D36135] hover:bg-[#B9512B] hover:shadow-lg hover:shadow-[#D36135]/20"
          }`}
        >
          {state === "recording"
            ? <Square size={48} strokeWidth={1.6} />
            : <Mic size={57} strokeWidth={1.5} />}
        </button>

        <p aria-live="polite" className="mt-6 text-lg font-medium text-[#343A32]">
          {healthLoading
            ? (lang === "te" ? "లోడ్ అవుతోంది..." : "Connecting...")
            : state === "recording"
              ? t.listening
              : state === "busy"
                ? t.thinking
                : t.tap}
        </p>

        {health && !useWhisper && (
          <p className="mt-2 text-sm font-normal text-[#62695D]">
            {lang === "te"
              ? "మీ బ్రౌజర్ స్వర గుర్తింపు వాడుతున్నాం."
              : "Using your browser's speech recognition."}
          </p>
        )}

        <p className="mx-auto mt-3 max-w-md text-sm font-normal leading-relaxed text-[#62695D]">
          {t.privacy}
        </p>
      </section>

      {/* Text input */}
      <form
        className="flex flex-col gap-3 sm:flex-row"
        onSubmit={(e) => {
          e.preventDefault();
          ask(text);
        }}
      >
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={t.type}
          aria-label={t.type}
          maxLength={600}
          className="min-w-0 flex-1 rounded-xl border border-[#D5E2CC] bg-[#FFFDF6] px-5 py-4 text-base font-normal text-[#343A32] outline-none placeholder:text-[#777D70] focus:border-[#D36135] focus:ring-2 focus:ring-[#D36135]/15"
        />

        <button
          type="submit"
          disabled={state === "busy" || state === "recording" || !text.trim()}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#D36135] px-6 py-4 text-sm font-medium text-white transition-colors hover:bg-[#B9512B] disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Send size={18} strokeWidth={1.7} />
          {t.send}
        </button>
      </form>

      <Alert>{error}</Alert>

      {/* Response controls */}
      {messages.length > 0 && (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className={utilityButton}
            onClick={() => setError(speak(messages[messages.length - 1], 0.7))}
          >
            <RotateCcw size={16} />
            {t.repeat}
          </button>

          <button
            type="button"
            className={utilityButton}
            onClick={stopSpeaking}
          >
            <Square size={16} />
            {t.stop}
          </button>

          <button
            type="button"
            className="inline-flex items-center gap-2 rounded-xl border border-[#D36135]/20 bg-[#F9E8DF] px-4 py-2.5 text-sm font-medium text-[#A34C2E] transition-colors hover:bg-[#F4D9CA]"
            onClick={() => {
              stopSpeaking();
              sessionId && api.forget(sessionId).catch(() => {});
              setChat({ sessionId: null, messages: [] });
            }}
          >
            <Trash2 size={16} />
            {t.clear}
          </button>
        </div>
      )}

      {/* Conversation history */}
      <section aria-label={t.history} className="space-y-4">
        {[...messages].reverse().map((m, i) => (
          <article
            key={m.session_id || `${messages.length - i}-${i}`}
            className="space-y-4 rounded-2xl border border-[#D5E2CC] bg-[#FFFDF6] p-5"
          >
            <p className="rounded-xl bg-[#EAF2E3] p-4 text-base font-normal leading-relaxed text-[#343A32]">
              <span className="font-medium">{t.youAsked}:</span>{" "}
              {m.question}
            </p>

            <p className="whitespace-pre-line break-words text-base font-normal leading-8 text-[#343A32]">
              {m.answer}
            </p>

            <button
              type="button"
              onClick={() => setError(speak(m))}
              className="inline-flex items-center gap-2 rounded-xl bg-[#D36135] px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-[#B9512B]"
            >
              <Volume2 size={17} strokeWidth={1.7} />
              {t.play}
            </button>

            {(m.sources || []).length > 0 && (
              <div className="border-t border-[#D5E2CC] pt-4">
                <h3 className="mb-2 text-sm font-medium text-[#485D42]">
                  {t.sources}
                </h3>
                <Sources list={m.sources} />
              </div>
            )}
          </article>
        ))}
      </section>
    </div>
  );
}
