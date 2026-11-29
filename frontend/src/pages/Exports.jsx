import { Download, Loader2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import PageHeader from "../components/PageHeader.jsx";
import TableSkeleton from "../components/TableSkeleton.jsx";
import { btnPrimary, card, td, th } from "../components/ui.js";
import { useToast } from "../context/ToastContext.jsx";
import useFetch from "../hooks/useFetch.js";
import { errorMessage } from "../services/apiError.js";
import { downloadExport, getExports } from "../services/exportService.js";

export default function Exports() {
  const toast = useToast();
  const history = useFetch(getExports);
  const [format, setFormat] = useState("csv");
  const [busy, setBusy] = useState(false);

  async function exportAll() {
    setBusy(true);
    try {
      const name = await downloadExport({ format, scope: "all" });
      toast.success(`Exported ${name}`);
      history.reload();
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-5xl">
      <PageHeader title="Exports" subtitle="Download your leads as CSV or Excel." />

      <section className={`${card} p-5`}>
        <h2 className="font-medium">Export all leads</h2>
        <p className="mt-1 text-sm text-muted">
          To export only selected or filtered leads, use <Link to="/leads" className="text-accent hover:underline">My leads</Link>.
        </p>
        <fieldset className="mt-4 flex gap-5 text-sm">
          <legend className="sr-only">File format</legend>
          {[["csv", "CSV"], ["xlsx", "Excel (.xlsx)"]].map(([value, text]) => (
            <label key={value} className="flex items-center gap-2">
              <input type="radio" name="format" value={value} checked={format === value} onChange={() => setFormat(value)} />
              {text}
            </label>
          ))}
        </fieldset>
        <button className={`${btnPrimary} mt-4`} onClick={exportAll} disabled={busy}>
          {busy ? <Loader2 size={16} className="animate-spin" /> : <Download size={16} />}
          Export all leads
        </button>
      </section>

      <h2 className="mb-3 mt-8 font-medium">Export history</h2>
      <div className={card}>
        {history.error ? (
          <div className="p-5"><ErrorState message={history.error} onRetry={history.reload} /></div>
        ) : history.loading && !history.data ? (
          <TableSkeleton rows={3} />
        ) : history.data.length === 0 ? (
          <div className="p-5"><EmptyState title="No exports yet" text="Files you export will be listed here. Files are not stored, so export again to download a new copy." /></div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px]">
              <thead className="border-b border-edge">
                <tr>{["Date", "File", "Format", "Scope", "Leads"].map((h) => <th key={h} className={th}>{h}</th>)}</tr>
              </thead>
              <tbody>
                {history.data.map((e) => (
                  <tr key={e.id} className="border-b border-edge last:border-0">
                    <td className={`${td} whitespace-nowrap`}>{new Date(e.created_at).toLocaleString()}</td>
                    <td className={td}>{e.filename}</td>
                    <td className={`${td} uppercase`}>{e.format}</td>
                    <td className={`${td} text-muted`}>{e.scope}</td>
                    <td className={td}>{e.row_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
