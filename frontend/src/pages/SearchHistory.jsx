import { Link } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import TableSkeleton from "../components/TableSkeleton.jsx";
import { btnPrimary, card, td, th } from "../components/ui.js";
import useFetch from "../hooks/useFetch.js";
import { getSearches } from "../services/searchService.js";

export default function SearchHistory() {
  const searches = useFetch(getSearches);

  return (
    <div className="max-w-6xl">
      <PageHeader title="Search history" subtitle="Your most recent searches." />
      <div className={card}>
        {searches.error ? (
          <div className="p-5"><ErrorState message={searches.error} onRetry={searches.reload} /></div>
        ) : searches.loading ? (
          <TableSkeleton />
        ) : searches.data.length === 0 ? (
          <div className="p-5">
            <EmptyState title="No searches yet" text="Your searches will be listed here.">
              <Link to="/search" className={btnPrimary}>Start a search</Link>
            </EmptyState>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[800px]">
              <thead className="border-b border-edge">
                <tr>
                  {["Date", "Category", "Location", "Source", "Requested", "Found", "Saved", "Duplicates", "Status"].map((h) => (
                    <th key={h} className={th}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {searches.data.map((s) => (
                  <tr key={s.id} className="border-b border-edge last:border-0 align-top">
                    <td className={`${td} whitespace-nowrap`}>{new Date(s.created_at).toLocaleString()}</td>
                    <td className={td}>{s.category}</td>
                    <td className={`${td} text-muted`}>{s.city}, {s.country}</td>
                    <td className={`${td} text-muted`}>{s.provider}</td>
                    <td className={td}>{s.max_results}</td>
                    <td className={td}>{s.results_count}</td>
                    <td className={td}>{s.saved_count}</td>
                    <td className={td}>{s.duplicate_count}</td>
                    <td className={td}>
                      <StatusBadge status={s.status} />
                      {s.error_message && <p className="mt-1 max-w-[220px] text-xs text-red-300">{s.error_message}</p>}
                    </td>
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
