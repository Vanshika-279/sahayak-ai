
import { useEffect, useState } from "react";
import {
  Mic,
  BookOpen,
  ClipboardCheck,
  IndianRupee,
  Settings,
  Sparkles
} from "lucide-react";

import Home from "./pages/Home.jsx";
import Schemes from "./pages/Schemes.jsx";
import Eligibility from "./pages/Eligibility.jsx";
import PensionStatus from "./pages/PensionStatus.jsx";
import Dashboard from "./pages/Dashboard.jsx";

import { T, LANGS } from "./services/text.js";

const NAV = [
  ["", "ask", Mic],
  ["schemes", "schemes", BookOpen],
  ["eligibility", "elig", ClipboardCheck],
  ["status", "status", IndianRupee]
];

const route = () => location.hash.replace(/^#\/?/, "");

export default function App() {
  const [page, setPage] = useState(route());
  const [lang, setLang] = useState("te");

  const [chat, setChat] = useState({
    sessionId: null,
    messages: []
  });

  useEffect(() => {
    const handleRoute = () => setPage(route());
    addEventListener("hashchange", handleRoute);
    return () => removeEventListener("hashchange", handleRoute);
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const t = T[lang];
  const admin = page === "admin";
  const props = { lang, t, chat, setChat };

  const Page =
    {
      schemes: Schemes,
      eligibility: Eligibility,
      status: PensionStatus
    }[page] || Home;

  return (
    <div className="min-h-screen bg-[#EAF2E3] text-[#292D27]">
      <div
        className={`mx-auto min-h-screen px-5 sm:px-8 ${
          admin ? "max-w-7xl" : "max-w-5xl"
        }`}
      >

        {/* Header */}
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#D5E2CC] py-5">

          <a
            href="#/"
            className="flex items-center gap-3 rounded-xl"
          >
            {/* Orange logo icon */}
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#D36135] text-white">
              <Sparkles size={21} strokeWidth={1.7} />
            </div>

            {/* Orange logo name */}
            <div>
              <h1 className="text-2xl font-semibold tracking-tight text-[#D36135]">
                {t.title} AI
              </h1>

              <p className="mt-0.5 text-xs font-normal tracking-wide text-[#62695D]">
                Your Government Scheme Assistant
              </p>
            </div>
          </a>

          {/* Language selector */}
          <div
            className="flex gap-1 rounded-xl border border-[#D5E2CC] bg-[#FFFDF6] p-1"
            role="group"
            aria-label="Language"
          >
            {LANGS.map(([code, name]) => (
              <button
                key={code}
                onClick={() => setLang(code)}
                aria-pressed={lang === code}
                className={`rounded-lg px-4 py-2.5 text-sm font-medium transition-colors duration-200 ${
                  lang === code
                    ? "bg-[#7FB069] text-white"
                    : "text-[#343A32] hover:bg-[#F5D5C1]"
                }`}
              >
                {name}
              </button>
            ))}
          </div>
        </header>

        {/* Navigation */}
        {!admin && (
          <nav
            className="my-7 grid grid-cols-2 gap-3 sm:grid-cols-4"
            aria-label="Main navigation"
          >
            {NAV.map(([path, key, Icon]) => {
              const active = page === path;

              return (
                <a
                  key={path}
                  href={"#/" + path}
                  aria-current={active ? "page" : undefined}
                  className={`flex min-h-24 flex-col items-center justify-center gap-2.5 rounded-2xl border px-3 py-4 transition-all duration-200 ${
                    active
                      ? "border-[#7FB069] bg-[#DDEBD4] text-[#405D37]"
                      : "border-[#D5E2CC] bg-[#FFFDF6] text-[#454B40] hover:border-[#E6AA68] hover:bg-[#F5D5C1]"
                  }`}
                >
                  <Icon
                    size={25}
                    strokeWidth={1.6}
                    className={active ? "text-[#D36135]" : ""}
                  />

                  <span className="text-sm font-medium sm:text-base">
                    {t[key]}
                  </span>
                </a>
              );
            })}
          </nav>
        )}

        {/* Page content */}
        <main className="pb-8">
          {admin ? <Dashboard /> : <Page {...props} />}
        </main>

        
        {/* Footer */}
        <footer className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-[#D5E2CC] py-6">
          <div>
            <p className="text-xs font-normal tracking-wide text-[#62695D]">
              Sahayak AI · Government Welfare Assistance
            </p>
            <p className="mt-1 text-xs font-normal tracking-wide text-[#62695D]">
              Developed by Vanshika Chiratanagalla
            </p>
          </div>

          <a
            className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-[#454B40] transition-colors duration-200 hover:bg-[#F5D5C1]"
            href={admin ? "#/" : "#/admin"}
          >
            <Settings size={17} strokeWidth={1.7} />
            {admin ? t.ask : t.admin}
          </a>
        </footer>
	</div>
    </div>
  );
}
