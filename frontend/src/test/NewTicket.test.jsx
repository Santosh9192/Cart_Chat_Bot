import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import NewTicket from "../pages/NewTicket.jsx";
import api from "../api.js";

vi.mock("../api.js", () => ({
  default: { get: vi.fn(), post: vi.fn() },
  errorMessage: (error) => error.message || "Request failed.",
}));

const RESULT = {
  id: 5,
  category: "returns",
  category_confidence: 0.91,
  priority: "high",
  priority_confidence: 0.77,
  reply: "Refunds are processed within 5 to 7 business days.",
  status: "needs_human",
  top_similarity: 0.54,
  llm: "Ollama (qwen2.5:3b)",
  escalation_reasons: ["reply is vague or not specific"],
  sources: [
    {
      title: "Returns and Refunds Policy",
      section: "Refund timelines",
      citation: "Returns and Refunds Policy - Refund timelines",
      similarity: 0.54,
      text: "Refund timelines: 5 to 7 business days after approval.",
    },
  ],
};

async function fillAndSubmit() {
  const user = userEvent.setup();
  await user.type(screen.getByPlaceholderText("For example: Refund not received"), "Refund not received");
  await user.type(screen.getByPlaceholderText("Describe the customer's problem..."), "My refund is missing.");
  await user.click(screen.getByRole("button", { name: /Submit ticket/i }));
}

describe("NewTicket page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("submits the ticket and shows the draft reply, guard reasons, and sources", async () => {
    api.post.mockResolvedValue({ data: RESULT });
    render(<NewTicket />);

    await fillAndSubmit();

    expect(api.post).toHaveBeenCalledWith("/tickets", {
      subject: "Refund not received",
      body: "My refund is missing.",
      channel: "web",
      customer_name: null,
      customer_email: null,
    });
    expect(await screen.findByText("returns (91%)")).toBeInTheDocument();
    expect(screen.getByText("high (77%)")).toBeInTheDocument();
    expect(screen.getByText("Refunds are processed within 5 to 7 business days.")).toBeInTheDocument();
    expect(screen.getByText("reply is vague or not specific")).toBeInTheDocument();
    expect(screen.getByText("Returns and Refunds Policy - Refund timelines")).toBeInTheDocument();
    expect(screen.getByText("Needs human")).toBeInTheDocument();
  });

  it("shows an error when the API fails", async () => {
    api.post.mockRejectedValue(new Error("Backend down"));
    render(<NewTicket />);

    await fillAndSubmit();

    expect(await screen.findByText("Backend down")).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByText("Draft reply")).not.toBeInTheDocument());
  });

  it("sends the optional customer details and channel", async () => {
    api.post.mockResolvedValue({ data: RESULT });
    const user = userEvent.setup();
    render(<NewTicket />);

    await user.type(screen.getByPlaceholderText("For example: Asha Rao"), "Asha Rao");
    await user.type(screen.getByPlaceholderText("customer@example.com"), "asha@example.com");
    await user.selectOptions(screen.getByRole("combobox"), "email");
    await fillAndSubmit();

    expect(api.post).toHaveBeenCalledWith("/tickets", {
      subject: "Refund not received",
      body: "My refund is missing.",
      channel: "email",
      customer_name: "Asha Rao",
      customer_email: "asha@example.com",
    });
  });
});
