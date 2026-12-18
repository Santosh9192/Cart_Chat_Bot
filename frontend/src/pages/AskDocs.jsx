import { useState } from "react";
import { AlertTriangle, Search } from "lucide-react";
import api, { errorMessage } from "../api.js";
import SourceList from "../components/SourceList.jsx";

export default function AskDocs() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const { data } = await api.post("/ask", { question });
      setResult(data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-5">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h1 className="text-lg font-semibold text-slate-900">Ask the policy documents</h1>
        <p className="mt-1 text-sm text-slate-600">
          Ask a policy question. The answer comes from the retrieved BrightCart policy text.
        </p>
        <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-3 sm:flex-row">
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            required
            minLength={2}
            maxLength={1000}
            placeholder="For example: How long does a refund take?"
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Search className="h-4 w-4" />
            {loading ? "Searching..." : "Ask"}
          </button>
        </form>
        {error && (
          <div className="mt-4 flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </section>

      {result && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Answer</h2>
            <span className="text-xs text-slate-500">Top similarity: {result.top_similarity}</span>
          </div>
          <p className="mt-2 whitespace-pre-line rounded-lg bg-slate-50 p-3 text-sm text-slate-800">
            {result.answer}
          </p>
          <h3 className="mt-4 text-sm font-semibold text-slate-900">Sources</h3>
          <div className="mt-2">
            <SourceList sources={result.sources} />
          </div>
        </section>
      )}
    </div>
  );
}
