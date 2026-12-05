
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  Mic,
  Landmark,
  Activity,
  Files,
  RefreshCw,
  ShieldCheck
} from "lucide-react";

import { api } from "../services/api.js";
import Analytics from "./Analytics.jsx";
import Documents from "./Documents.jsx";
import Schemes from "./Schemes.jsx";
import { T } from "../services/text.js";
import { Button, Card, Alert, Sources } from "../components/ui.jsx";

function RagMonitor() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  const load = () => {
    setError("");
    api.ragLog()
      .then(setRows)
      .catch((e) => setError(e.message));
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-medium text-[#343A32]">
            RAG monitoring
          </h2>
          <p className="mt-1 text-sm text-[#62695D]">
            Review retrieved evidence and assistant responses
          </p>
        </div>

        <Button onClick={load}>
          <RefreshCw size={16} />
          Refresh
        </Button>
      </div>

      <Alert>{error}</Alert>

      {rows?.length === 0 && (
        <Card>
          <p className="py-5 text-center text-sm text-[#858B7D]">
            No questions yet.
          </p>
        </Card>
      )}

      {rows?.map((r, i) => (
        <Card key={i} className="space-y-3 break-words">
          <p className="text-base font-medium leading-relaxed text-[#343A32]">
            {r.question}
          </p>

          <div className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-[#62695D]">
            <span>{r.time}</span>
            <span>{r.channel}</span>
            <span>{r.answer_mode}</span>
            <span>
              Evidence: {r.evidence_found ? "Sufficient" : "Insufficient"}
            </span>
          </div>

          <div className="inline-flex rounded-lg border border-[#D5E2CC] bg-[#EAF2E3] px-3 py-1 text-xs text-[#527D43]">
            {r.status}
          </div>

          <details className="group border-t border-[#E4E9DC] pt-3">
            <summary className="cursor-pointer text-sm font-medium text-[#B9512B] hover:text-[#8F3D24]">
              Response, retrieved chunks and citations
            </summary>

            <div className="mt-4 space-y-4">
              <p className="whitespace-pre-line text-sm leading-relaxed text-[#454B40]">
                {r.answer}
              </p>

              <div>
                <h3 className="mb-2 text-sm font-medium text-[#343A32]">
                  Retrieved evidence
                </h3>

                <ul className="space-y-3">
                  {r.retrieved.map((h, j) => (
                    <li
                      key={j}
                      className="rounded-xl border border-[#D5E2CC] bg-[#F5F7EF] p-3 text-sm leading-relaxed text-[#454B40]"
                    >
                      <p className="mb-1 text-xs font-medium text-[#A34C2E]">
                        Score: {h.score} · {h.scheme}
                      </p>
                      {h.text}
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h3 className="mb-2 text-sm font-medium text-[#343A32]">
                  Sources
                </h3>
                <Sources list={r.sources} />
              </div>
            </div>
          </details>
        </Card>
      ))}
    </div>
  );
}

const TABS = [
  ["overview", "Overview", LayoutDashboard],
  ["voice", "Voice analytics", Mic],
  ["schemes", "Government schemes", Landmark],
  ["rag", "RAG monitoring", Activity],
  ["docs", "Documents", Files]
];

export default function Dashboard() {
  const [tab, setTab] = useState("overview");
  const [demo, setDemo] = useState(true);
  const [token, setToken] = useState("");
  const [key, setKey] = useState(0);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api.health()
      .then(setHealth)
      .catch(() => {});
  }, [key]);

  return (
    <div className="space-y-6">

      {/* Dashboard heading */}
      <div>
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#F9E8DF]">
            <LayoutDashboard size={24} className="text-[#D36135]" />
          </div>

          <div>
            <h1 className="text-2xl font-medium tracking-tight text-[#343A32] sm:text-3xl">
              Administrator dashboard
            </h1>
            <p className="mt-1 text-sm text-[#62695D]">
              Manage and monitor Sahayak
            </p>
          </div>
        </div>
      </div>

      {/* Navigation tabs */}
      <div className="flex flex-wrap gap-2">
        {TABS.map(([k, n, Icon]) => (
          <Button
            key={k}
            tone={tab === k ? "main" : "plain"}
            aria-pressed={tab === k}
            onClick={() => setTab(k)}
          >
            <Icon size={16} strokeWidth={1.8} />
            {n}
          </Button>
        ))}
      </div>

      {/* Admin settings */}
      <Card className="space-y-4">
        <div className="flex items-center gap-2">
          <ShieldCheck size={19} className="text-[#D36135]" />
          <h2 className="text-base font-medium text-[#343A32]">
            Administrator settings
          </h2>
        </div>

        <form
          className="flex flex-col gap-3 sm:flex-row"
          onSubmit={(e) => {
            e.preventDefault();

            try {
              sessionStorage.setItem("adminToken", token);
            } catch {}

            setKey((k) => k + 1);
          }}
        >
          <input
            type="password"
            placeholder="Admin token (if set)"
            value={token}
            onChange={(e) => setToken(e.target.value)}
            className="min-w-0 flex-1 rounded-xl border border-[#D5E2CC] bg-[#FFFDF6] px-4 py-3 text-sm text-[#343A32] outline-none placeholder:text-[#858B7D] focus:border-[#D36135] focus:ring-2 focus:ring-[#D36135]/10"
          />

          <Button type="submit">
            Apply settings
          </Button>
        </form>

        {health && (
          <div className="rounded-xl border border-[#D5E2CC] bg-[#F5F7EF] p-4">
            <p className="mb-3 text-sm font-medium text-[#343A32]">
              System health
            </p>

            <div className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-3">
              {[
                ["Vector store", health.vector_store],
                ["Embeddings", health.embeddings],
                ["LLM", health.llm],
                ["Whisper", health.whisper || "Not installed"],
                ["TTS", health.tts || "Browser voice"]
              ].map(([label, value]) => (
                <div key={label}>
                  <p className="text-xs text-[#858B7D]">{label}</p>
                  <p className="mt-1 break-words font-medium text-[#454B40]">
                    {value}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}
      </Card>

      {/* Analytics */}
      {(tab === "overview" || tab === "voice") && (
        <div className="space-y-4">

          <Card className="space-y-4">
            <label className="flex cursor-pointer items-center gap-3">
              <input
                type="checkbox"
                className="h-4 w-4 accent-[#7FB069]"
                checked={demo}
                onChange={(e) => setDemo(e.target.checked)}
              />

              <span className="text-sm font-medium text-[#343A32]">
                Demo mode
              </span>
            </label>

            <div className={`rounded-xl border p-4 ${
              demo
                ? "border-[#E6AA68] bg-[#FFF4E8]"
                : "border-[#A9C99A] bg-[#EDF5E8]"
            }`}>
              <p className={`text-sm font-medium ${
                demo ? "text-[#98602A]" : "text-[#527D43]"
              }`}>
                {demo
                  ? "DEMO ANALYTICS — synthetic sample numbers, not real usage."
                  : "LIVE — measured from this installation."}
              </p>
            </div>
          </Card>

          <Analytics
            key={key}
            view={tab}
            mode={demo ? "demo" : "live"}
          />
        </div>
      )}

      {/* Other tabs */}
      {tab === "schemes" && (
        <Schemes lang="en" t={T.en} />
      )}

      {tab === "rag" && (
        <RagMonitor key={key} />
      )}

      {tab === "docs" && (
        <Documents key={key} />
      )}
    </div>
  );
}
