import { Database, Download, Search, Server, ShieldCheck, Users } from "lucide-react";
import { Link } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusCard from "../components/StatusCard.jsx";
import { card } from "../components/ui.js";
import useFetch from "../hooks/useFetch.js";
import useHealthStatus from "../hooks/useHealthStatus.js";
import { getStats } from "../services/statsService.js";

function StatCard({ icon: Icon, label, value, loading }) {
  return (
    <div className={`${card} p-5`}>
      <div className="flex items-center gap-2 text-sm text-muted">
        <Icon size={16} className="text-accent" />
        {label}
      </div>
      {loading ? (
        <div className="mt-3 h-7 w-16 animate-pulse rounded bg-edge" aria-label="Loading" />
      ) : (
        <p className="mt-2 text-2xl font-semibold">{value}</p>
      )}
    </div>
  );
}

function Acquisition({ days }) {
  const max = Math.max(...days.map((d) => d.count), 0);
  if (max === 0) {
    return <p className="mt-6 text-sm text-muted">No leads collected in the last 14 days.</p>;
  }
  return (
    <div className="mt-4 flex h-36 items-end gap-1" role="img" aria-label="Leads collected per day, last 14 days">
      {days.map((d) => (
        <div key={d.date} className="flex flex-1 flex-col items-center justify-end gap-1" title={`${d.date}: ${d.count}`}>
          <div className="w-full rounded-t bg-accent" style={{ height: `${Math.max((d.count / max) * 100, d.count ? 4 : 1)}%`, opacity: d.count ? 1 : 0.25 }} />
          <span className="text-[10px] text-muted">{d.date.slice(8)}</span>
        </div>
      ))}
    </div>
  );
}

export default function Dashboard() {
  const stats = useFetch(getStats);
  const health = useHealthStatus();
  const s = stats.data;

  return (
    <div className="max-w-5xl">
      <PageHeader title="Dashboard" subtitle="Your lead collection at a glance." />

      {stats.error ? (
        <ErrorState message={stats.error} onRetry={stats.reload} />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard icon={Users} label="Total leads" value={s?.total_leads} loading={stats.loading && !s} />
            <StatCard icon={Search} label="Total searches" value={s?.total_searches} loading={stats.loading && !s} />
            <StatCard icon={ShieldCheck} label="Verified leads" value={s?.verified_leads} loading={stats.loading && !s} />
            <StatCard icon={Download} label="Exported leads" value={s?.exported_leads} loading={stats.loading && !s} />
          </div>

          <div className="mt-6 grid gap-4 lg:grid-cols-2">
            <section className={`${card} p-5`}>
              <h2 className="font-medium">Leads collected</h2>
              <p className="text-xs text-muted">Last 14 days</p>
              {s ? <Acquisition days={s.acquisition} /> : <div className="mt-4 h-36 animate-pulse rounded bg-edge" />}
            </section>

            <section className={`${card} p-5`}>
              <h2 className="font-medium">Recent activity</h2>
              {!s ? (
                <div className="mt-4 space-y-3">{[1, 2, 3].map((i) => <div key={i} className="h-5 animate-pulse rounded bg-edge" />)}</div>
              ) : s.recent_activity.length === 0 ? (
                <div className="mt-4">
                  <EmptyState title="No activity yet" text="Run your first search to start collecting leads.">
                    <Link to="/search" className="text-sm text-accent hover:underline">Start a search</Link>
                  </EmptyState>
                </div>
              ) : (
                <ul className="mt-3 divide-y divide-edge">
                  {s.recent_activity.map((a, i) => (
                    <li key={i} className="flex items-center gap-3 py-2.5 text-sm">
                      {a.type === "search" ? <Search size={14} className="shrink-0 text-accent" /> : <Download size={14} className="shrink-0 text-accent" />}
                      <div className="min-w-0 flex-1">
                        <p className="truncate">{a.title}</p>
                        <p className="text-xs text-muted">{a.detail}</p>
                      </div>
                      <time className="shrink-0 text-xs text-muted">{new Date(a.at).toLocaleDateString()}</time>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </>
      )}

      <h2 className="mb-3 mt-8 font-medium">System status</h2>
      <div className="grid gap-4 sm:grid-cols-2">
        <StatusCard icon={Server} title="Backend API" status={health.api} />
        <StatusCard icon={Database} title="Database" status={health.database} />
      </div>
    </div>
  );
}
