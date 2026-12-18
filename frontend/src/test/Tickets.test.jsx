import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Tickets from "../pages/Tickets.jsx";
import api from "../api.js";

vi.mock("../api.js", () => ({
  default: { get: vi.fn(), post: vi.fn() },
  errorMessage: (error) => error.message || "Request failed.",
}));

const TICKET = {
  id: 3,
  subject: "Late order",
  body: "My parcel is late.",
  category: "shipping",
  category_confidence: 0.9,
  priority: "high",
  priority_confidence: 0.8,
  reply: "Original draft",
  edited_reply: null,
  status: "needs_human",
  sources: [
    {
      title: "Shipping Information",
      section: "Delayed delivery",
      citation: "Shipping Information - Delayed delivery",
      similarity: 0.6,
      text: "If an order is more than 3 business days late, contact support.",
    },
  ],
  escalation_reasons: ["low retrieval similarity (0.2)"],
  top_similarity: 0.2,
  category_probabilities: { shipping: 0.9 },
};

function mockLoad(updated = TICKET, total = 1) {
  api.get.mockImplementation((url) => {
    if (url === "/tickets") {
      return Promise.resolve({ data: { items: [updated], total, limit: 20, offset: 0 } });
    }
    if (url === "/stats") return Promise.resolve({ data: { total: 1, auto_reply_rate: 0.5 } });
    if (url === `/tickets/${updated.id}`) return Promise.resolve({ data: updated });
    return Promise.reject(new Error(`Unexpected GET ${url}`));
  });
}

describe("Tickets page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockLoad();
  });

  it("shows the ticket list and stats", async () => {
    render(<Tickets />);
    expect(await screen.findByText("Late order")).toBeInTheDocument();
    expect(screen.getByText("Total: 1")).toBeInTheDocument();
    expect(screen.getByText("Auto reply rate: 50.0%")).toBeInTheDocument();
  });

  it("selects a ticket, edits the reply, and approves it", async () => {
    const user = userEvent.setup();
    render(<Tickets />);

    await user.click(await screen.findByText("Late order"));
    const textarea = screen.getByLabelText(/Reply to customer/i);
    expect(textarea).toHaveValue("Original draft");
    expect(screen.getByText("low retrieval similarity (0.2)")).toBeInTheDocument();

    await user.clear(textarea);
    await user.type(textarea, "Edited reply");
    mockLoad({ ...TICKET, status: "approved", edited_reply: "Edited reply" });
    api.post.mockResolvedValue({ data: { ...TICKET, status: "approved" } });
    await user.click(screen.getByRole("button", { name: /Approve reply/i }));

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/tickets/3/approve", { edited_reply: "Edited reply" })
    );
    expect(await screen.findByText("Reply approved.")).toBeInTheDocument();
    expect(screen.getAllByText("Approved").length).toBeGreaterThan(0);
  });

  it("approves without an edit payload when the reply is unchanged", async () => {
    const user = userEvent.setup();
    render(<Tickets />);

    await user.click(await screen.findByText("Late order"));
    api.post.mockResolvedValue({ data: { ...TICKET, status: "approved" } });
    await user.click(screen.getByRole("button", { name: /Approve reply/i }));

    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/tickets/3/approve", {}));
  });

  it("escalates the selected ticket", async () => {
    const user = userEvent.setup();
    mockLoad({ ...TICKET, status: "auto_replied" });
    render(<Tickets />);

    await user.click(await screen.findByText("Late order"));
    api.post.mockResolvedValue({ data: TICKET });
    await user.click(screen.getByRole("button", { name: /Escalate to human/i }));

    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/tickets/3/escalate"));
    expect(await screen.findByText("Ticket sent to a human agent.")).toBeInTheDocument();
  });

  it("searches tickets and clears the search", async () => {
    const user = userEvent.setup();
    render(<Tickets />);
    await screen.findByText("Late order");

    await user.type(screen.getByLabelText("Search tickets"), "refund");
    await user.click(screen.getByRole("button", { name: "Search" }));

    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith("/tickets", {
        params: { limit: 20, offset: 0, q: "refund" },
      })
    );

    await user.click(screen.getByRole("button", { name: "Clear" }));
    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith("/tickets", {
        params: { limit: 20, offset: 0 },
      })
    );
  });

  it("shows paging controls when there are more tickets than one page", async () => {
    const user = userEvent.setup();
    mockLoad(TICKET, 45);
    render(<Tickets />);
    await screen.findByText("Late order");

    expect(screen.getByText("45 tickets")).toBeInTheDocument();
    expect(screen.getByText("1-20 of 45")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Next/i }));

    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith("/tickets", {
        params: { limit: 20, offset: 20 },
      })
    );
  });

  it("shows who reviewed the ticket", async () => {
    const user = userEvent.setup();
    mockLoad({
      ...TICKET,
      status: "approved",
      reviewed_by: "admin@brightcart.local",
      reviewed_at: "2026-12-17T10:30:00+00:00",
    });
    render(<Tickets />);

    await user.click(await screen.findByText("Late order"));
    expect(screen.getByText(/reviewed by admin@brightcart.local/i)).toBeInTheDocument();
  });

  it("corrects the model prediction", async () => {
    const user = userEvent.setup();
    render(<Tickets />);
    await user.click(await screen.findByText("Late order"));

    expect(screen.getByText(/Predicted: shipping \/ high/)).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText(/Correct category/i), "billing");
    await user.selectOptions(screen.getByLabelText(/Correct priority/i), "urgent");
    api.post.mockResolvedValue({
      data: { ...TICKET, category: "billing", priority: "urgent", corrected_category: "billing", corrected_priority: "urgent" },
    });
    mockLoad({ ...TICKET, category: "billing", priority: "urgent", corrected_category: "billing", corrected_priority: "urgent" });
    await user.click(screen.getByRole("button", { name: /Save correction/i }));

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/tickets/3/correct", {
        category: "billing",
        priority: "urgent",
      })
    );
    expect(await screen.findByText(/Correction saved/i)).toBeInTheDocument();
  });

  it("assigns the ticket to the current user and unassigns it", async () => {
    const user = userEvent.setup();
    render(<Tickets />);
    await user.click(await screen.findByText("Late order"));

    api.post.mockResolvedValue({ data: { ...TICKET, assigned_to: "admin@brightcart.local" } });
    mockLoad({ ...TICKET, assigned_to: "admin@brightcart.local" });
    await user.click(screen.getByRole("button", { name: /Assign to me/i }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/tickets/3/assign", {}));
    expect(await screen.findByText(/Assigned to: admin@brightcart.local/i)).toBeInTheDocument();

    api.post.mockResolvedValue({ data: { ...TICKET, assigned_to: null } });
    mockLoad({ ...TICKET, assigned_to: null });
    await user.click(screen.getByRole("button", { name: /Unassign/i }));
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/tickets/3/assign", { unassign: true })
    );
  });

  it("closes the selected ticket", async () => {
    const user = userEvent.setup();
    render(<Tickets />);
    await user.click(await screen.findByText("Late order"));

    api.post.mockResolvedValue({ data: { ...TICKET, status: "closed" } });
    mockLoad({ ...TICKET, status: "closed" });
    await user.click(screen.getByRole("button", { name: /Close ticket/i }));

    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/tickets/3/close", {}));
    expect(await screen.findByText("Ticket closed.")).toBeInTheDocument();
  });

  it("shows verified order facts and generates a draft on demand", async () => {
    const user = userEvent.setup();
    const undrafted = {
      ...TICKET,
      reply: null,
      order_id: "BC-1001",
      order_verified: true,
      order: { order_id: "BC-1001", status: "delivered", items: "Wireless Mouse x1", placed_at: "2026-12-01" },
    };
    mockLoad(undrafted);
    render(<Tickets />);

    await user.click(await screen.findByText("Late order"));
    expect(screen.getByText(/Order #BC-1001 verified: delivered/i)).toBeInTheDocument();
    expect(screen.getByText(/Wireless Mouse x1/i)).toBeInTheDocument();

    api.post.mockResolvedValue({ data: { ...undrafted, reply: "Your order was delivered." } });
    mockLoad({ ...undrafted, reply: "Your order was delivered." });
    await user.click(screen.getByRole("button", { name: /Generate AI draft/i }));

    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/tickets/3/draft", {}));
    expect(await screen.findByText(/Draft ready/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Reply to customer/i)).toHaveValue("Your order was delivered.");
  });

  it("escalates the selected ticket to the admin queue", async () => {
    const user = userEvent.setup();
    mockLoad();
    render(<Tickets />);

    await user.click(await screen.findByText("Late order"));
    api.post.mockResolvedValue({ data: { ...TICKET, escalated_to_admin: true } });
    mockLoad({ ...TICKET, escalated_to_admin: true });
    await user.click(screen.getByRole("button", { name: /Escalate to admin/i }));

    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/tickets/3/escalate-admin", {}));
    expect(await screen.findByText("Ticket escalated to the admin queue.")).toBeInTheDocument();
    expect(screen.getByText(/An admin must handle this ticket/i)).toBeInTheDocument();
  });

  it("warns when the order number does not match the email", async () => {
    const user = userEvent.setup();
    mockLoad({ ...TICKET, order_id: "BC-1001", order_verified: false, order: null });
    render(<Tickets />);

    await user.click(await screen.findByText("Late order"));
    expect(screen.getByText(/Order #BC-1001 not verified/i)).toBeInTheDocument();
  });
});
