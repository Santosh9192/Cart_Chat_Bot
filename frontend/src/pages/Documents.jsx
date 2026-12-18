import { useCallback, useEffect, useRef, useState } from "react";
import { AlertTriangle, Files, RefreshCw, RotateCw, Trash2, Upload } from "lucide-react";
import api, { errorMessage } from "../api.js";

function formatSize(bytes) {
  if (bytes == null) return "-";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function Documents() {
  const [docs, setDocs] = useState([]);
  const [total, setTotal] = useState(0);
  const [indexedChunks, setIndexedChunks] = useState(null);
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [rebuilding, setRebuilding] = useState(false);
  const [busyName, setBusyName] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const fileInput = useRef(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/admin/docs");
      setDocs(data.items || []);
      setTotal(data.total || 0);
      setIndexedChunks(data.indexed_chunks ?? null);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function upload(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (files.length === 0) {
      setError("Choose one or more .md or .pdf files first.");
      return;
    }
    setUploading(true);
    try {
      const form = new FormData();
      for (const file of files) form.append("files", file);
      const { data } = await api.post("/admin/docs/upload", form);
      setMessage(
        `Uploaded ${data.uploaded.length} file${data.uploaded.length === 1 ? "" : "s"}: ${data.uploaded.join(", ")}. ` +
          `Search index rebuilt with ${data.chunks} chunks.`
      );
      setFiles([]);
      if (fileInput.current) fileInput.current.value = "";
      await load();
    } catch (err) {
      setError(errorMessage(err));
      await load();
    } finally {
      setUploading(false);
    }
  }

  async function rebuildIndex() {
    setError("");
    setMessage("");
    setRebuilding(true);
    try {
      const { data } = await api.post("/admin/docs/reindex");
      setMessage(`Search index rebuilt with ${data.chunks} chunks from ${data.total} documents.`);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setRebuilding(false);
    }
  }

  async function removeDoc(doc) {
    setError("");
    setMessage("");
    if (!window.confirm(`Delete ${doc.name}? AI replies will stop using this document.`)) return;
    setBusyName(doc.name);
    try {
      const { data } = await api.delete(`/admin/docs/${encodeURIComponent(doc.name)}`);
      setMessage(`Deleted ${data.deleted}. Search index rebuilt with ${data.chunks} chunks.`);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusyName("");
    }
  }

  return (
    <div className="space-y-5">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
            <Files className="h-5 w-5 text-indigo-600" />
            Policy documents
          </h1>
          <button
            onClick={load}
            disabled={loading}
            className="ml-auto inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
        <p className="mt-1 text-sm text-slate-600">
          AI replies and the Ask the Docs page use only these documents. When you upload or delete a file, the
          search index is rebuilt at once. A file with the same name is replaced.
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Allowed types: .md (Markdown) and .pdf. In .md files, use ## Heading for sections. Maximum size: 5 MB
          per file.
        </p>

        <form onSubmit={upload} className="mt-4 flex flex-wrap items-center gap-3">
          <input
            ref={fileInput}
            type="file"
            accept=".md,.pdf,text/markdown,application/pdf"
            multiple
            onChange={(e) => setFiles(Array.from(e.target.files || []))}
            className="text-sm text-slate-700 file:mr-3 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:py-1.5 file:text-sm file:text-slate-700 hover:file:bg-slate-50"
          />
          <button
            type="submit"
            disabled={uploading}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Upload className="h-4 w-4" />
            {uploading ? "Uploading and indexing..." : "Upload and rebuild index"}
          </button>
          <button
            type="button"
            onClick={rebuildIndex}
            disabled={rebuilding || uploading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            <RotateCw className={`h-4 w-4 ${rebuilding ? "animate-spin" : ""}`} />
            {rebuilding ? "Rebuilding..." : "Rebuild index"}
          </button>
        </form>

        {error && (
          <div className="mt-4 flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
        {message && <div className="mt-4 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{message}</div>}
      </section>

      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3">
          <h2 className="text-sm font-semibold text-slate-900">Saved documents ({total})</h2>
          <span className="text-xs text-slate-500">
            {indexedChunks == null ? "Search index: not built" : `Search index: ${indexedChunks} chunks`}
          </span>
        </div>
        {docs.length === 0 ? (
          <p className="p-4 text-sm text-slate-500">
            {loading ? "Loading documents..." : "No documents yet. Upload a .md or .pdf file."}
          </p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {docs.map((doc) => (
              <li key={doc.name} className="flex flex-wrap items-center gap-2 px-4 py-2.5 text-sm">
                <span className="min-w-0 flex-1 truncate font-medium text-slate-900">{doc.name}</span>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs uppercase text-slate-600">{doc.type}</span>
                <span className="w-24 text-right text-xs text-slate-500">{doc.chunks ?? 0} chunks</span>
                <span className="w-20 text-right text-xs text-slate-500">{formatSize(doc.size)}</span>
                <button
                  onClick={() => removeDoc(doc)}
                  disabled={busyName === doc.name}
                  aria-label={`Delete ${doc.name}`}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2 py-1 text-xs text-red-700 hover:bg-red-50 disabled:opacity-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
