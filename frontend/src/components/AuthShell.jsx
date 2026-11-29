import { MapPin } from "lucide-react";
import { card } from "./ui.js";

export default function AuthShell({ title, subtitle, children }) {
  return (
    <div className="flex min-h-screen items-center justify-center p-5">
      <div className="w-full max-w-sm">
        <div className="mb-6 flex items-center justify-center gap-2">
          <div className="rounded-lg bg-accent p-1.5 text-navy"><MapPin size={18} /></div>
          <span className="font-semibold">MapLead AI</span>
        </div>
        <div className={`${card} p-6`}>
          <h1 className="text-xl font-semibold">{title}</h1>
          {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
          <div className="mt-5">{children}</div>
        </div>
      </div>
    </div>
  );
}
