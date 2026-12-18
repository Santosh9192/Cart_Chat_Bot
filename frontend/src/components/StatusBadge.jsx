const STYLES = {
  processing: "bg-indigo-100 text-indigo-800",
  auto_replied: "bg-emerald-100 text-emerald-800",
  needs_human: "bg-amber-100 text-amber-800",
  approved: "bg-sky-100 text-sky-800",
  closed: "bg-slate-200 text-slate-700",
};

const LABELS = {
  processing: "Processing",
  auto_replied: "Auto replied",
  needs_human: "Needs human",
  approved: "Approved",
  closed: "Closed",
};

export default function StatusBadge({ status }) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
        STYLES[status] || "bg-slate-100 text-slate-700"
      }`}
    >
      {LABELS[status] || status}
    </span>
  );
}
