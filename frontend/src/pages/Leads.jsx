import { ArrowDown, ArrowUp, Download, Loader2, MessageSquare, ShieldCheck, Sparkles, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import AnalysisModal from "../components/AnalysisModal.jsx";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import Pagination from "../components/Pagination.jsx";
import TableSkeleton from "../components/TableSkeleton.jsx";
import { btn, btnPrimary, card, input, td, th } from "../components/ui.js";
import { useToast } from "../context/ToastContext.jsx";
import useFetch from "../hooks/useFetch.js";
import { errorMessage } from "../services/apiError.js";
import { downloadExport } from "../services/exportService.js";
import { addNote, analyzeLead, deleteLead, getLeads, getNotes, updateLead } from "../services/leadService.js";
import { getAIStatus } from "../services/providerService.js";
import { getPageSize } from "../services/preferences.js";
import { safeUrl } from "../services/safeUrl.js";

const STATUSES = ["new", "contacted", "qualified", "rejected"];

function NotesModal({ lead, onClose }) {
  const toast = useToast();
  const notes = useFetch(() => getNotes(lead.id), [lead.id]);
  const [body, setBody] = useState("");
  const [saving, setSaving] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (!body.trim()) return;
    setSaving(true);
    try {
      await addNote(lead.id, body);
      setBody("");
      notes.reload();
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal title={`Notes: ${lead.name}`} onClose={onClose}>
      <form onSubmit={submit}>
        <label htmlFor="note" className="sr-only">New note</label>
        <textarea id="note" rows={3} className={input} value={body} maxLength={2000} onChange={(e) => setBody(e.target.value)} placeholder="Write a note" />
        <button className={`${btnPrimary} mt-2`} disabled={saving || !body.trim()}>Add note</button>
      </form>
      <div className="mt-4 space-y-3">
        {notes.loading && !notes.data && <TableSkeleton rows={2} />}
        {notes.error && <ErrorState message={notes.error} onRetry={notes.reload} />}
        {notes.data?.length === 0 && <p className="text-sm text-muted">No notes yet.</p>}
        {notes.data?.map((n) => (
          <div key={n.id} className="rounded-lg border border-edge bg-navy p-3 text-sm">
            <p className="whitespace-pre-wrap">{n.body}</p>
            <p className="mt-1 text-xs text-muted">{new Date(n.created_at).toLocaleString()}</p>
          </div>
        ))}
      </div>
    </Modal>
  );
}

export default function Leads() {
  const toast = useToast();
  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [status, setStatus] = useState("");
  const [verified, setVerified] = useState("");
  const [minScore, setMinScore] = useState("");
  const [sort, setSort] = useState("created_at");
  const [order, setOrder] = useState("desc");
  const [page, setPage] = useState(1);
  const [pageSize] = useState(getPageSize);
  const [selected, setSelected] = useState([]);
  const [notesLead, setNotesLead] = useState(null);
  const [format, setFormat] = useState("csv");
  const [exporting, setExporting] = useState(false);
  const [analysisLead, setAnalysisLead] = useState(null);
  const [analyzingId, setAnalyzingId] = useState(null);
  const [bulk, setBulk] = useState(null);
  const ai = useFetch(getAIStatus);
  const aiReady = Boolean(ai.data?.configured);

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedQ(q.trim());
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [q]);

  const filters = useMemo(() => {
    const f = { sort, order };
    if (debouncedQ) f.q = debouncedQ;
    if (status) f.status = status;
    if (verified) f.verified = verified === "yes";
    if (minScore) f.min_score = Number(minScore);
    return f;
  }, [debouncedQ, status, verified, minScore, sort, order]);

  const leads = useFetch(() => getLeads({ ...filters, page, page_size: pageSize }), [JSON.stringify(filters), page, pageSize]);
  const items = leads.data?.items ?? [];
  const hasFilters = Boolean(debouncedQ || status || verified || minScore);

  const resetPage = (fn) => (v) => { fn(v); setPage(1); };
  const toggleSort = (field) => {
    if (sort === field) setOrder(order === "asc" ? "desc" : "asc");
    else { setSort(field); setOrder(field === "name" ? "asc" : "desc"); }
    setPage(1);
  };
  const toggleOne = (id) => setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  const allOnPage = items.length > 0 && items.every((l) => selected.includes(l.id));
  const togglePage = () =>
    setSelected((s) => (allOnPage ? s.filter((id) => !items.some((l) => l.id === id)) : [...new Set([...s, ...items.map((l) => l.id)])]));

  async function change(lead, body) {
    try {
      await updateLead(lead.id, body);
      leads.reload();
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  async function remove(lead) {
    if (!window.confirm(`Delete "${lead.name}"? This cannot be undone.`)) return;
    try {
      await deleteLead(lead.id);
      setSelected((s) => s.filter((id) => id !== lead.id));
      toast.success("Lead deleted.");
      leads.reload();
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  async function runAnalyze(lead) {
    setAnalyzingId(lead.id);
    try {
      const updated = await analyzeLead(lead.id);
      setAnalysisLead(updated);
      toast.success(`Analyzed ${lead.name}.`);
      leads.reload();
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setAnalyzingId(null);
    }
  }

  async function analyzeSelected() {
    if (selected.length > 10) return toast.error("Select up to 10 leads to analyze at once.");
    let done = 0;
    let failed = 0;
    let firstError = "";
    for (const id of selected) {
      setBulk({ done, total: selected.length });
      try {
        await analyzeLead(id);
        done += 1;
      } catch (err) {
        failed += 1;
        firstError ||= errorMessage(err);
      }
    }
    setBulk(null);
    leads.reload();
    if (failed) toast.error(`Analyzed ${done} of ${selected.length}. ${failed} failed: ${firstError}`);
    else toast.success(`Analyzed ${done} leads.`);
  }

  async function runExport(scope) {
    setExporting(true);
    try {
      const payload = scope === "selected" ? { format, scope, lead_ids: selected } : { format, scope, filters };
      const name = await downloadExport(payload);
      toast.success(`Exported ${name}`);
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setExporting(false);
    }
  }

  const SortHead = ({ field, children }) => (
    <th className={th} aria-sort={sort === field ? (order === "asc" ? "ascending" : "descending") : "none"}>
      <button className="inline-flex items-center gap-1 hover:text-ink" onClick={() => toggleSort(field)}>
        {children}
        {sort === field && (order === "asc" ? <ArrowUp size={12} /> : <ArrowDown size={12} />)}
      </button>
    </th>
  );

  return (
    <div className="max-w-6xl">
      <PageHeader title="My leads" subtitle="Review, organize and export the businesses you have collected." />

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <input aria-label="Search leads" className={`${input} sm:max-w-xs`} placeholder="Search name, category, address or phone" value={q} onChange={(e) => setQ(e.target.value)} />
        <select aria-label="Filter by status" className={`${input} sm:w-40`} value={status} onChange={(e) => resetPage(setStatus)(e.target.value)}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select aria-label="Filter by verification" className={`${input} sm:w-40`} value={verified} onChange={(e) => resetPage(setVerified)(e.target.value)}>
          <option value="">Verified or not</option>
          <option value="yes">Verified</option>
          <option value="no">Not verified</option>
        </select>
        <select aria-label="Filter by AI score" className={`${input} sm:w-40`} value={minScore} onChange={(e) => resetPage(setMinScore)(e.target.value)}>
          <option value="">Any AI score</option>
          <option value="40">AI score 40+</option>
          <option value="60">AI score 60+</option>
          <option value="80">AI score 80+</option>
        </select>
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <select aria-label="Export format" className={`${input} w-28`} value={format} onChange={(e) => setFormat(e.target.value)}>
            <option value="csv">CSV</option>
            <option value="xlsx">Excel</option>
          </select>
          <button className={btn} disabled={exporting || selected.length === 0} onClick={() => runExport("selected")}>
            <Download size={14} /> Export selected ({selected.length})
          </button>
          <button className={btn} disabled={bulk !== null || !aiReady || selected.length === 0} onClick={analyzeSelected}
            title={aiReady ? "Analyze up to 10 selected leads" : "Add GROQ_API_KEY to backend/.env"}>
            {bulk ? <Loader2 size={14} className="animate-spin" /> : <Sparkles size={14} />}
            {bulk ? `Analyzing ${bulk.done + 1} of ${bulk.total}` : `Analyze selected (${selected.length})`}
          </button>
          <button className={btn} disabled={exporting || !leads.data?.total} onClick={() => runExport("filtered")}>
            <Download size={14} /> Export filtered{leads.data ? ` (${leads.data.total})` : ""}
          </button>
        </div>
      </div>

      {selected.length > 0 && (
        <p className="mb-2 text-sm text-muted">
          {selected.length} selected.{" "}
          <button className="text-accent hover:underline" onClick={() => setSelected([])}>Clear selection</button>
        </p>
      )}

      <div className={card}>
        {leads.error ? (
          <div className="p-5"><ErrorState message={leads.error} onRetry={leads.reload} /></div>
        ) : leads.loading && !leads.data ? (
          <TableSkeleton />
        ) : items.length === 0 ? (
          <div className="p-5">
            {hasFilters ? (
              <EmptyState title="No leads match your filters" text="Try different words or clear the filters.">
                <button className={btn} onClick={() => { setQ(""); setStatus(""); setVerified(""); setMinScore(""); }}>Clear filters</button>
              </EmptyState>
            ) : (
              <EmptyState title="No leads yet" text="Run a search to collect businesses. Saved results appear here.">
                <Link to="/search" className={btnPrimary}>Start a search</Link>
              </EmptyState>
            )}
          </div>
        ) : (
          <>
            <div className={`overflow-x-auto ${leads.loading ? "opacity-60" : ""}`}>
              <table className="w-full min-w-[1040px]">
                <thead className="border-b border-edge">
                  <tr>
                    <th className={`${th} w-10`}>
                      <input type="checkbox" aria-label="Select all on this page" checked={allOnPage} onChange={togglePage} />
                    </th>
                    <SortHead field="name">Business</SortHead>
                    <th className={th}>Phone</th>
                    <th className={th}>Address</th>
                    <th className={th}>Links</th>
                    <SortHead field="rating">Rating</SortHead>
                    <SortHead field="ai_score">AI score</SortHead>
                    <SortHead field="status">Status</SortHead>
                    <th className={th}>Verified</th>
                    <th className={th}><span className="sr-only">Actions</span></th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((lead) => {
                    const site = safeUrl(lead.website);
                    const map = safeUrl(lead.maps_url);
                    return (
                      <tr key={lead.id} className="border-b border-edge last:border-0">
                        <td className={td}>
                          <input type="checkbox" aria-label={`Select ${lead.name}`} checked={selected.includes(lead.id)} onChange={() => toggleOne(lead.id)} />
                        </td>
                        <td className={td}>
                          <p className="font-medium">{lead.name}</p>
                          <p className="text-xs text-muted">{lead.category ?? "-"}</p>
                        </td>
                        <td className={td}>{lead.phone ?? "-"}</td>
                        <td className={`${td} max-w-[220px] truncate text-muted`} title={lead.address ?? ""}>{lead.address ?? "-"}</td>
                        <td className={`${td} space-x-3`}>
                          {site && <a href={site} target="_blank" rel="noopener noreferrer" className="text-accent hover:underline">Website</a>}
                          {map && <a href={map} target="_blank" rel="noopener noreferrer" className="text-accent hover:underline">Map</a>}
                          {!site && !map && "-"}
                        </td>
                        <td className={td}>{lead.rating ?? "-"}</td>
                        <td className={td}>
                          {lead.ai_score !== null ? (
                            <button className="rounded-full bg-sky-500/15 px-2 py-0.5 text-xs text-sky-300 hover:bg-sky-500/25" title="AI estimate. Click for details." aria-label={`AI score ${lead.ai_score} for ${lead.name}. View analysis`} onClick={() => setAnalysisLead(lead)}>
                              {lead.ai_score}
                            </button>
                          ) : lead.website ? (
                            <button className="inline-flex items-center gap-1 text-xs text-muted hover:text-ink disabled:opacity-50" disabled={!aiReady || analyzingId === lead.id} title={aiReady ? "Analyze this website with AI" : "Add GROQ_API_KEY to backend/.env"} aria-label={`Analyze ${lead.name}`} onClick={() => runAnalyze(lead)}>
                              {analyzingId === lead.id ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} />} Analyze
                            </button>
                          ) : "-"}
                        </td>
                        <td className={td}>
                          <select aria-label={`Status for ${lead.name}`} className="rounded-md border border-edge bg-navy px-2 py-1 text-xs" value={lead.status} onChange={(e) => change(lead, { status: e.target.value })}>
                            {STATUSES.map((s) => <option key={s}>{s}</option>)}
                          </select>
                        </td>
                        <td className={td}>
                          <button aria-label={lead.verified ? `Mark ${lead.name} as not verified` : `Mark ${lead.name} as verified`} aria-pressed={lead.verified} onClick={() => change(lead, { verified: !lead.verified })} className={lead.verified ? "text-accent" : "text-muted hover:text-ink"}>
                            <ShieldCheck size={18} />
                          </button>
                        </td>
                        <td className={`${td} whitespace-nowrap`}>
                          <button aria-label={`Notes for ${lead.name}`} className="mr-3 text-muted hover:text-ink" onClick={() => setNotesLead(lead)}><MessageSquare size={16} /></button>
                          <button aria-label={`Delete ${lead.name}`} className="text-muted hover:text-red-400" onClick={() => remove(lead)}><Trash2 size={16} /></button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <Pagination page={page} pageSize={pageSize} total={leads.data.total} onChange={setPage} />
          </>
        )}
      </div>

      {notesLead && <NotesModal lead={notesLead} onClose={() => setNotesLead(null)} />}
      {analysisLead && (
        <AnalysisModal lead={analysisLead} aiReady={aiReady} busy={analyzingId === analysisLead.id}
          onAnalyze={runAnalyze} onClose={() => setAnalysisLead(null)} />
      )}
    </div>
  );
}
