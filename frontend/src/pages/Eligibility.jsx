
import { useEffect, useState } from "react";
import {
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  ClipboardList
} from "lucide-react";

import { api } from "../services/api.js";
import { CATS } from "../services/text.js";
import { Button, Card, Alert, Sources } from "../components/ui.jsx";

function Choice({ label, value, onChange, options }) {
  return (
    <fieldset className="space-y-3">
      <legend className="text-base font-medium text-[#343A32]">
        {label}
      </legend>

      <div className="flex flex-wrap gap-2.5">
        {options.map(([v, n]) => (
          <Button
            key={v}
            tone={value === v ? "main" : "plain"}
            aria-pressed={value === v}
            onClick={() => onChange(v)}
          >
            {n}
          </Button>
        ))}
      </div>
    </fieldset>
  );
}

export default function Eligibility({ lang, t }) {
  const [form, setForm] = useState({
    category: "old_age",
    age: "",
    state: "",
    income: "",
    extras: {}
  });

  const [qs, setQs] = useState(null);
  const [out, setOut] = useState(null);
  const [error, setError] = useState("");
  const [questionsLoading, setQuestionsLoading] = useState(true);
  const [checking, setChecking] = useState(false);

  const set = (k, v) => {
    setForm((f) => ({ ...f, [k]: v }));
    setOut(null);
  };

  useEffect(() => {
    let live = true;

    setQs(null);
    setOut(null);
    setError("");
    setQuestionsLoading(true);

    api.eligibilityQuestions(form.category, lang)
      .then((r) => {
        if (live) setQs(r);
      })
      .catch((e) => {
        if (live) setError(e.message);
      })
      .finally(() => {
        if (live) setQuestionsLoading(false);
      });

    return () => {
      live = false;
    };
  }, [form.category, lang]);

  const yn = [
    ["yes", t.yes],
    ["no", t.no],
    ["unsure", t.unsure]
  ];

  const resultStyles = {
    eligible: {
      border: "border-[#A9C99A]",
      background: "bg-[#EDF5E8]",
      icon: <CheckCircle2 size={22} className="text-[#527D43]" />,
      text: "text-[#527D43]"
    },
    not_eligible: {
      border: "border-[#E5B49C]",
      background: "bg-[#FAEEE8]",
      icon: <AlertCircle size={22} className="text-[#B9512B]" />,
      text: "text-[#A34C2E]"
    },
    more_info: {
      border: "border-[#E6AA68]",
      background: "bg-[#FFF5E8]",
      icon: <HelpCircle size={22} className="text-[#A66A2D]" />,
      text: "text-[#98602A]"
    }
  };

  const checkEligibility = async () => {
    setError("");
    setOut(null);
    setChecking(true);

    try {
      const result = await api.eligibility({
        ...form,
        language: lang
      });

      setOut(result);
    } catch (e) {
      setError(e.message);
    } finally {
      setChecking(false);
    }
  };

  return (
    <div className="space-y-6">

      {/* Introduction */}
      <div className="rounded-2xl border border-[#D5E2CC] bg-[#FFFDF6] p-5">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#F9E8DF]">
            <ClipboardList size={22} className="text-[#D36135]" />
          </div>

          <div>
            <h2 className="text-lg font-medium text-[#343A32]">
              {lang === "te" ? "అర్హతను తనిఖీ చేయండి" : "Check your eligibility"}
            </h2>

            <p className="mt-1 text-sm leading-relaxed text-[#62695D]">
              {lang === "te"
                ? "మీ వివరాలను నమోదు చేసి సంబంధిత పథకాలను తెలుసుకోండి."
                : "Enter a few details to find schemes that may apply to you."}
            </p>
          </div>
        </div>
      </div>

      {/* Eligibility form */}
      <Card>
        <div className="space-y-7">

          <Choice
            label={t.category}
            value={form.category}
            onChange={(v) => {
              setForm((f) => ({
                ...f,
                category: v,
                extras: {},
                income: ""
              }));
              setOut(null);
            }}
            options={CATS.map((c) => [c, t[c]])}
          />

          <div className="border-t border-[#E4E9DC]" />

          {/* Age */}
          <label className="block">
            <span className="text-base font-medium text-[#343A32]">
              {t.age}
            </span>

            <input
              type="number"
              min="0"
              max="120"
              inputMode="numeric"
              value={form.age}
              onChange={(e) => set("age", e.target.value)}
              className="mt-3 block w-full max-w-[180px] rounded-xl border border-[#D5E2CC] bg-[#FFFDF6] p-3 text-lg font-normal text-[#343A32] outline-none transition-colors focus:border-[#D36135] focus:ring-2 focus:ring-[#D36135]/10"
            />
          </label>

          <div className="border-t border-[#E4E9DC]" />

          {/* State */}
          <Choice
            label={t.state}
            value={form.state}
            onChange={(v) => set("state", v)}
            options={[
              ["AP", lang === "te" ? "ఆంధ్రప్రదేశ్" : "Andhra Pradesh"],
              ["OTHER", t.other]
            ]}
          />

          {/* Additional questions */}
          {questionsLoading ? (
            <p className="text-sm text-[#777D70]">
              {lang === "te"
                ? "అదనపు ప్రశ్నలను లోడ్ చేస్తోంది..."
                : "Loading additional questions..."}
            </p>
          ) : qs && (
            <>
              <div className="border-t border-[#E4E9DC]" />

              {/* Income */}
              <Choice
                label={qs.income}
                value={form.income}
                onChange={(v) => set("income", v)}
                options={yn}
              />

              {/* Category-specific questions */}
              {(qs.extras || []).map((q) => (
                <div key={q.id} className="border-t border-[#E4E9DC] pt-5">
                  <Choice
                    label={q.question}
                    value={form.extras[q.id] || ""}
                    onChange={(v) =>
                      set("extras", {
                        ...form.extras,
                        [q.id]: v
                      })
                    }
                    options={yn}
                  />
                </div>
              ))}
            </>
          )}

          {/* Submit */}
          <Button
            tone="main"
            className="w-full"
            disabled={checking || questionsLoading}
            onClick={checkEligibility}
          >
            {checking
              ? (lang === "te" ? "తనిఖీ చేస్తోంది..." : "Checking...")
              : t.check}
          </Button>
        </div>
      </Card>

      <Alert>{error}</Alert>

      {/* Results */}
      {out && (
        <div className="space-y-4">

          <Alert>{out.disclaimer}</Alert>

          {(out.results || []).map((r) => {
            const style =
              resultStyles[r.result] || resultStyles.more_info;

            return (
              <Card key={r.scheme_id}>
                <div
                  className={`rounded-xl border ${style.border} ${style.background} p-5`}
                >
                  <div className="flex items-start gap-3">
                    <div className="mt-1 shrink-0">
                      {style.icon}
                    </div>

                    <div className="min-w-0">
                      <h2 className="text-lg font-medium leading-snug text-[#343A32]">
                        {r.name}
                      </h2>

                      <p className={`mt-2 text-sm font-medium ${style.text}`}>
                        {t[r.result] || r.result}
                      </p>
                    </div>
                  </div>

                  <ul className="mt-5 list-disc space-y-2 pl-5 text-sm leading-relaxed text-[#454B40]">
                    {[...(r.reasons || []), ...(r.missing || [])].map(
                      (x, i) => (
                        <li key={`${i}-${x}`}>{x}</li>
                      )
                    )}
                  </ul>

                  <div className="mt-5 space-y-3 border-t border-[#D8DFD0] pt-4">
                    <p className="text-sm leading-relaxed text-[#454B40]">
                      <span className="font-medium text-[#A34C2E]">
                        📄 {lang === "te" ? "పత్రాలు" : "Documents"}:
                      </span>{" "}
                      {r.documents || "—"}
                    </p>

                    <p className="text-sm leading-relaxed text-[#454B40]">
                      <span className="font-medium text-[#A34C2E]">
                        📍 {lang === "te" ? "ఎక్కడ దరఖాస్తు" : "Where to apply"}:
                      </span>{" "}
                      {r.where || "—"}
                    </p>
                  </div>

                  {(r.sources || []).length > 0 && (
                    <div className="mt-5 border-t border-[#D8DFD0] pt-4">
                      <h3 className="mb-2 text-sm font-medium text-[#485696]">
                        {lang === "te" ? "అధికారిక వనరులు" : "Official sources"}
                      </h3>

                      <Sources
                        list={r.sources.map((url) => ({
                          url,
                          title: r.name
                        }))}
                      />
                    </div>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
