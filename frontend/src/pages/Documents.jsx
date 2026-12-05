
import { useEffect, useState } from "react";
import {
  Upload,
  Link,
  RefreshCw,
  Trash2,
  FileText,
  FolderOpen
} from "lucide-react";

import { api } from "../services/api.js";
import { Button, Card, Alert } from "../components/ui.jsx";

const empty = {
  source_url: "",
  scheme_name: "",
  department: "",
  last_updated: "",
  scheme_id: ""
};

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [form, setForm] = useState(empty);
  const [file, setFile] = useState(null);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () =>
    api.documents()
      .then(setDocs)
      .catch((e) => setMsg(e.message));

  useEffect(() => {
    load();
  }, []);

  async function run(fn) {
    setBusy(true);
    setMsg("Working…");

    try {
      const r = await fn();

      setMsg(
        r?.status === "failed"
          ? "Failed: " + r.error
          : "Done."
      );
    } catch (e) {
      setMsg(e.message);
    }

    await api.documents()
      .then(setDocs)
      .catch(() => {});

    setBusy(false);
  }

  const pdf = () => {
    const f = new FormData();

    Object.entries(form).forEach(([k, v]) => {
      f.append(k, v);
    });

    f.append("file", file);

    return api.addPdf(f);
  };

  const fields = [
    ["source_url", "Official source URL (https, .gov.in / .nic.in)"],
    ["scheme_name", "Scheme name"],
    ["department", "Department"],
    ["last_updated", "Last updated (YYYY-MM-DD)"],
    ["scheme_id", "Related scheme ID (optional, e.g. ap-old-age)"]
  ];

  return (
    <div className="space-y-6">

      {/* Page introduction */}
      <div className="flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#F9E8DF]">
          <FolderOpen size={22} className="text-[#D36135]" />
        </div>

        <div>
          <h2 className="text-lg font-medium text-[#343A32]">
            Document management
          </h2>

          <p className="mt-1 text-sm text-[#62695D]">
            Add and manage government scheme information
          </p>
        </div>
      </div>

      {/* Add document */}
      <Card className="space-y-5">
        <div>
          <h3 className="text-base font-medium text-[#343A32]">
            Add a new document
          </h3>

          <p className="mt-1 text-sm text-[#858B7D]">
            Provide an official source or upload a PDF.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          {fields.map(([k, n]) => (
            <label
              key={k}
              className="block text-sm font-medium text-[#454B40]"
            >
              {n}

              <input
                type="text"
                value={form[k]}
                onChange={(e) =>
                  setForm({ ...form, [k]: e.target.value })
                }
                className="mt-2 block w-full rounded-xl border border-[#D5E2CC] bg-[#FFFDF6] px-4 py-3 text-sm font-normal text-[#343A32] outline-none placeholder:text-[#858B7D] focus:border-[#D36135] focus:ring-2 focus:ring-[#D36135]/10"
              />
            </label>
          ))}
        </div>

        {/* PDF upload */}
        <div className="border-t border-[#E4E9DC] pt-5">
          <label className="block text-sm font-medium text-[#454B40]">
            PDF file (optional)
          </label>

          <div className="mt-2 rounded-xl border border-dashed border-[#B9CDAE] bg-[#F5F7EF] p-5">
            <div className="flex flex-col items-center gap-3 text-center">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#E5EEDC]">
                <FileText size={22} className="text-[#527D43]" />
              </div>

              <p className="text-sm text-[#62695D]">
                {file
                  ? file.name
                  : "Choose a PDF document to upload"}
              </p>

              <input
                type="file"
                accept="application/pdf"
                onChange={(e) =>
                  setFile(e.target.files?.[0] || null)
                }
                className="block w-full max-w-xs text-sm text-[#62695D] file:mr-3 file:rounded-lg file:border-0 file:bg-[#E5EEDC] file:px-3 file:py-2 file:font-medium file:text-[#527D43] hover:file:bg-[#DDEBD4]"
              />
            </div>
          </div>
        </div>

        {/* Actions */}
        <div className="flex flex-col gap-3 border-t border-[#E4E9DC] pt-5 sm:flex-row">
          <Button
            tone="main"
            className="flex-1"
            disabled={busy}
            onClick={() => run(() => api.addUrl(form))}
          >
            <Link size={17} />
            Add URL and process
          </Button>

          <Button
            tone="plain"
            className="flex-1"
            disabled={busy || !file}
            onClick={() => run(pdf)}
          >
            <Upload size={17} />
            Upload PDF and process
          </Button>
        </div>
      </Card>

      <Alert>{msg}</Alert>

      {/* Rebuild database */}
      <Card className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h3 className="text-base font-medium text-[#343A32]">
            Rebuild vector database
          </h3>

          <p className="mt-1 text-sm text-[#62695D]">
            Reprocess the document collection and refresh indexed content.
          </p>
        </div>

        <Button
          disabled={busy}
          onClick={() => run(api.rebuild)}
        >
          <RefreshCw size={16} />
          Rebuild database
        </Button>
      </Card>

      {/* Existing documents */}
      <div className="space-y-4">
        <div>
          <h3 className="text-lg font-medium text-[#343A32]">
            Stored documents
          </h3>

          <p className="mt-1 text-sm text-[#858B7D]">
            {docs.length} document{docs.length !== 1 ? "s" : ""} in the collection
          </p>
        </div>

        {docs.length === 0 ? (
          <Card>
            <p className="py-5 text-center text-sm text-[#858B7D]">
              No documents available yet.
            </p>
          </Card>
        ) : (
          docs.map((d) => (
            <Card key={d.id} className="space-y-4 break-words">

              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#F9E8DF]">
                  <FileText size={20} className="text-[#D36135]" />
                </div>

                <div className="min-w-0">
                  <h4 className="text-base font-medium text-[#343A32]">
                    {d.scheme_name}
                  </h4>

                  <p className="mt-1 text-sm text-[#62695D]">
                    {d.department}
                  </p>
                </div>
              </div>

              <a
                className="block break-all text-sm text-[#B9512B] underline decoration-[#D36135]/40 underline-offset-4 hover:text-[#8F3D24]"
                href={d.source_url}
                target="_blank"
                rel="noreferrer"
              >
                {d.source_url}
              </a>

              <div className="grid grid-cols-2 gap-3 rounded-xl bg-[#F5F7EF] p-4 text-sm sm:grid-cols-4">
                <div>
                  <p className="text-xs text-[#858B7D]">Type</p>
                  <p className="mt-1 font-medium text-[#454B40]">
                    {d.type === "sample" ? "Bundled summary" : d.type}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-[#858B7D]">Status</p>
                  <p className="mt-1 font-medium text-[#527D43]">
                    {d.status}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-[#858B7D]">Chunks</p>
                  <p className="mt-1 font-medium text-[#454B40]">
                    {d.chunks}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-[#858B7D]">Last updated</p>
                  <p className="mt-1 font-medium text-[#454B40]">
                    {d.last_updated}
                  </p>
                </div>
              </div>

              {d.error && (
                <Alert>{d.error}</Alert>
              )}

              <div className="flex flex-wrap gap-2 border-t border-[#E4E9DC] pt-4">
                <Button
                  disabled={busy}
                  onClick={() => run(() => api.reprocess(d.id))}
                >
                  <RefreshCw size={15} />
                  Update
                </Button>

                <Button
                  tone="danger"
                  disabled={busy}
                  onClick={() =>
                    window.confirm("Delete this document?") &&
                    run(() => api.remove(d.id))
                  }
                >
                  <Trash2 size={15} />
                  Delete
                </Button>
              </div>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
