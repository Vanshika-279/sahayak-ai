
import { useEffect, useState } from "react";
import {
  FileCheck,
  Clock,
  CheckCircle,
  IndianRupee,
  AlertTriangle,
  ReceiptText
} from "lucide-react";

import { api } from "../services/api.js";
import { Button, Card, Alert } from "../components/ui.jsx";

const ICON = {
  submitted: FileCheck,
  review: Clock,
  approved: CheckCircle,
  paid: IndianRupee,
  missing: AlertTriangle
};

export default function PensionStatus({ lang }) {
  const [data, setData] = useState(null);
  const [pick, setPick] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.pension()
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (!data) {
    return (
      <div className="rounded-2xl border border-[#D5E2CC] bg-[#FFFDF6] p-5">
        <Alert>{error || "Loading…"}</Alert>
      </div>
    );
  }

  const f = (r, k) =>
    r[lang === "te" ? k + "_te" : k];

  const Icon = pick ? ICON[pick.stage] || ReceiptText : null;
  const missing = pick ? f(pick, "missing") || [] : [];

  const statusStyles = {
    submitted: "bg-[#EAF2E3] border-[#B9CDAE]",
    review: "bg-[#FFF4E8] border-[#E6AA68]",
    approved: "bg-[#EDF5E8] border-[#A9C99A]",
    paid: "bg-[#F9E8DF] border-[#E5B49C]",
    missing: "bg-[#FAEEE8] border-[#E5B49C]"
  };

  return (
    <div className="space-y-6">

      {/* Notice */}
      <div className="rounded-2xl border border-[#E6AA68]/60 bg-[#FFFDF6] p-5">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#F9E8DF]">
            <ReceiptText size={21} className="text-[#D36135]" />
          </div>

          <div>
            <h2 className="text-base font-medium text-[#343A32]">
              {lang === "te" ? "ముఖ్యమైన సమాచారం" : "Important information"}
            </h2>

            <p className="mt-2 text-sm font-normal leading-relaxed text-[#62695D]">
              {lang === "te" ? data.notice_te : data.notice}
            </p>
          </div>
        </div>
      </div>

      {/* Demo indicator */}
      <div className="flex items-center gap-2 text-sm text-[#62695D]">
        <span className="h-2 w-2 rounded-full bg-[#7FB069]" />
        {lang === "te"
          ? "ప్రదర్శన కోసం నమూనా రికార్డులు"
          : "Sample records for demonstration"}
      </div>

      {/* Reference selection */}
      <Card>
        <h3 className="mb-4 text-base font-medium text-[#343A32]">
          {lang === "te"
            ? "రిఫరెన్స్ నంబర్ ఎంచుకోండి"
            : "Select a reference number"}
        </h3>

        <div className="flex flex-wrap gap-3">
          {data.records.map((r) => (
            <Button
              key={r.reference}
              tone={pick === r ? "main" : "plain"}
              aria-pressed={pick === r}
              onClick={() => setPick(r)}
            >
              {r.reference}
            </Button>
          ))}
        </div>
      </Card>

      {/* Selected record */}
      {pick && (
        <Card className="space-y-5">

          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#F9E8DF]">
              <FileCheck size={22} className="text-[#D36135]" />
            </div>

            <div>
              <p className="text-sm text-[#62695D]">
                {lang === "te" ? "రికార్డు వివరాలు" : "Record details"}
              </p>

              <h2 className="text-lg font-medium text-[#343A32]">
                {f(pick, "name")}
              </h2>
            </div>
          </div>

          {/* Status */}
          <div className={`rounded-2xl border p-5 ${statusStyles[pick.stage] || "border-[#D5E2CC] bg-[#FFFDF6]"}`}>
            <div className="flex items-center gap-3">
              {Icon && (
                <Icon
                  size={30}
                  strokeWidth={1.7}
                  className="text-[#D36135]"
                />
              )}

              <div>
                <p className="text-sm text-[#62695D]">
                  {lang === "te" ? "ప్రస్తుత స్థితి" : "Current status"}
                </p>

                <p className="mt-1 text-xl font-medium text-[#343A32]">
                  {f(pick, "status")}
                </p>
              </div>
            </div>
          </div>

          {/* Payment */}
          <div className="rounded-xl border border-[#D5E2CC] bg-[#FFFDF6] p-4">
            <p className="text-sm font-medium text-[#A34C2E]">
              {lang === "te" ? "చెల్లింపు వివరాలు" : "Payment details"}
            </p>

            <p className="mt-2 text-base leading-relaxed text-[#343A32]">
              {f(pick, "payment")}
            </p>
          </div>

          {/* Missing documents */}
          {missing.length > 0 && (
            <Alert>
              <span className="font-medium">
                {lang === "te" ? "తక్కువైన పత్రాలు" : "Missing documents"}:
              </span>{" "}
              {missing.join(", ")}
            </Alert>
          )}

          <p className="text-xs leading-relaxed text-[#858B7D]">
            {lang === "te"
              ? "ఇది ప్రదర్శన కోసం రూపొందించిన నమూనా సమాచారం మాత్రమే. ఇది నిజమైన పెన్షన్ స్థితిని సూచించదు."
              : "This is demonstration data only. It does not represent an actual pension account or payment status."}
          </p>
        </Card>
      )}
    </div>
  );
}
