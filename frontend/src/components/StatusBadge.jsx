const STYLES = {
  new: "bg-sky-500/15 text-sky-300",
  contacted: "bg-amber-500/15 text-amber-300",
  qualified: "bg-emerald-500/15 text-emerald-300",
  rejected: "bg-red-500/15 text-red-300",
  completed: "bg-emerald-500/15 text-emerald-300",
  running: "bg-amber-500/15 text-amber-300",
  failed: "bg-red-500/15 text-red-300",
};

export default function StatusBadge({ status }) {
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs ${STYLES[status] ?? "bg-edge text-muted"}`}>{status}</span>
  );
}
