import { useCallback, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { AlertTriangle, UserPlus, UserRoundX, UserCheck } from "lucide-react";
import api, { errorMessage } from "../api.js";
import { useAuth } from "../AuthContext.jsx";

export default function Users() {
  const { user } = useAuth();
  const [users, setUsers] = useState([]);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("agent");
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/users");
      setUsers(data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (user?.role === "admin") load();
  }, [load, user]);

  if (user && user.role !== "admin") {
    return <Navigate to="/" replace />;
  }

  async function addUser(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await api.post("/users", { name, email, password, role });
      setName("");
      setEmail("");
      setPassword("");
      setRole("agent");
      await load();
      setMessage("User added.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function toggleActive(target) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await api.patch(`/users/${target.id}`, { is_active: !target.is_active });
      await load();
      setMessage(target.is_active ? "User deactivated." : "User activated.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <h1 className="text-lg font-semibold text-slate-900">Team members</h1>

      {error && (
        <div className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {message && <p className="text-sm text-emerald-700">{message}</p>}

      <div className="grid gap-5 lg:grid-cols-5">
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <h2 className="text-sm font-semibold text-slate-900">Add a user</h2>
          <form onSubmit={addUser} className="mt-3 space-y-3">
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Name</span>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                maxLength={100}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Email</span>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Password (8 or more characters)</span>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                minLength={8}
                autoComplete="new-password"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium text-slate-700">Role</span>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-500"
              >
                <option value="agent">Agent</option>
                <option value="admin">Admin</option>
              </select>
            </label>
            <button
              type="submit"
              disabled={busy}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <UserPlus className="h-4 w-4" />
              Add user
            </button>
          </form>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-3">
          <h2 className="text-sm font-semibold text-slate-900">Users</h2>
          {loading && users.length === 0 && <p className="mt-3 text-sm text-slate-500">Loading users...</p>}
          <ul className="mt-3 divide-y divide-slate-100">
            {users.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center gap-2 py-3">
                <div className="min-w-0">
                  <div className="text-sm font-medium text-slate-900">
                    {item.name}
                    {item.id === user?.id && <span className="ml-1 text-xs text-slate-500">(you)</span>}
                  </div>
                  <div className="truncate text-xs text-slate-500">{item.email}</div>
                </div>
                <span
                  className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                    item.role === "admin" ? "bg-indigo-100 text-indigo-800" : "bg-slate-100 text-slate-700"
                  }`}
                >
                  {item.role}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                    item.is_active ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-700"
                  }`}
                >
                  {item.is_active ? "Active" : "Inactive"}
                </span>
                <button
                  onClick={() => toggleActive(item)}
                  disabled={busy || item.id === user?.id}
                  className="ml-auto inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1 text-xs text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  {item.is_active ? <UserRoundX className="h-3.5 w-3.5" /> : <UserCheck className="h-3.5 w-3.5" />}
                  {item.is_active ? "Deactivate" : "Activate"}
                </button>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
