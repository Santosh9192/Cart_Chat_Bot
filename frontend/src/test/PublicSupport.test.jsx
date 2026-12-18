import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import PublicSupport from "../pages/PublicSupport.jsx";
import api from "../api.js";

vi.mock("../api.js", () => ({
  default: { post: vi.fn() },
  errorMessage: (error) => error.response?.data?.detail || error.message || "Request failed.",
}));

function renderPage() {
  return render(
    <MemoryRouter>
      <PublicSupport />
    </MemoryRouter>
  );
}

describe("Public support form", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("sends the ticket with customer email and order number", async () => {
    api.post.mockResolvedValue({ data: { id: 7, status: "received", order_verified: true } });
    const user = userEvent.setup();
    renderPage();

    await user.type(screen.getByPlaceholderText("you@example.com"), "asha@example.com");
    await user.type(screen.getByPlaceholderText("For example: BC-1001"), "BC-1001");
    await user.type(screen.getByPlaceholderText("For example: Refund not received"), "Late order");
    await user.type(screen.getByPlaceholderText("Describe your problem..."), "My parcel is late.");
    await user.click(screen.getByRole("button", { name: /Send message/i }));

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/public/tickets", {
        subject: "Late order",
        body: "My parcel is late.",
        customer_name: null,
        customer_email: "asha@example.com",
        order_id: "BC-1001",
        website: "",
      })
    );
    expect(await screen.findByText(/ticket number is #7/i)).toBeInTheDocument();
    expect(screen.getByText(/Your order is verified/i)).toBeInTheDocument();
  });

  it("says when the order could not be verified", async () => {
    api.post.mockResolvedValue({ data: { id: 8, status: "received", order_verified: false } });
    const user = userEvent.setup();
    renderPage();

    await user.type(screen.getByPlaceholderText("you@example.com"), "asha@example.com");
    await user.type(screen.getByPlaceholderText("For example: BC-1001"), "BC-9999");
    await user.type(screen.getByPlaceholderText("For example: Refund not received"), "Question");
    await user.type(screen.getByPlaceholderText("Describe your problem..."), "Please help me.");
    await user.click(screen.getByRole("button", { name: /Send message/i }));

    expect(await screen.findByText(/could not match it with this email/i)).toBeInTheDocument();
  });

  it("shows the server error", async () => {
    api.post.mockRejectedValue({ response: { status: 429, data: { detail: "Too many tickets." } } });
    const user = userEvent.setup();
    renderPage();

    await user.type(screen.getByPlaceholderText("you@example.com"), "asha@example.com");
    await user.type(screen.getByPlaceholderText("For example: Refund not received"), "Question");
    await user.type(screen.getByPlaceholderText("Describe your problem..."), "Please help me.");
    await user.click(screen.getByRole("button", { name: /Send message/i }));

    expect(await screen.findByText("Too many tickets.")).toBeInTheDocument();
  });
});
