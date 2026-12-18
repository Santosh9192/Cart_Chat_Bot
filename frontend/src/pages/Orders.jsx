import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AlertTriangle, Download, Package, RefreshCw, Trash2, Upload } from "lucide-react";
import api, { errorMessage } from "../api.js";

const SAMPLE_CSV =
  "order_id,customer_email,customer_name,status,items,total,placed_at,shipped_at,delivered_at\n" +
  "BC-2001,customer@example.com,Customer Name,shipped,Wireless Mouse x1,34.97,2026-12-01,2026-12-02,\n";

export default function Orders() {
  const [orders, setOrders] = useState([]);
  const [total, setTotal] = useState(0);
  const [file, setFile] = useState(null);
  const [mode, setMode] = useState("replace");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [busyId, setBusyId] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const fileInput = useRef(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/admin/orders");
      setOrders(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const visibleOrders = useMemo(() => {
    const needle = search.trim().toLowerCase();
    if (!needle) return orders;
    return orders.filter((order) =>
      [order.order_id, order.customer_name, order.customer_email, order.status, order.items]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(needle))
    );
  }, [orders, search]);

  async function upload(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (!file) {
      setError("Choose a CSV file first.");
      return;
    }
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("mode", mode);
      const { data } = await api.post("/admin/orders/upload", form);
      const action = data.mode === "merge" ? "Added or updated" : "Replaced the list with";
      setMessage(`${data.filename}: ${action} ${data.imported} orders. Total orders: ${data.total}.`);
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setUploading(false);
    }
  }

  async function removeOrder(order) {
    setError("");
    setMessage("");
    if (!window.confirm(`Delete order ${order.order_id}? Customers can no longer verify with this order.`)) {
      return;
    }
    setBusyId(order.order_id);
    try {
      const { data } = await api.delete(`/admin/orders/${encodeURIComponent(order.order_id)}`);
      setMessage(`Order ${data.deleted} deleted. Total orders: ${data.total}.`);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusyId("");
    }
  }

  function downloadCsv() {
    const header =
      "order_id,customer_email,customer_name,status,items,total,placed_at,shipped_at,delivered_at";
    const escape = (value) => {
      const text = value == null ? "" : String(value);
      return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
    };
    const rows = visibleOrders.map((order) =>
      [
        order.order_id,
        order.customer_email,
        order.customer_name,
        order.status,
        order.items,
        order.total,
        order.placed_at,
        order.shipped_at,
        order.delivered_at,
      ]
        .map(escape)
        .join(",")
    );
    const blob = new Blob([[header, ...rows].join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "orders.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function downloadSample() {
    const blob = new Blob([SAMPLE_CSV], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "orders-sample.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-5">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
            <Package className="h-5 w-5 text-indigo-600" />
            Order records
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
          Customer verification uses these records. A ticket is verified when the order number exists and the
          customer email matches the email on the order.
        </p>
        <p className="mt-1 text-xs text-slate-500">
          CSV columns: order_id, customer_email, customer_name, status, items, total, placed_at, shipped_at,
          delivered_at. Only order_id and customer_email are required.
        </p>

        <form onSubmit={upload} className="mt-4 space-y-3">
          <div className="flex flex-wrap items-center gap-3">
            <input
              ref={fileInput}
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="text-sm text-slate-700 file:mr-3 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:py-1.5 file:text-sm file:text-slate-700 hover:file:bg-slate-50"
            />
            <button
              type="submit"
              disabled={uploading}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <Upload className="h-4 w-4" />
              {uploading ? "Uploading..." : "Upload CSV"}
            </button>
            <button
              type="button"
              onClick={downloadSample}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 hover:bg-slate-50"
            >
              <Download className="h-4 w-4" />
              Sample CSV
            </button>
            <button
              type="button"
              onClick={downloadCsv}
              disabled={visibleOrders.length === 0}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-60"
            >
              <Download className="h-4 w-4" />
              Export shown orders
            </button>
          </div>
          <div className="flex flex-wrap gap-4 text-sm text-slate-700">
            <label className="inline-flex items-center gap-1.5">
              <input
                type="radio"
                name="mode"
                value="replace"
                checked={mode === "replace"}
                onChange={() => setMode("replace")}
              />
              Replace all orders
            </label>
            <label className="inline-flex items-center gap-1.5">
              <input
                type="radio"
                name="mode"
                value="merge"
                checked={mode === "merge"}
                onChange={() => setMode("merge")}
              />
              Add and update orders (keep the others)
            </label>
          </div>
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
          <h2 className="text-sm font-semibold text-slate-900">
            Saved orders ({total}
            {search.trim() ? `, shown ${visibleOrders.length}` : ""})
          </h2>
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search order, name, email, status..."
            aria-label="Search orders"
            className="w-64 rounded-lg border border-slate-300 px-3 py-1.5 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
        </div>
        {orders.length === 0 ? (
          <p className="p-4 text-sm text-slate-500">
            {loading ? "Loading orders..." : "No orders yet. Upload a CSV file to add order records."}
          </p>
        ) : visibleOrders.length === 0 ? (
          <p className="p-4 text-sm text-slate-500">No orders match your search.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-700">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-4 py-2 font-medium">Order</th>
                  <th className="px-4 py-2 font-medium">Customer</th>
                  <th className="px-4 py-2 font-medium">Email</th>
                  <th className="px-4 py-2 font-medium">Status</th>
                  <th className="px-4 py-2 font-medium">Items</th>
                  <th className="px-4 py-2 font-medium">Total</th>
                  <th className="px-4 py-2 font-medium">Placed</th>
                  <th className="px-4 py-2 font-medium">Shipped</th>
                  <th className="px-4 py-2 font-medium">Delivered</th>
                  <th className="px-4 py-2 font-medium" />
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {visibleOrders.map((order) => (
                  <tr key={order.order_id}>
                    <td className="whitespace-nowrap px-4 py-2 font-medium text-slate-900">{order.order_id}</td>
                    <td className="px-4 py-2">{order.customer_name || "-"}</td>
                    <td className="px-4 py-2">{order.customer_email}</td>
                    <td className="px-4 py-2">{order.status || "-"}</td>
                    <td className="px-4 py-2">{order.items || "-"}</td>
                    <td className="px-4 py-2">{order.total ?? "-"}</td>
                    <td className="whitespace-nowrap px-4 py-2">{order.placed_at || "-"}</td>
                    <td className="whitespace-nowrap px-4 py-2">{order.shipped_at || "-"}</td>
                    <td className="whitespace-nowrap px-4 py-2">{order.delivered_at || "-"}</td>
                    <td className="px-4 py-2">
                      <button
                        onClick={() => removeOrder(order)}
                        disabled={busyId === order.order_id}
                        aria-label={`Delete order ${order.order_id}`}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2 py-1 text-xs text-red-700 hover:bg-red-50 disabled:opacity-50"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
