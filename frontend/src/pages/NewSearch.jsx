import { AlertTriangle, Loader2, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { COUNTRIES } from "../assets/countries.js";
import EmptyState from "../components/EmptyState.jsx";
import PageHeader from "../components/PageHeader.jsx";
import ResultsTable from "../components/ResultsTable.jsx";
import { btnPrimary, card, input } from "../components/ui.js";
import { useToast } from "../context/ToastContext.jsx";
import useFetch from "../hooks/useFetch.js";
import { errorMessage } from "../services/apiError.js";
import { getProviders } from "../services/providerService.js";
import { createSearch } from "../services/searchService.js";

const label = "mb-1 block text-sm text-muted";

export default function NewSearch() {
  const toast = useToast();
  const providers = useFetch(getProviders);
  const [form, setForm] = useState({ provider: "", country: "Pakistan", city: "", category: "", max_results: 20 });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);
  const [failure, setFailure] = useState(null);

  const list = providers.data ?? [];
  const provider = list.find((p) => p.name === form.provider);

  useEffect(() => {
    if (list.length && !form.provider) {
      const first = list.find((p) => p.configured) ?? list[0];
      setForm((f) => ({ ...f, provider: first.name }));
    }
  }, [list, form.provider]);

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  function validate() {
    const e = {};
    if (!form.city.trim()) e.city = "Enter a city.";
    if (!form.category.trim()) e.category = "Enter a business category.";
    const max = Number(form.max_results);
    if (!Number.isInteger(max) || max < 1 || (provider && max > provider.max_results_limit))
      e.max_results = `Enter a whole number from 1 to ${provider?.max_results_limit ?? 200}.`;
    if (!provider?.configured) e.provider = "Choose a configured data source.";
    setErrors(e);
    return Object.keys(e).length === 0;
  }

  async function onSubmit(ev) {
    ev.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    setResult(null);
    setFailure(null);
    try {
      const data = await createSearch({ ...form, max_results: Number(form.max_results) });
      setResult(data);
      toast.success(
        data.storage_allowed
          ? `Found ${data.results.length}. Saved ${data.saved} new, skipped ${data.duplicates} duplicates.`
          : `Found ${data.results.length} results.`
      );
    } catch (err) {
      const message = errorMessage(err);
      setFailure(message);
      toast.error(message);
    } finally {
      setSubmitting(false);
    }
  }

  const noneConfigured = providers.data && !list.some((p) => p.configured);

  return (
    <div className="max-w-5xl">
      <PageHeader title="New search" subtitle="Find businesses by location and category." />

      {noneConfigured && (
        <div className="mb-4 flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 text-sm">
          <AlertTriangle size={18} className="mt-0.5 shrink-0 text-amber-300" />
          <p>
            No data source is set up yet. Add an API key to <code>backend/.env</code> and restart the backend.{" "}
            <Link to="/settings" className="text-accent hover:underline">See Settings</Link>
          </p>
        </div>
      )}

      <form onSubmit={onSubmit} className={`${card} grid gap-4 p-5 sm:grid-cols-2`} noValidate>
        <div>
          <label htmlFor="country" className={label}>Country</label>
          <select id="country" className={input} value={form.country} onChange={set("country")}>
            {COUNTRIES.map((c) => <option key={c}>{c}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="city" className={label}>City</label>
          <input id="city" className={input} value={form.city} onChange={set("city")} placeholder="Lahore" />
          {errors.city && <p className="mt-1 text-xs text-red-400">{errors.city}</p>}
        </div>
        <div>
          <label htmlFor="category" className={label}>Business category</label>
          <input id="category" className={input} value={form.category} onChange={set("category")} placeholder="Real Estate" />
          {errors.category && <p className="mt-1 text-xs text-red-400">{errors.category}</p>}
        </div>
        <div>
          <label htmlFor="max" className={label}>Maximum results</label>
          <input id="max" type="number" min="1" className={input} value={form.max_results} onChange={set("max_results")} />
          {errors.max_results ? (
            <p className="mt-1 text-xs text-red-400">{errors.max_results}</p>
          ) : provider && <p className="mt-1 text-xs text-muted">Up to {provider.max_results_limit} for this source.</p>}
        </div>
        <div className="sm:col-span-2">
          <label htmlFor="provider" className={label}>Data source</label>
          <select id="provider" className={input} value={form.provider} onChange={set("provider")} disabled={!list.length}>
            {list.map((p) => (
              <option key={p.name} value={p.name} disabled={!p.configured}>
                {p.label}{p.configured ? "" : " (not set up)"}
              </option>
            ))}
          </select>
          {errors.provider && <p className="mt-1 text-xs text-red-400">{errors.provider}</p>}
          {provider && <p className="mt-1 text-xs text-muted">{provider.policy_note}</p>}
        </div>
        <div className="sm:col-span-2">
          <button className={btnPrimary} disabled={submitting || providers.loading}>
            {submitting ? <Loader2 size={16} className="animate-spin" /> : <Search size={16} />}
            {submitting ? "Searching" : "Search"}
          </button>
        </div>
      </form>

      {submitting && (
        <div className={`${card} mt-4 p-5`} role="status">
          <p className="text-sm">Searching {provider?.label}. Large searches can take up to a minute.</p>
          <div className="mt-3 h-1.5 overflow-hidden rounded bg-edge">
            <div className="h-full w-1/3 animate-pulse rounded bg-accent" />
          </div>
        </div>
      )}

      {failure && !submitting && (
        <div className="mt-4 rounded-xl border border-red-500/30 bg-red-500/5 p-4 text-sm" role="alert">{failure}</div>
      )}

      {result && (
        <section className={`${card} mt-4`}>
          <div className="border-b border-edge p-5">
            <h2 className="font-medium">{result.results.length} businesses found</h2>
            {result.storage_allowed ? (
              <p className="mt-1 text-sm text-muted">
                {result.saved} saved as new leads, {result.duplicates} skipped as duplicates.{" "}
                <Link to="/leads" className="text-accent hover:underline">Open My leads</Link>
              </p>
            ) : (
              <p className="mt-1 text-sm text-amber-300">
                These results are for viewing only. This data source does not allow saving or exporting them.
              </p>
            )}
          </div>
          {result.results.length === 0 ? (
            <div className="p-5"><EmptyState title="No businesses found" text="Try a broader category or a different city." /></div>
          ) : (
            <ResultsTable results={result.results} />
          )}
        </section>
      )}
    </div>
  );
}
