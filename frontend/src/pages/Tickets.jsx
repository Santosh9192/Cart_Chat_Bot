import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Archive,
  Check,
  ChevronLeft,
  ChevronRight,
  Download,
  RefreshCw,
  Save,
  Search,
  ShieldAlert,
  Sparkles,
  Undo2,
  UserCheck,
  UserRound,
  UserRoundX,
} from "lucide-react";
import api, { errorMessage } from "../api.js";
import { useAuth } from "../AuthContext.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import SourceList from "../components/SourceList.jsx";

const FILTERS = [
  { value: "", label: "All" },
  { value: "processing", label: "Processing" },
  { value: "needs_human", label: "Needs human" },
  { value: "auto_replied", label: "Auto replied" },
  { value: "escalated", label: "Admin escalations" },
  { value: "approved", label: "Approved" },
  { value: "closed", label: "Closed" },
];

const CATEGORIES = ["billing", "technical", "account", "shipping", "returns", "general"];
const PRIORITIES = ["low", "medium", "high", "urgent"];
const PAGE_SIZE = 20;

export default function Tickets() {
  const auth = useAuth();
  const isAdmin = auth?.user?.role === "admin";
  const [tickets, setTickets] = useState([]);
  const [total, setTotal] = useState(0);
  const [stats, setStats] = useState(null);
  const [filter, setFilter] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [query, setQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [selectedId, setSelectedId] = useState(null);
  const [editedReply, setEditedReply] = useState("");
  const [categoryChoice, setCategoryChoice] = useState("");
  const [priorityChoice, setPriorityChoice] = useState("");
  const [emailNote, setEmailNote] = useState("");
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const selected = tickets.find((t) => t.id === selectedId) || null;

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = { limit: PAGE_SIZE, offset };
      if (filter === "escalated") params.escalated = true;
      else if (filter) params.status = filter;
      if (query) params.q = query;
      const [ticketsRes, statsRes] = await Promise.all([
        api.get("/tickets", { params }),
        api.get("/stats"),
      ]);
      const payload = ticketsRes.data;
      setTickets(Array.isArray(payload) ? payload : payload.items || []);
      setTotal(Array.isArray(payload) ? payload.length : payload.total || 0);
      setStats(statsRes.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [filter, query, offset]);

  useEffect(() => {
    load();
  }, [load]);

  const selectedStatus = selected?.status;
  const selectedTicketId = selected?.id;
  const refreshSelected = useCallback(async (id, keepReply = false) => {
    const { data } = await api.get(`/tickets/${id}`);
    setSelectedId(data.id);
    if (!keepReply) setEditedReply(data.edited_reply || data.reply || "");
    setCategoryChoice(data.category || "");
    setPriorityChoice(data.priority || "");
    await load();
  }, [load]);

  // A ticket from the public form starts as "processing". Poll until the AI finishes.
  useEffect(() => {
    if (!selectedTicketId || selectedStatus !== "processing") return undefined;
    const timer = setInterval(async () => {
      try {
        const { data } = await api.get(`/tickets/${selectedTicketId}`);
        if (data.status !== "processing") {
          await refreshSelected(selectedTicketId, false);
          setMessage("AI draft is ready. Check the reply and sources, then approve.");
        } else {
          await load();
        }
      } catch {
        // Try again on the next tick.
      }
    }, 4000);
    return () => clearInterval(timer);
  }, [selectedTicketId, selectedStatus, refreshSelected, load]);

  function selectFilter(value) {
    setFilter(value);
    setOffset(0);
  }

  function submitSearch(event) {
    event.preventDefault();
    setQuery(searchInput.trim());
    setOffset(0);
  }

  function clearSearch() {
    setSearchInput("");
    setQuery("");
    setOffset(0);
  }

  function selectTicket(ticket) {
    setSelectedId(ticket.id);
    setEditedReply(ticket.edited_reply || ticket.reply || "");
    setCategoryChoice(ticket.category || "");
    setPriorityChoice(ticket.priority || "");
    setEmailNote("");
    setMessage("");
    setError("");
  }

  async function approve() {
    if (!selected) return;
    setBusy(true);
    setMessage("");
    setEmailNote("");
    setError("");
    try {
      const payload = {};
      if (editedReply.trim() && editedReply !== selected.reply) {
        payload.edited_reply = editedReply.trim();
      }
      const { data } = await api.post(`/tickets/${selected.id}/approve`, payload);
      await refreshSelected(selected.id);
      setMessage("Reply approved.");
      if (data?.email_sent) setEmailNote("Email sent to the customer.");
      else if (data?.email_error) setEmailNote(`Email not sent: ${data.email_error}`);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function escalate() {
    if (!selected) return;
    setBusy(true);
    setMessage("");
    setEmailNote("");
    setError("");
    try {
      await api.post(`/tickets/${selected.id}/escalate`);
      await refreshSelected(selected.id);
      setMessage("Ticket sent to a human agent.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function runAction(path, body, successMessage) {
    if (!selected) return;
    setBusy(true);
    setMessage("");
    setEmailNote("");
    setError("");
    try {
      await api.post(`/tickets/${selected.id}/${path}`, body);
      await refreshSelected(selected.id, true);
      setMessage(successMessage);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function generateDraft() {
    if (!selected) return;
    setBusy(true);
    setMessage("");
    setEmailNote("");
    setError("");
    try {
      await api.post(`/tickets/${selected.id}/draft`, {});
      await refreshSelected(selected.id, false);
      setMessage("Draft ready. Check the reply and sources, then approve.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function exportCsv() {
    setError("");
    try {
      const { data } = await api.get("/tickets/export.csv", { responseType: "blob" });
      const url = URL.createObjectURL(data);
      const link = document.createElement("a");
      link.href = url;
      link.download = "tickets.csv";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-lg font-semibold text-slate-900">Agent Dashboard</h1>
        {stats && (
          <div className="flex flex-wrap items-center gap-2 text-sm text-slate-600">
            <span className="rounded-full bg-white px-3 py-1 shadow-sm">Total: {stats.total}</span>
            <span className="rounded-full bg-white px-3 py-1 shadow-sm">
              Auto reply rate: {(stats.auto_reply_rate * 100).toFixed(1)}%
            </span>
          </div>
        )}
        <button
          onClick={exportCsv}
          className="ml-auto inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
        >
          <Download className="h-4 w-4" />
          Export CSV
        </button>
        <button
          onClick={load}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      <form onSubmit={submitSearch} className="flex flex-wrap items-center gap-2">
        <div className="relative flex-1 sm:max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            maxLength={200}
            placeholder="Search subject or message"
            aria-label="Search tickets"
            className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-9 pr-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
        </div>
        <button
          type="submit"
          className="rounded-lg bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700"
        >
          Search
        </button>
        {query && (
          <button
            type="button"
            onClick={clearSearch}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
          >
            Clear
          </button>
        )}
        <span className="ml-auto text-xs text-slate-500">{total} tickets</span>
      </form>

      <div className="flex flex-wrap gap-1.5">
        {FILTERS.map((item) => (
          <button
            key={item.value}
            onClick={() => selectFilter(item.value)}
            className={`rounded-full px-3 py-1 text-sm font-medium ${
              filter === item.value
                ? "bg-indigo-600 text-white"
                : "bg-white text-slate-600 shadow-sm hover:bg-slate-100"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-5">
        <div className="lg:col-span-2">
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
            {tickets.length === 0 && (
              <p className="p-4 text-sm text-slate-500">
                {loading
                  ? "Loading tickets..."
                  : query || filter
                    ? "No tickets match this view."
                    : "No tickets yet. Submit one from the New Ticket page."}
              </p>
            )}
            <ul className="divide-y divide-slate-100">
              {tickets.map((ticket) => (
                <li key={ticket.id}>
                  <button
                    onClick={() => selectTicket(ticket)}
                    className={`w-full px-4 py-3 text-left transition ${
                      ticket.id === selectedId ? "bg-indigo-50" : "hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-medium text-slate-400">#{ticket.id}</span>
                      <span className="truncate text-sm font-medium text-slate-900">{ticket.subject}</span>
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <StatusBadge status={ticket.status} />
                      <span>{ticket.category || "unknown"}</span>
                      <span>{ticket.priority || "unknown"}</span>
                      {ticket.order_verified && <span className="text-emerald-600">order verified</span>}
                      {ticket.escalated_to_admin && (
                        <span className="font-medium text-amber-700">escalated to admin</span>
                      )}
                    </div>
                  </button>
                </li>
              ))}
            </ul>
            {total > PAGE_SIZE && (
              <div className="flex items-center justify-between border-t border-slate-100 px-4 py-2 text-xs text-slate-600">
                <button
                  onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                  disabled={offset === 0 || loading}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2 py-1 hover:bg-slate-50 disabled:opacity-50"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                  Previous
                </button>
                <span>
                  {offset + 1}-{Math.min(offset + PAGE_SIZE, total)} of {total}
                </span>
                <button
                  onClick={() => setOffset(offset + PAGE_SIZE)}
                  disabled={offset + PAGE_SIZE >= total || loading}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2 py-1 hover:bg-slate-50 disabled:opacity-50"
                >
                  Next
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="lg:col-span-3">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            {!selected && (
              <p className="text-sm text-slate-500">Select a ticket to review the draft reply, sources, and actions.</p>
            )}
            {selected && (
              <div className="space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold text-slate-900">
                      #{selected.id} {selected.subject}
                    </h2>
                    <p className="mt-1 text-xs text-slate-500">
                      {selected.category || "unknown"} ({((selected.category_confidence || 0) * 100).toFixed(0)}%) ·{" "}
                      {selected.priority || "unknown"} ({((selected.priority_confidence || 0) * 100).toFixed(0)}%) · top similarity{" "}
                      {selected.top_similarity ?? "-"}
                      {selected.reviewed_by && (
                        <>
                          {" "}· reviewed by {selected.reviewed_by}
                          {selected.reviewed_at ? ` at ${selected.reviewed_at.replace("T", " ").slice(0, 16)} UTC` : ""}
                        </>
                      )}
                    </p>
                  </div>
                  <StatusBadge status={selected.status} />
                </div>

                <div className="rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-600">
                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
                    {(selected.customer_name || selected.customer_email) && (
                      <span>
                        Customer: {[selected.customer_name, selected.customer_email].filter(Boolean).join(" · ")}
                      </span>
                    )}
                    {selected.channel && <span>Channel: {selected.channel}</span>}
                    <span>Assigned to: {selected.assigned_to || "nobody"}</span>
                    {selected.order_verified && selected.order && (
                      <span className="w-full rounded bg-emerald-50 px-2 py-1 text-emerald-800">
                        Order #{selected.order_id} verified: {selected.order.status || "unknown status"}
                        {selected.order.items ? ` · ${selected.order.items}` : ""}
                        {selected.order.placed_at ? ` · placed ${selected.order.placed_at}` : ""}
                      </span>
                    )}
                    {!selected.order_verified && selected.order_id && (
                      <span className="w-full rounded bg-amber-50 px-2 py-1 text-amber-800">
                        Order #{selected.order_id} not verified: this email does not match our order list.
                      </span>
                    )}
                    <span className="ml-auto flex gap-1.5">
                      <button
                        onClick={() => runAction("assign", {}, "Ticket assigned to you.")}
                        disabled={busy}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                      >
                        <UserCheck className="h-3.5 w-3.5" />
                        Assign to me
                      </button>
                      {selected.assigned_to && (
                        <button
                          onClick={() => runAction("assign", { unassign: true }, "Ticket unassigned.")}
                          disabled={busy}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                        >
                          <UserRoundX className="h-3.5 w-3.5" />
                          Unassign
                        </button>
                      )}
                    </span>
                  </div>
                </div>

                {selected.escalated_to_admin && (
                  <div className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
                    <span className="font-medium">Escalated to admin.</span> An admin must handle this ticket.
                  </div>
                )}

                <div>
                  <h3 className="text-sm font-semibold text-slate-700">Customer message</h3>
                  <p className="mt-1 whitespace-pre-line rounded-lg bg-slate-50 p-3 text-sm text-slate-800">
                    {selected.body}
                  </p>
                </div>

                {selected.escalation_reasons?.length > 0 && (
                  <div className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
                    <div className="font-medium">Guard reasons</div>
                    <ul className="mt-1 list-disc space-y-0.5 pl-5">
                      {selected.escalation_reasons.map((reason, index) => (
                        <li key={index}>{reason}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <label className="text-sm font-semibold text-slate-700" htmlFor="reply">
                      Reply to customer (edit before approval if needed)
                    </label>
                    {selected.status !== "closed" &&
                      selected.status !== "approved" &&
                      selected.status !== "processing" && (
                        <button
                          onClick={generateDraft}
                          disabled={busy}
                          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
                        >
                          <Sparkles className="h-3.5 w-3.5" />
                          {busy ? "Writing draft..." : selected.reply ? "Regenerate AI draft" : "Generate AI draft"}
                        </button>
                      )}
                  </div>
                  {selected.status === "processing" && (
                    <p className="mt-1 rounded-lg bg-indigo-50 px-3 py-2 text-xs text-indigo-800">
                      The AI is writing the draft. This page updates by itself when the reply is ready.
                    </p>
                  )}
                  <textarea
                    id="reply"
                    value={editedReply}
                    onChange={(e) => setEditedReply(e.target.value)}
                    rows={5}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
                  />
                  {selected.category_probabilities && (
                    <p className="mt-1 text-xs text-slate-500">
                      Category confidence:{" "}
                      {Object.entries(selected.category_probabilities)
                        .map(([name, value]) => `${name} ${Math.round(value * 100)}%`)
                        .join(", ")}
                    </p>
                  )}
                </div>

                <div className="rounded-lg border border-slate-200 p-3">
                  <h3 className="text-sm font-semibold text-slate-700">Model prediction</h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Predicted: {selected.predicted_category || selected.category || "unknown"} /{" "}
                    {selected.predicted_priority || selected.priority || "unknown"}
                    {(selected.corrected_category || selected.corrected_priority) && " · corrected by an agent"}
                  </p>
                  <div className="mt-2 flex flex-wrap items-end gap-2">
                    <label className="text-xs text-slate-600">
                      Correct category
                      <select
                        value={categoryChoice}
                        onChange={(e) => setCategoryChoice(e.target.value)}
                        className="mt-1 block rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm text-slate-800"
                      >
                        {CATEGORIES.map((value) => (
                          <option key={value} value={value}>
                            {value}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="text-xs text-slate-600">
                      Correct priority
                      <select
                        value={priorityChoice}
                        onChange={(e) => setPriorityChoice(e.target.value)}
                        className="mt-1 block rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm text-slate-800"
                      >
                        {PRIORITIES.map((value) => (
                          <option key={value} value={value}>
                            {value}
                          </option>
                        ))}
                      </select>
                    </label>
                    <button
                      onClick={() =>
                        runAction(
                          "correct",
                          { category: categoryChoice, priority: priorityChoice },
                          "Correction saved. It will be used on the next retrain."
                        )
                      }
                      disabled={busy}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                    >
                      <Save className="h-4 w-4" />
                      Save correction
                    </button>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={approve}
                    disabled={busy || !editedReply.trim()}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-60"
                  >
                    <Check className="h-4 w-4" />
                    Approve reply
                  </button>
                  <button
                    onClick={escalate}
                    disabled={busy || selected.status === "needs_human"}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-amber-100 px-3 py-2 text-sm font-medium text-amber-800 hover:bg-amber-200 disabled:opacity-60"
                  >
                    <UserRound className="h-4 w-4" />
                    Escalate to human
                  </button>
                  {!selected.escalated_to_admin &&
                    selected.status !== "approved" &&
                    selected.status !== "closed" && (
                      <button
                        onClick={
                          () => runAction("escalate-admin", {}, "Ticket escalated to the admin queue.")
                        }
                        disabled={busy}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm font-medium text-amber-800 hover:bg-amber-100 disabled:opacity-60"
                      >
                        <ShieldAlert className="h-4 w-4" />
                        Escalate to admin
                      </button>
                    )}
                  {selected.escalated_to_admin && isAdmin && (
                    <button
                      onClick={() => runAction("clear-escalation", {}, "Escalation cleared.")}
                      disabled={busy}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                    >
                      <Undo2 className="h-4 w-4" />
                      Clear escalation
                    </button>
                  )}
                  <button
                    onClick={() => runAction("close", {}, "Ticket closed.")}
                    disabled={busy || selected.status === "closed"}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                  >
                    <Archive className="h-4 w-4" />
                    Close ticket
                  </button>
                  {message && <span className="text-sm text-emerald-700">{message}</span>}
                  {emailNote && <span className="text-sm text-slate-600">{emailNote}</span>}
                </div>

                <div>
                  <h3 className="text-sm font-semibold text-slate-700">Sources</h3>
                  <div className="mt-2">
                    <SourceList sources={selected.sources} />
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
