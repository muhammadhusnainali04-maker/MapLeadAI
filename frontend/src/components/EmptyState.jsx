import { Inbox } from "lucide-react";

export default function EmptyState({ title, text, children }) {
  return (
    <div className="flex flex-col items-center rounded-xl border border-dashed border-edge px-6 py-12 text-center">
      <Inbox size={28} className="text-muted" />
      <h3 className="mt-3 font-medium">{title}</h3>
      {text && <p className="mt-1 max-w-md text-sm text-muted">{text}</p>}
      {children && <div className="mt-4">{children}</div>}
    </div>
  );
}
