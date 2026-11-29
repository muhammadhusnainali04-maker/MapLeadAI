import { CheckCircle2, XCircle } from "lucide-react";

export default function StatusCard({ icon: Icon, title, status }) {
  const { state, detail } = status;
  return (
    <div className="rounded-xl border border-edge bg-card p-5" aria-live="polite">
      <div className="flex items-center gap-3">
        <div className="rounded-lg bg-navy p-2 text-accent">
          <Icon size={20} />
        </div>
        <h2 className="font-medium">{title}</h2>
      </div>

      {state === "loading" ? (
        <div className="mt-4 space-y-2" aria-label="Checking">
          <div className="h-4 w-24 animate-pulse rounded bg-edge" />
          <div className="h-3 w-48 animate-pulse rounded bg-edge" />
        </div>
      ) : (
        <div className="mt-4">
          <p
            className={`flex items-center gap-2 text-sm font-medium ${
              state === "ok" ? "text-emerald-400" : "text-red-400"
            }`}
          >
            {state === "ok" ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
            {state === "ok" ? "Connected" : "Not connected"}
          </p>
          <p className="mt-1 text-sm text-muted">{detail}</p>
        </div>
      )}
    </div>
  );
}
