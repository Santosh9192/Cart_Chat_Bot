import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AskDocs from "../pages/AskDocs.jsx";
import api from "../api.js";

vi.mock("../api.js", () => ({
  default: { get: vi.fn(), post: vi.fn() },
  errorMessage: (error) => error.message || "Request failed.",
}));

describe("AskDocs page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("asks the policy documents and shows the answer and sources", async () => {
    api.post.mockResolvedValue({
      data: {
        question: "How long does standard delivery take?",
        answer: "Standard delivery takes 3 to 5 business days.",
        top_similarity: 0.7,
        sources: [
          {
            title: "Shipping Information",
            section: "Delivery times",
            citation: "Shipping Information - Delivery times",
            similarity: 0.7,
            text: "Standard delivery takes 3 to 5 business days after dispatch.",
          },
        ],
      },
    });
    const user = userEvent.setup();
    render(<AskDocs />);

    await user.type(screen.getByPlaceholderText("For example: How long does a refund take?"), "How long does standard delivery take?");
    await user.click(screen.getByRole("button", { name: /^Ask$/i }));

    expect(api.post).toHaveBeenCalledWith("/ask", { question: "How long does standard delivery take?" });
    expect(await screen.findByText("Standard delivery takes 3 to 5 business days.")).toBeInTheDocument();
    expect(screen.getByText("Shipping Information - Delivery times")).toBeInTheDocument();
    expect(screen.getByText("Top similarity: 0.7")).toBeInTheDocument();
  });

  it("shows the error message when the API returns 503", async () => {
    api.post.mockRejectedValue(new Error("Cannot reach Ollama at http://localhost:11434"));
    const user = userEvent.setup();
    render(<AskDocs />);

    await user.type(screen.getByPlaceholderText("For example: How long does a refund take?"), "Refund time?");
    await user.click(screen.getByRole("button", { name: /^Ask$/i }));

    expect(await screen.findByText("Cannot reach Ollama at http://localhost:11434")).toBeInTheDocument();
  });
});
