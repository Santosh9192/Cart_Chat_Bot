import { NavLink, Navigate, Outlet, Route, Routes, useNavigate } from "react-router-dom";
import {
  BarChart3,
  BookOpen,
  Files,
  Inbox,
  LayoutDashboard,
  LifeBuoy,
  LogOut,
  Package,
  PlusCircle,
  ScrollText,
  UsersRound,
} from "lucide-react";
import { useAuth } from "./AuthContext.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import Login from "./pages/Login.jsx";
import Overview from "./pages/Overview.jsx";
import NewTicket from "./pages/NewTicket.jsx";
import Tickets from "./pages/Tickets.jsx";
import Analytics from "./pages/Analytics.jsx";
import AskDocs from "./pages/AskDocs.jsx";
import Users from "./pages/Users.jsx";
import Orders from "./pages/Orders.jsx";
import Documents from "./pages/Documents.jsx";
import Audit from "./pages/Audit.jsx";
import PublicSupport from "./pages/PublicSupport.jsx";

const LINKS = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/new", label: "New Ticket", icon: PlusCircle },
  { to: "/tickets", label: "Agent Dashboard", icon: Inbox },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/ask", label: "Ask the Docs", icon: BookOpen },
  { to: "/orders", label: "Orders", icon: Package, adminOnly: true },
  { to: "/documents", label: "Documents", icon: Files, adminOnly: true },
  { to: "/audit", label: "Audit", icon: ScrollText, adminOnly: true },
  { to: "/users", label: "Users", icon: UsersRound, adminOnly: true },
];

function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-3">
          <div className="flex items-center gap-2 text-lg font-semibold text-slate-900">
            <LifeBuoy className="h-5 w-5 text-indigo-600" />
            BrightCart Support Assistant
          </div>
          <nav className="ml-auto flex flex-wrap gap-1">
            {LINKS.filter((link) => !link.adminOnly || user?.role === "admin").map(
              ({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === "/"}
                  className={({ isActive }) =>
                    `flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                      isActive
                        ? "bg-indigo-50 text-indigo-700"
                        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                    }`
                  }
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </NavLink>
              )
            )}
          </nav>
          <div className="flex items-center gap-2 border-l border-slate-200 pl-3 text-sm">
            <span className="text-slate-600" title={user?.email}>
              {user?.name} <span className="text-xs text-slate-400">({user?.role})</span>
            </span>
            <button
              onClick={handleLogout}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1 text-xs text-slate-700 hover:bg-slate-50"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign out
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>

      <footer className="mx-auto max-w-6xl px-4 pb-8 text-xs text-slate-500">
        Draft replies use only BrightCart policy documents. A human agent must approve every reply before it is sent.
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/support" element={<PublicSupport />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/" element={<Overview />} />
          <Route path="/new" element={<NewTicket />} />
          <Route path="/tickets" element={<Tickets />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/ask" element={<AskDocs />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/documents" element={<Documents />} />
          <Route path="/audit" element={<Audit />} />
          <Route path="/users" element={<Users />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
