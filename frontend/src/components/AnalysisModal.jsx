import { Loader2, Sparkles } from "lucide-react";
import { safeUrl } from "../services/safeUrl.js";
import Modal from "./Modal.jsx";
import { btnPrimary } from "./ui.js";

const yesNo = (v) => (v ? "Yes" : "No");

function Fact({ label, children }) {
  return (
    <div className="flex justify-between gap-4 py-1.5 text-sm">
      <dt className="text-muted">{label}</dt>
      <dd className="min-w-0 break-words text-right">{children}</dd>
    </div>
  );
}

export default function AnalysisModal({ lead, aiReady, busy, onAnalyze, onClose }) {
  const s = lead.website_signals;
  const analyzed = lead.ai_score !== null && lead.ai_score !== undefined;

  return (
    <Modal title={`Website analysis: ${lead.name}`} onClose={onClose}>
      {!analyzed ? (
        <p className="text-sm text-muted">
          This lead has not been analyzed yet. The analysis reads the lead's public website and asks an AI to summarize it and estimate lead quality.
        </p>
      ) : (
        <div className="space-y-5">
          <div className="flex items-start gap-2 rounded-lg border border-sky-500/30 bg-sky-500/5 p-3 text-xs text-sky-200">
            <Sparkles size={14} className="mt-0.5 shrink-0" />
            <p>AI-generated estimate based on the lead's website. It can be wrong, so check anything important yourself.</p>
          </div>

          <div>
            <p className="text-xs text-muted">AI quality estimate</p>
            <p className="text-3xl font-semibold">{lead.ai_score}<span className="text-base text-muted"> / 100</span></p>
          </div>

          <section>
            <h3 className="text-sm font-medium">Summary (AI-generated)</h3>
            <p className="mt-1 text-sm">{lead.ai_summary}</p>
            {lead.ai_category && <p className="mt-2 text-xs text-muted">Suggested category: {lead.ai_category}</p>}
            {lead.ai_services?.length > 0 && (
              <ul className="mt-2 flex flex-wrap gap-1.5">
                {lead.ai_services.map((x) => <li key={x} className="rounded-full bg-edge px-2 py-0.5 text-xs">{x}</li>)}
              </ul>
            )}
          </section>

          <section>
            <h3 className="text-sm font-medium">Why this score (AI-generated)</h3>
            <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">
              {lead.ai_reasons?.map((r, i) => <li key={i}>{r}</li>)}
            </ul>
          </section>

          {s && (
            <section>
              <h3 className="text-sm font-medium">Found on the website (read directly, not AI)</h3>
              <dl className="mt-1 divide-y divide-edge">
                <Fact label="Secure (HTTPS)">{yesNo(s.https)}</Fact>
                <Fact label="Page title">{s.title ?? "-"}</Fact>
                <Fact label="Email">{s.emails?.length ? s.emails.join(", ") : "-"}</Fact>
                <Fact label="Phone">{s.phones?.length ? s.phones.join(", ") : "-"}</Fact>
                <Fact label="Contact form">{yesNo(s.has_contact_form)}</Fact>
                <Fact label="Mobile-ready tag">{yesNo(s.mobile_friendly_meta)}</Fact>
                <Fact label="Social links">
                  {Object.entries(s.social ?? {}).length
                    ? Object.entries(s.social).map(([name, url]) => {
                        const href = safeUrl(url);
                        return href ? (
                          <a key={name} href={href} target="_blank" rel="noopener noreferrer" className="ml-2 text-accent hover:underline">{name}</a>
                        ) : null;
                      })
                    : "-"}
                </Fact>
              </dl>
            </section>
          )}

          <p className="text-xs text-muted">
            Analyzed {new Date(lead.analyzed_at).toLocaleString()} with {lead.ai_model}.
          </p>
        </div>
      )}

      <div className="mt-5 flex items-center justify-between gap-3">
        {!aiReady && <p className="text-xs text-amber-300">AI is not set up. Add GROQ_API_KEY to backend/.env.</p>}
        <button className={`${btnPrimary} ml-auto`} disabled={busy || !aiReady || !lead.website} onClick={() => onAnalyze(lead)}>
          {busy ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}
          {analyzed ? "Analyze again" : "Analyze website"}
        </button>
      </div>
    </Modal>
  );
}
