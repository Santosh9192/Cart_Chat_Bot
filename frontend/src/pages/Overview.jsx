import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ArrowRight, RefreshCw } from "lucide-react";
import api, { errorMessage } from "../api.js";
import { useAuth } from "../AuthContext.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

function StatCard({ label, value }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className="mt-1 text-2xl font-semibold text-slate-900">{value}</div>
    </div>
  );
}

function TicketRow({ ticket }) {
  return (
    <li className="flex flex-wrap items-center gap-2 py-2.5">
      <span className="text-xs font-medium text-slate-400">#{ticket.id}</span>
      <span className="min-w-0 flex-1 truncate text-sm font-medium text-slate-900">{ticket.subject}</span>
      <span className="text-xs text-slate-500">{ticket.category || "unknown"}</span>
      <span className="text-xs text-slate-500">{ticket.priority || "unknown"}</span>
      <StatusBadge status={ticket.status} />
    </li>
  );
}

export default function Overview() {
  const auth = useAuth();
  const isAdmin = auth?.user?.role === "admin";
  const [analytics, setAnalytics] = useState(null);
  const [queue, setQueue] = useState([]);
  const [recent, setRecent] = useState([]);
  const [escalations, setEscalations] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const requests = [
        api.get("/analytics"),
        api.get("/tickets", { params: { status: "needs_human", limit: 5 } }),
        api.get("/tickets", { params: { limit: 5 } }),
      ];
      if (isAdmin) requests.push(api.get("/tickets", { params: { escalated: true, limit: 5 } }));
      const [analyticsRes, queueRes, recentRes, escalatedRes] = await Promise.all(requests);
      setAnalytics(analyticsRes.data);
      setQueue(queueRes.data.items || []);
      setRecent(recentRes.data.items || []);
      setEscalations(escalatedRes?.data?.items || []);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [isAdmin]);

  useEffect(() => {
    load();
  }, [load]);

  const needsHuman = analytics?.by_status?.needs_human || 0;
  const escalatedCount = analytics?.escalated_to_admin || 0;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-lg font-semibold text-slate-900">Overview</h1>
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

      {analytics && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard label="Total tickets" value={analytics.total} />
          <StatCard label="Needs a human" value={needsHuman} />
          <StatCard label="Auto reply rate" value={`${(analytics.auto_reply_rate * 100).toFixed(1)}%`} />
          <StatCard label="Approval rate" value={`${(analytics.approval_rate * 100).toFixed(1)}%`} />
        </div>
      )}

      {isAdmin && (
        <section className="rounded-2xl border border-amber-200 bg-amber-50/50 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Escalated to admin ({escalatedCount})</h2>
            <Link
              to="/tickets"
              className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-800"
            >
              Open dashboard
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {escalations.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No escalations. Agents handle other tickets alone.</p>
          ) : (
            <ul className="mt-2 divide-y divide-amber-100">
              {escalations.map((ticket) => (
                <TicketRow key={ticket.id} ticket={ticket} />
              ))}
            </ul>
          )}
        </section>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Needs a human ({needsHuman})</h2>
            <Link
              to="/tickets"
              className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-800"
            >
              Open dashboard
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {queue.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No tickets are waiting for a human.</p>
          ) : (
            <ul className="mt-2 divide-y divide-slate-100">
              {queue.map((ticket) => (
                <TicketRow key={ticket.id} ticket={ticket} />
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Recent tickets</h2>
            <Link
              to="/new"
              className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-800"
            >
              New ticket
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {recent.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No tickets yet. Submit the first one from New Ticket.</p>
          ) : (
            <ul className="mt-2 divide-y divide-slate-100">
              {recent.map((ticket) => (
                <TicketRow key={ticket.id} ticket={ticket} />
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
