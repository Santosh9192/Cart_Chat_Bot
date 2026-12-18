import { useState } from "react";
import { AlertTriangle, Send } from "lucide-react";
import api, { errorMessage } from "../api.js";
import StatusBadge from "../components/StatusBadge.jsx";
import SourceList from "../components/SourceList.jsx";

function Metric({ label, value }) {
  return (
    <div className="rounded-lg bg-slate-50 px-3 py-2">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className="mt-0.5 text-sm font-semibold text-slate-900">{value}</div>
    </div>
  );
}

export default function NewTicket() {
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [customerName, setCustomerName] = useState("");
  const [customerEmail, setCustomerEmail] = useState("");
  const [channel, setChannel] = useState("web");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const { data } = await api.post("/tickets", {
        subject,
        body,
        channel,
        customer_name: customerName.trim() || null,
        customer_email: customerEmail.trim() || null,
      });
      setResult(data);
      setSubject("");
      setBody("");
      setCustomerName("");
      setCustomerEmail("");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h1 className="text-lg font-semibold text-slate-900">New customer ticket</h1>
        <p className="mt-1 text-sm text-slate-600">
          Enter a ticket. The model predicts the category and priority, finds matching policy text, and writes a draft reply.
        </p>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <label className="block">
            <span className="text-sm font-medium text-slate-700">Subject</span>
            <input
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              required
              minLength={2}
              maxLength={200}
              placeholder="For example: Refund not received"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium text-slate-700">Message</span>
            <textarea
              value={body}
              onChange={(e) => setBody(e.target.value)}
              required
              minLength={2}
              maxLength={4000}
              rows={6}
              placeholder="Describe the customer's problem..."
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
            />
          </label>
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Customer name (optional)</span>
              <input
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                maxLength={100}
                placeholder="For example: Asha Rao"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Customer email (optional)</span>
              <input
                type="email"
                value={customerEmail}
                onChange={(e) => setCustomerEmail(e.target.value)}
                maxLength={200}
                placeholder="customer@example.com"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
            </label>
          </div>
          <label className="block">
            <span className="text-sm font-medium text-slate-700">Channel</span>
            <select
              value={channel}
              onChange={(e) => setChannel(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-500"
            >
              <option value="web">Web form</option>
              <option value="email">Email</option>
              <option value="phone">Phone</option>
              <option value="chat">Live chat</option>
            </select>
          </label>
          {error && (
            <div className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Send className="h-4 w-4" />
            {loading ? "Processing ticket..." : "Submit ticket"}
          </button>
          {loading && (
            <p className="text-xs text-slate-500">The local model can take a few seconds for each ticket.</p>
          )}
        </form>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-900">Result</h2>
          {result && <StatusBadge status={result.status} />}
        </div>

        {!result && !loading && (
          <p className="mt-4 text-sm text-slate-500">Submit a ticket to see the classification, draft reply, and sources.</p>
        )}

        {result && (
          <div className="mt-4 space-y-4">
            <div className="grid gap-2 sm:grid-cols-2">
              <Metric
                label="Category"
                value={`${result.category} (${Math.round((result.category_confidence || 0) * 100)}%)`}
              />
              <Metric
                label="Priority"
                value={`${result.priority} (${Math.round((result.priority_confidence || 0) * 100)}%)`}
              />
              <Metric label="Top similarity" value={result.top_similarity ?? "-"} />
              <Metric label="LLM" value={result.llm || "-"} />
            </div>

            {result.escalation_reasons?.length > 0 && (
              <div className="rounded-lg bg-amber-50 p-3">
                <div className="text-sm font-medium text-amber-800">Sent to a human agent because:</div>
                <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-amber-800">
                  {result.escalation_reasons.map((reason, index) => (
                    <li key={index}>{reason}</li>
                  ))}
                </ul>
              </div>
            )}

            <div>
              <h3 className="text-sm font-semibold text-slate-700">Draft reply</h3>
              <p className="mt-1 whitespace-pre-line rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-800">
                {result.reply || "(no reply)"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                This is a draft. An agent must approve it before it is sent to the customer.
              </p>
            </div>

            <div>
              <h3 className="text-sm font-semibold text-slate-700">Sources</h3>
              <div className="mt-2">
                <SourceList sources={result.sources} />
              </div>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
