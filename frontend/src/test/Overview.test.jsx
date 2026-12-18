import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Overview from "../pages/Overview.jsx";
import { useAuth } from "../AuthContext.jsx";
import api from "../api.js";

vi.mock("../AuthContext.jsx", () => ({ useAuth: vi.fn() }));

vi.mock("../api.js", () => ({
  default: { get: vi.fn(), post: vi.fn() },
  errorMessage: (error) => error.message || "Request failed.",
}));

const ANALYTICS = {
  total: 7,
  auto_reply_rate: 0.5714,
  approval_rate: 0.2857,
  by_status: { needs_human: 2, auto_replied: 4, approved: 1 },
};

const QUEUE_TICKET = {
  id: 4,
  subject: "Parcel stuck for a week",
  category: "shipping",
  priority: "high",
  status: "needs_human",
};

const RECENT_TICKET = {
  id: 7,
  subject: "Refund question",
  category: "returns",
  priority: "medium",
  status: "auto_replied",
};

describe("Overview page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAuth.mockReturnValue({ user: { email: "agent@test.local", role: "agent" } });
    api.get.mockImplementation((url, config) => {
      if (url === "/analytics") return Promise.resolve({ data: ANALYTICS });
      if (url === "/tickets") {
        if (config?.params?.status === "needs_human") {
          return Promise.resolve({ data: { items: [QUEUE_TICKET], total: 1 } });
        }
        return Promise.resolve({ data: { items: [RECENT_TICKET], total: 1 } });
      }
      return Promise.reject(new Error(`Unexpected GET ${url}`));
    });
  });

  it("shows totals, the human queue, and recent tickets", async () => {
    render(
      <MemoryRouter>
        <Overview />
      </MemoryRouter>
    );

    expect(await screen.findByText("Needs a human (2)")).toBeInTheDocument();
    expect(screen.getByText("57.1%")).toBeInTheDocument();
    expect(screen.getByText("28.6%")).toBeInTheDocument();
    expect(await screen.findByText("Parcel stuck for a week")).toBeInTheDocument();
    expect(screen.getByText("Refund question")).toBeInTheDocument();
  });

  it("shows empty messages when there is no data", async () => {
    api.get.mockImplementation((url) => {
      if (url === "/analytics") {
        return Promise.resolve({
          data: { total: 0, auto_reply_rate: 0, approval_rate: 0, by_status: {} },
        });
      }
      return Promise.resolve({ data: { items: [], total: 0 } });
    });
    render(
      <MemoryRouter>
        <Overview />
      </MemoryRouter>
    );

    expect(await screen.findByText("No tickets are waiting for a human.")).toBeInTheDocument();
    expect(screen.getByText("No tickets yet. Submit the first one from New Ticket.")).toBeInTheDocument();
  });

  it("shows the admin escalation queue to admins only", async () => {
    useAuth.mockReturnValue({ user: { email: "admin@test.local", role: "admin" } });
    const escalated = {
      id: 9,
      subject: "Manager approval needed",
      category: "billing",
      priority: "high",
      status: "needs_human",
      escalated_to_admin: true,
    };
    api.get.mockImplementation((url, config) => {
      if (url === "/analytics") {
        return Promise.resolve({ data: { ...ANALYTICS, escalated_to_admin: 1 } });
      }
      if (config?.params?.escalated) {
        return Promise.resolve({ data: { items: [escalated], total: 1 } });
      }
      if (config?.params?.status === "needs_human") {
        return Promise.resolve({ data: { items: [QUEUE_TICKET], total: 1 } });
      }
      return Promise.resolve({ data: { items: [RECENT_TICKET], total: 1 } });
    });
    render(
      <MemoryRouter>
        <Overview />
      </MemoryRouter>
    );

    expect(await screen.findByText("Escalated to admin (1)")).toBeInTheDocument();
    expect(await screen.findByText("Manager approval needed")).toBeInTheDocument();
  });

  it("shows an error when the API fails", async () => {
    api.get.mockRejectedValue(new Error("API offline"));
    render(
      <MemoryRouter>
        <Overview />
      </MemoryRouter>
    );
    expect(await screen.findByText("API offline")).toBeInTheDocument();
  });
});
