import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../AuthContext.jsx";
import ProtectedRoute from "../components/ProtectedRoute.jsx";
import Login from "../pages/Login.jsx";
import Users from "../pages/Users.jsx";
import api, { getToken, setToken } from "../api.js";

vi.mock("../api.js", () => ({
  default: { get: vi.fn(), post: vi.fn(), patch: vi.fn() },
  errorMessage: (error) => error.response?.data?.detail || error.message || "Request failed.",
  getToken: () => localStorage.getItem("brightcart_token"),
  setToken: (token) => localStorage.setItem("brightcart_token", token),
  clearToken: () => localStorage.removeItem("brightcart_token"),
}));

const ADMIN = { id: 1, email: "admin@company.com", name: "Admin", role: "admin", is_active: true };
const AGENT = { id: 2, email: "agent@company.com", name: "Asha", role: "agent", is_active: true };

function renderLogin() {
  return render(
    <MemoryRouter initialEntries={["/login"]}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<div>Home page</div>} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Login", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("signs in and opens the app", async () => {
    api.post.mockResolvedValue({ data: { access_token: "token-123", user: AGENT } });
    const user = userEvent.setup();
    renderLogin();

    await user.type(screen.getByPlaceholderText("agent@company.com"), "agent@company.com");
    await user.type(screen.getByPlaceholderText("Your password"), "agent-pass-1");
    await user.click(screen.getByRole("button", { name: /Sign in/i }));

    expect(api.post).toHaveBeenCalledWith("/auth/login", {
      email: "agent@company.com",
      password: "agent-pass-1",
    });
    expect(await screen.findByText("Home page")).toBeInTheDocument();
    expect(getToken()).toBe("token-123");
  });

  it("shows the error for a wrong password", async () => {
    api.post.mockRejectedValue({ response: { status: 401, data: { detail: "Wrong email or password." } } });
    const user = userEvent.setup();
    renderLogin();

    await user.type(screen.getByPlaceholderText("agent@company.com"), "agent@company.com");
    await user.type(screen.getByPlaceholderText("Your password"), "wrong-pass");
    await user.click(screen.getByRole("button", { name: /Sign in/i }));

    expect(await screen.findByText("Wrong email or password.")).toBeInTheDocument();
    expect(getToken()).toBeNull();
  });
});

describe("ProtectedRoute", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("sends a visitor without a token to the login page", async () => {
    render(
      <MemoryRouter initialEntries={["/tickets"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<div>Login page</div>} />
            <Route element={<ProtectedRoute />}>
              <Route path="/tickets" element={<div>Secret page</div>} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );
    expect(await screen.findByText("Login page")).toBeInTheDocument();
    expect(screen.queryByText("Secret page")).not.toBeInTheDocument();
  });

  it("loads the current user from a saved token and shows the page", async () => {
    setToken("saved-token");
    api.get.mockResolvedValue({ data: AGENT });
    render(
      <MemoryRouter initialEntries={["/tickets"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<div>Login page</div>} />
            <Route element={<ProtectedRoute />}>
              <Route path="/tickets" element={<div>Secret page</div>} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );
    expect(await screen.findByText("Secret page")).toBeInTheDocument();
    expect(api.get).toHaveBeenCalledWith("/auth/me");
  });

  it("clears a bad token and returns to login", async () => {
    setToken("expired-token");
    api.get.mockRejectedValue(new Error("401"));
    render(
      <MemoryRouter initialEntries={["/tickets"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<div>Login page</div>} />
            <Route element={<ProtectedRoute />}>
              <Route path="/tickets" element={<div>Secret page</div>} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );
    expect(await screen.findByText("Login page")).toBeInTheDocument();
    await waitFor(() => expect(getToken()).toBeNull());
  });
});

describe("Users page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  function renderUsers() {
    return render(
      <MemoryRouter>
        <AuthProvider>
          <Users />
        </AuthProvider>
      </MemoryRouter>
    );
  }

  it("lists users and lets an admin add one", async () => {
    setToken("token");
    api.get.mockImplementation((url) => {
      if (url === "/auth/me") return Promise.resolve({ data: ADMIN });
      if (url === "/users") return Promise.resolve({ data: [ADMIN, { ...AGENT, id: 3, email: "new@company.com", name: "New" }] });
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
    api.post.mockResolvedValue({ data: { ...AGENT, id: 4 } });
    const user = userEvent.setup();
    renderUsers();

    expect(await screen.findByText("new@company.com")).toBeInTheDocument();
    expect(screen.getByText(/\(you\)/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/Name/i), "Ravi");
    await user.type(screen.getByLabelText(/Email/i), "ravi@company.com");
    await user.type(screen.getByLabelText(/Password/i), "ravi-pass-1");
    await user.click(screen.getByRole("button", { name: /Add user/i }));

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/users", {
        name: "Ravi",
        email: "ravi@company.com",
        password: "ravi-pass-1",
        role: "agent",
      })
    );
    expect(await screen.findByText("User added.")).toBeInTheDocument();
  });

  it("hides the page from a non-admin user", async () => {
    setToken("token");
    api.get.mockResolvedValue({ data: AGENT });
    render(
      <MemoryRouter initialEntries={["/users"]}>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<div>Home page</div>} />
            <Route path="/users" element={<Users />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );
    expect(await screen.findByText("Home page")).toBeInTheDocument();
  });
});
