import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Analytics from "../pages/Analytics.jsx";
import api from "../api.js";

vi.mock("../api.js", () => ({
  default: { get: vi.fn(), post: vi.fn() },
  errorMessage: (error) => error.message || "Request failed.",
}));

const DATA = {
  total: 2,
  auto_reply_rate: 0.5,
  approval_rate: 0.25,
  by_status: { auto_replied: 1, approved: 1 },
  by_category: { shipping: 1, returns: 1 },
  by_priority: { high: 2 },
  escalation_reasons: { "reply is vague or not specific": 1 },
  tickets_per_day: [
    { date: "2026-12-16", count: 0 },
    { date: "2026-12-17", count: 2 },
  ],
};

describe("Analytics page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows totals and breakdown bars", async () => {
    api.get.mockResolvedValue({ data: DATA });
    render(<Analytics />);

    expect(await screen.findByText("Tickets by category")).toBeInTheDocument();
    expect(api.get).toHaveBeenCalledWith("/analytics");
    expect(screen.getAllByText("2").length).toBeGreaterThan(0);
    expect(screen.getByText("50.0%")).toBeInTheDocument();
    expect(screen.getByText("25.0%")).toBeInTheDocument();
    expect(screen.getByText("shipping")).toBeInTheDocument();
    expect(screen.getByText("returns")).toBeInTheDocument();
    expect(screen.getByText("reply is vague or not specific")).toBeInTheDocument();
    expect(screen.getByText("2026-12-16")).toBeInTheDocument();
    expect(screen.getByText("2026-12-17")).toBeInTheDocument();
  });

  it("shows empty messages and errors", async () => {
    api.get.mockResolvedValue({
      data: { ...DATA, by_category: {}, escalation_reasons: {} },
    });
    const { unmount } = render(<Analytics />);
    expect(await screen.findByText("No data yet.")).toBeInTheDocument();
    expect(screen.getByText("No escalations yet.")).toBeInTheDocument();
    unmount();

    api.get.mockRejectedValue(new Error("API offline"));
    render(<Analytics />);
    expect(await screen.findByText("API offline")).toBeInTheDocument();
  });
});
