import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Orders from "../pages/Orders.jsx";
import Documents from "../pages/Documents.jsx";
import Audit from "../pages/Audit.jsx";
import api from "../api.js";

vi.mock("../api.js", () => ({
  default: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
  errorMessage: (error) => error.message || "Request failed.",
}));

const ORDER = {
  order_id: "BC-1001",
  customer_name: "Asha Rao",
  customer_email: "asha.rao@example.com",
  status: "delivered",
  items: "Wireless Mouse x1",
  total: 34.97,
  placed_at: "2026-12-01",
  shipped_at: "2026-12-02",
  delivered_at: "2026-12-05",
};

const SECOND_ORDER = {
  order_id: "BC-1002",
  customer_name: "Liam Chen",
  customer_email: "liam.chen@example.com",
  status: "shipped",
  items: "Bluetooth Headphones x1",
  total: 59.99,
  placed_at: "2026-12-10",
  shipped_at: "2026-12-11",
  delivered_at: null,
};

const DOC = { name: "returns policy.md", type: "md", size: 2048, chunks: 12, modified_at: "2026-12-18T09:00:00+00:00" };

describe("Orders admin page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.get.mockResolvedValue({ data: { items: [ORDER, SECOND_ORDER], total: 2 } });
  });

  it("lists order records and filters them by search", async () => {
    const user = userEvent.setup();
    render(<Orders />);
    expect(await screen.findByText("Saved orders (2)")).toBeInTheDocument();
    expect(screen.getByText("BC-1001")).toBeInTheDocument();
    expect(screen.getByText("BC-1002")).toBeInTheDocument();

    await user.type(screen.getByLabelText("Search orders"), "liam");
    expect(screen.queryByText("BC-1001")).not.toBeInTheDocument();
    expect(screen.getByText("BC-1002")).toBeInTheDocument();
    expect(screen.getByText("Saved orders (2, shown 1)")).toBeInTheDocument();
  });

  it("uploads a CSV file in replace mode by default", async () => {
    const user = userEvent.setup();
    api.post.mockResolvedValue({ data: { filename: "orders.csv", imported: 2, total: 2, mode: "replace" } });
    const { container } = render(<Orders />);
    await screen.findByText("BC-1001");

    const input = container.querySelector('input[type="file"]');
    const file = new File(["order_id,customer_email\nBC-1,a@b.com\n"], "orders.csv", { type: "text/csv" });
    fireEvent.change(input, { target: { files: [file] } });
    await user.click(screen.getByRole("button", { name: /Upload CSV/i }));

    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/admin/orders/upload", expect.any(FormData)));
    expect(await screen.findByText(/Replaced the list with 2 orders. Total orders: 2./i)).toBeInTheDocument();
    const sent = api.post.mock.calls[0][1];
    expect(sent.get("file").name).toBe("orders.csv");
    expect(sent.get("mode")).toBe("replace");
  });

  it("sends merge mode when add and update is selected", async () => {
    const user = userEvent.setup();
    api.post.mockResolvedValue({ data: { filename: "orders.csv", imported: 1, total: 3, mode: "merge" } });
    const { container } = render(<Orders />);
    await screen.findByText("BC-1001");

    await user.click(screen.getByLabelText(/Add and update orders/i));
    const input = container.querySelector('input[type="file"]');
    const file = new File(["order_id,customer_email\nBC-3,c@d.com\n"], "orders.csv", { type: "text/csv" });
    fireEvent.change(input, { target: { files: [file] } });
    await user.click(screen.getByRole("button", { name: /Upload CSV/i }));

    await waitFor(() => expect(api.post).toHaveBeenCalled());
    expect(api.post.mock.calls[0][1].get("mode")).toBe("merge");
    expect(await screen.findByText(/Added or updated 1 orders. Total orders: 3./i)).toBeInTheDocument();
  });

  it("deletes one order after confirm", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "confirm").mockReturnValue(true);
    api.delete.mockResolvedValue({ data: { deleted: "BC-1001", total: 1 } });
    render(<Orders />);
    await screen.findByText("BC-1001");

    await user.click(screen.getByRole("button", { name: "Delete order BC-1001" }));
    await waitFor(() => expect(api.delete).toHaveBeenCalledWith("/admin/orders/BC-1001"));
    expect(await screen.findByText(/Order BC-1001 deleted. Total orders: 1./i)).toBeInTheDocument();
  });

  it("does not delete when confirm is cancelled", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "confirm").mockReturnValue(false);
    render(<Orders />);
    await screen.findByText("BC-1001");
    await user.click(screen.getByRole("button", { name: "Delete order BC-1001" }));
    expect(api.delete).not.toHaveBeenCalled();
  });

  it("shows an error when no file is chosen or the API fails", async () => {
    const user = userEvent.setup();
    api.get.mockRejectedValue(new Error("Admin only"));
    render(<Orders />);
    expect(await screen.findByText("Admin only")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Upload CSV/i }));
    expect(await screen.findByText("Choose a CSV file first.")).toBeInTheDocument();
  });
});

describe("Documents admin page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.get.mockResolvedValue({ data: { items: [DOC], total: 1, indexed_chunks: 42 } });
  });

  it("lists policy documents with chunks and the index size", async () => {
    render(<Documents />);
    expect(await screen.findByText("Saved documents (1)")).toBeInTheDocument();
    expect(screen.getByText("returns policy.md")).toBeInTheDocument();
    expect(screen.getByText("12 chunks")).toBeInTheDocument();
    expect(screen.getByText("2.0 KB")).toBeInTheDocument();
    expect(screen.getByText("Search index: 42 chunks")).toBeInTheDocument();
  });

  it("uploads documents and reports the rebuilt index", async () => {
    const user = userEvent.setup();
    api.post.mockResolvedValue({ data: { uploaded: ["shipping.md"], chunks: 55 } });
    const { container } = render(<Documents />);
    await screen.findByText("returns policy.md");

    const input = container.querySelector('input[type="file"]');
    const file = new File(["# Shipping\n## Dispatch\nSame day."], "shipping.md", { type: "text/markdown" });
    fireEvent.change(input, { target: { files: [file] } });
    await user.click(screen.getByRole("button", { name: /Upload and rebuild index/i }));

    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/admin/docs/upload", expect.any(FormData)));
    expect(await screen.findByText(/Search index rebuilt with 55 chunks./i)).toBeInTheDocument();
    const sent = api.post.mock.calls[0][1];
    expect(sent.get("files").name).toBe("shipping.md");
  });

  it("rebuilds the index from the saved documents", async () => {
    const user = userEvent.setup();
    api.post.mockResolvedValue({ data: { chunks: 42, total: 1 } });
    render(<Documents />);
    await screen.findByText("returns policy.md");

    await user.click(screen.getByRole("button", { name: "Rebuild index" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/admin/docs/reindex"));
    expect(await screen.findByText(/rebuilt with 42 chunks from 1 documents./i)).toBeInTheDocument();
  });

  it("deletes a document and encodes the file name", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "confirm").mockReturnValue(true);
    api.delete.mockResolvedValue({ data: { deleted: "returns policy.md", chunks: 30 } });
    render(<Documents />);
    await screen.findByText("returns policy.md");

    await user.click(screen.getByRole("button", { name: "Delete returns policy.md" }));
    await waitFor(() => expect(api.delete).toHaveBeenCalledWith("/admin/docs/returns%20policy.md"));
    expect(await screen.findByText(/Deleted returns policy.md. Search index rebuilt with 30 chunks./i)).toBeInTheDocument();
  });

  it("shows an error when no document is chosen", async () => {
    const user = userEvent.setup();
    render(<Documents />);
    await screen.findByText("returns policy.md");
    await user.click(screen.getByRole("button", { name: /Upload and rebuild index/i }));
    expect(await screen.findByText("Choose one or more .md or .pdf files first.")).toBeInTheDocument();
  });
});

describe("Audit page", () => {
  it("shows audit entries", async () => {
    api.get.mockResolvedValue({
      data: [
        {
          id: 1,
          created_at: "2026-12-18T10:00:00+00:00",
          user_email: "admin@brightcart.local",
          action: "ticket.approved",
          ticket_id: 5,
          detail: "email_sent=False",
        },
      ],
    });
    render(<Audit />);
    expect(await screen.findByText("ticket.approved")).toBeInTheDocument();
    expect(screen.getByText("#5")).toBeInTheDocument();
    expect(screen.getByText("admin@brightcart.local")).toBeInTheDocument();
    expect(api.get).toHaveBeenCalledWith("/audit", { params: { limit: 100 } });
  });

  it("shows an error when the API fails", async () => {
    api.get.mockRejectedValue(new Error("Admin only"));
    render(<Audit />);
    expect(await screen.findByText("Admin only")).toBeInTheDocument();
  });
});
