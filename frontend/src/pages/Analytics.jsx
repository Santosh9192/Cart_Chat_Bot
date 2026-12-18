import { useEffect, useState } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import api, { errorMessage } from "../api.js";

function BarList({ title, data, emptyText = "No data yet.", sort = true }) {
  let entries = Object.entries(data || {});
  if (sort) entries = entries.sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, value]) => value));
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold text-slate-900">{title}</h2>
      {entries.length === 0 ? (
        <p className="mt-3 text-sm text-slate-500">{emptyText}</p>
      ) : (
        <ul className="mt-3 space-y-2">
          {entries.map(([label, value]) => (
            <li key={label}>
              <div className="flex items-center justify-between text-sm text-slate-700">
                <span>{label.replaceAll("_", " ")}</span>
                <span className="font-semibold text-slate-900">{value}</span>
              </div>
              <div className="mt-1 h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-indigo-500"
                  style={{ width: `${(value / max) * 100}%` }}
                />
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function StatCard({ label, value }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className="mt-1 text-2xl font-semibold text-slate-900">{value}</div>
    </div>
  );
}

export default function Analytics() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function load() {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/analytics");
      setData(res.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-3">
        <h1 className="text-lg font-semibold text-slate-900">Ticket Analytics</h1>
        <button
          onClick={load}
          disabled={loading}
          className="ml-auto inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-3 sm:grid-cols-3">
            <StatCard label="Total tickets" value={data.total} />
            <StatCard label="Auto reply rate" value={`${(data.auto_reply_rate * 100).toFixed(1)}%`} />
            <StatCard label="Approval rate" value={`${(data.approval_rate * 100).toFixed(1)}%`} />
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <StatCard
              label="Edited before approval"
              value={typeof data.edit_rate === "number" ? `${(data.edit_rate * 100).toFixed(1)}%` : "-"}
            />
            <StatCard
              label="Category accuracy on corrections"
              value={
                typeof data.corrections?.category_accuracy === "number"
                  ? `${(data.corrections.category_accuracy * 100).toFixed(1)}% (${data.corrections.corrected_category})`
                  : "No corrections yet"
              }
            />
            <StatCard
              label="Priority accuracy on corrections"
              value={
                typeof data.corrections?.priority_accuracy === "number"
                  ? `${(data.corrections.priority_accuracy * 100).toFixed(1)}% (${data.corrections.corrected_priority})`
                  : "No corrections yet"
              }
            />
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <BarList title="Tickets by status" data={data.by_status} />
            <BarList title="Tickets by category" data={data.by_category} />
            <BarList title="Tickets by priority" data={data.by_priority} />
            <BarList title="Escalation reasons" data={data.escalation_reasons} emptyText="No escalations yet." />
          </div>

          <BarList
            title="Tickets in the last 7 days"
            sort={false}
            data={Object.fromEntries((data.tickets_per_day || []).map((item) => [item.date, item.count]))}
          />
        </>
      )}
    </div>
  );
}
