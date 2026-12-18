import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import StatusBadge from "../components/StatusBadge.jsx";
import SourceList from "../components/SourceList.jsx";

describe("StatusBadge", () => {
  it("shows a readable label for each known status", () => {
    const { rerender } = render(<StatusBadge status="auto_replied" />);
    expect(screen.getByText("Auto replied")).toBeInTheDocument();
    rerender(<StatusBadge status="needs_human" />);
    expect(screen.getByText("Needs human")).toBeInTheDocument();
    rerender(<StatusBadge status="approved" />);
    expect(screen.getByText("Approved")).toBeInTheDocument();
    rerender(<StatusBadge status="processing" />);
    expect(screen.getByText("Processing")).toBeInTheDocument();
  });

  it("shows Closed and falls back to the raw status for unknown values", () => {
    const { rerender } = render(<StatusBadge status="closed" />);
    expect(screen.getByText("Closed")).toBeInTheDocument();
    rerender(<StatusBadge status="pending" />);
    expect(screen.getByText("pending")).toBeInTheDocument();
  });
});

describe("SourceList", () => {
  it("shows an empty message when there are no sources", () => {
    render(<SourceList sources={[]} />);
    expect(screen.getByText("No policy chunks retrieved.")).toBeInTheDocument();
  });

  it("shows citation, match percent, and text for each source", () => {
    render(
      <SourceList
        sources={[
          {
            title: "Shipping Information",
            section: "Delivery times",
            citation: "Shipping Information - Delivery times",
            similarity: 0.812,
            text: "Standard delivery takes 3 to 5 business days.",
          },
        ]}
      />
    );
    expect(screen.getByText("Shipping Information - Delivery times")).toBeInTheDocument();
    expect(screen.getByText("81% match")).toBeInTheDocument();
    expect(screen.getByText("Standard delivery takes 3 to 5 business days.")).toBeInTheDocument();
  });
});
