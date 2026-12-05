
import { useEffect, useState } from "react";
import { Search, ChevronDown, FileText } from "lucide-react";
import { api } from "../services/api.js";
import { Card, Alert, Sources } from "../components/ui.jsx";

const L = {
  te: [
    "శాఖ",
    "లబ్ధిదారులు",
    "అర్హత",
    "ప్రయోజనం",
    "పత్రాలు",
    "ఎక్కడ దరఖాస్తు",
    "విధానం",
    "చివరిగా ధృవీకరించినది"
  ],
  en: [
    "Department",
    "Who it is for",
    "Eligibility",
    "Benefits",
    "Documents",
    "Where to apply",
    "How to apply",
    "Last verified"
  ]
};

const K = [
  "department",
  "beneficiaries",
  "eligibility",
  "benefits",
  "documents",
  "where",
  "process"
];

export default function Schemes({ lang, t }) {
  const [q, setQ] = useState("");
  const [list, setList] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let live = true;

    setLoading(true);
    setError("");

    api.schemes(q)
      .then((r) => {
        if (live) setList(r);
      })
      .catch((e) => {
        if (live) setError(e.message);
      })
      .finally(() => {
        if (live) setLoading(false);
      });

    return () => {
      live = false;
    };
  }, [q]);

  return (
    <div className="space-y-6">

      {/* Search */}
      <div>
        <label className="mb-2 block text-sm font-medium text-[#454B40]">
          {t.search}
        </label>

        <div className="flex items-center gap-3 rounded-2xl border border-[#D5E2CC] bg-[#FFFDF6] px-4 py-3.5 transition-colors focus-within:border-[#D36135] focus-within:ring-2 focus-within:ring-[#D36135]/10">
          <Search size={20} className="shrink-0 text-[#D36135]" />

          <input
            type="text"
            className="w-full bg-transparent text-base font-normal text-[#343A32] outline-none placeholder:text-[#858B7D]"
            placeholder={t.search}
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />

          {q && (
            <button
              type="button"
              onClick={() => setQ("")}
              className="text-sm text-[#A34C2E] transition-colors hover:text-[#803D27]"
            >
              {lang === "te" ? "తొలగించు" : "Clear"}
            </button>
          )}
        </div>
      </div>

      <Alert>{error}</Alert>

      {/* Loading */}
      {loading && !error && (
        <div className="rounded-2xl border border-[#D5E2CC] bg-[#FFFDF6] px-5 py-8 text-center">
          <div className="mx-auto mb-3 h-6 w-6 animate-spin rounded-full border-2 border-[#D5E2CC] border-t-[#D36135]" />
          <p className="text-sm text-[#62695D]">
            {lang === "te" ? "పథకాలను లోడ్ చేస్తోంది..." : "Loading schemes..."}
          </p>
        </div>
      )}

      {/* Empty state */}
      {!loading && !error && list.length === 0 && (
        <div className="rounded-2xl border border-[#D5E2CC] bg-[#FFFDF6] px-5 py-10 text-center">
          <FileText size={30} className="mx-auto mb-3 text-[#7FB069]" />

          <p className="text-base font-medium text-[#454B40]">
            {lang === "te"
              ? "పథకాలు కనుగొనబడలేదు"
              : "No schemes found"}
          </p>

          <p className="mt-1 text-sm text-[#858B7D]">
            {lang === "te"
              ? "మరొక పదంతో వెతకండి."
              : "Try searching with another keyword."}
          </p>
        </div>
      )}

      {/* Scheme cards */}
      {!loading && list.map((s) => (
        <Card key={s.id} className="overflow-hidden p-0">
          <details className="group">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 p-5 transition-colors hover:bg-[#F5F1E5] [&::-webkit-details-marker]:hidden">
              <div className="flex min-w-0 items-center gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#F9E8DF]">
                  <FileText size={19} className="text-[#D36135]" />
                </div>

                <span className="text-lg font-medium leading-snug text-[#343A32]">
                  {s.name[lang]}
                </span>
              </div>

              <ChevronDown
                size={20}
                className="shrink-0 text-[#D36135] transition-transform duration-200 group-open:rotate-180"
              />
            </summary>

            <div className="border-t border-[#E4E9DC] px-5 py-5">

              <dl className="space-y-5">
                {K.map((k, i) => (
                  <div key={k}>
                    <dt className="mb-1 text-sm font-medium text-[#A34C2E]">
                      {L[lang][i]}
                    </dt>

                    <dd className="text-base font-normal leading-relaxed text-[#343A32]">
                      {s[k]?.[lang] || "—"}
                    </dd>
                  </div>
                ))}
              </dl>

              {s.note?.[lang] && (
                <div className="mt-5 rounded-xl border border-[#E6AA68]/40 bg-[#FFF4E8] p-4">
                  <p className="text-sm font-medium text-[#A34C2E]">
                    {lang === "te" ? "గమనిక" : "Note"}
                  </p>

                  <p className="mt-1 text-sm leading-relaxed text-[#454B40]">
                    {s.note[lang]}
                  </p>
                </div>
              )}

              <div className="mt-5 border-t border-[#E4E9DC] pt-4">
                <h3 className="mb-3 text-sm font-medium text-[#485696]">
                  {lang === "te" ? "అధికారిక వనరులు" : "Official sources"}
                </h3>

                <Sources
                  list={[...new Set([s.website, ...(s.sources || [])].filter(Boolean))].map(
                    (url) => ({
                      url,
                      title: s.name[lang]
                    })
                  )}
                />
              </div>

              <p className="mt-4 text-sm text-[#62695D]">
                <span className="font-medium">
                  {L[lang][7]}:
                </span>{" "}
                {s.last_verified || "—"}
              </p>
            </div>
          </details>
        </Card>
      ))}
    </div>
  );
}
