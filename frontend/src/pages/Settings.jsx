import { CheckCircle2, CircleSlash } from "lucide-react";
import { useState } from "react";
import ErrorState from "../components/ErrorState.jsx";
import PageHeader from "../components/PageHeader.jsx";
import TableSkeleton from "../components/TableSkeleton.jsx";
import { btn, btnPrimary, card, input } from "../components/ui.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import useFetch from "../hooks/useFetch.js";
import { errorMessage } from "../services/apiError.js";
import { changePassword, updateProfile } from "../services/authService.js";
import { getPageSize, setPageSize } from "../services/preferences.js";
import { getAIStatus, getProviders } from "../services/providerService.js";

const label = "mb-1 block text-sm text-muted";

function Profile() {
  const { user, setUser } = useAuth();
  const toast = useToast();
  const [name, setName] = useState(user.full_name ?? "");
  const [pw, setPw] = useState({ current_password: "", new_password: "" });
  const [pwError, setPwError] = useState(null);

  async function saveName(e) {
    e.preventDefault();
    try {
      setUser(await updateProfile(name.trim()));
      toast.success("Profile saved.");
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  async function savePassword(e) {
    e.preventDefault();
    setPwError(null);
    if (pw.new_password.length < 10) return setPwError("Use a new password with at least 10 characters.");
    try {
      await changePassword(pw);
      setPw({ current_password: "", new_password: "" });
      toast.success("Password changed. Other devices were signed out.");
    } catch (err) {
      setPwError(errorMessage(err));
    }
  }

  return (
    <section className={`${card} p-5`}>
      <h2 className="font-medium">Profile</h2>
      <p className="mt-1 text-sm text-muted">Signed in as {user.email}</p>
      <form onSubmit={saveName} className="mt-4 flex items-end gap-2">
        <div className="flex-1">
          <label htmlFor="fullname" className={label}>Name</label>
          <input id="fullname" className={input} value={name} maxLength={100} onChange={(e) => setName(e.target.value)} />
        </div>
        <button className={btn}>Save</button>
      </form>

      <form onSubmit={savePassword} className="mt-6 space-y-3">
        <h3 className="text-sm font-medium">Change password</h3>
        <div>
          <label htmlFor="curpw" className={label}>Current password</label>
          <input id="curpw" type="password" autoComplete="current-password" className={input} value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
        </div>
        <div>
          <label htmlFor="newpw" className={label}>New password</label>
          <input id="newpw" type="password" autoComplete="new-password" className={input} value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
        </div>
        {pwError && <p className="text-sm text-red-400" role="alert">{pwError}</p>}
        <button className={btnPrimary} disabled={!pw.current_password || !pw.new_password}>Change password</button>
      </form>
    </section>
  );
}

export default function Settings() {
  const toast = useToast();
  const providers = useFetch(getProviders);
  const ai = useFetch(getAIStatus);
  const [size, setSize] = useState(getPageSize);

  function changeSize(e) {
    const n = Number(e.target.value);
    setSize(n);
    setPageSize(n);
    toast.success("Preference saved.");
  }

  return (
    <div className="max-w-3xl space-y-6">
      <PageHeader title="Settings" />

      <Profile />

      <section className={`${card} p-5`}>
        <h2 className="font-medium">Data providers</h2>
        <p className="mt-1 text-sm text-muted">
          API keys are stored in <code>backend/.env</code> and never shown here. Restart the backend after changing them.
        </p>
        {providers.error ? (
          <div className="mt-4"><ErrorState message={providers.error} onRetry={providers.reload} /></div>
        ) : providers.loading ? (
          <TableSkeleton rows={2} />
        ) : (
          <ul className="mt-4 divide-y divide-edge">
            {providers.data.map((p) => (
              <li key={p.name} className="py-3 text-sm">
                <div className="flex items-center gap-2">
                  {p.configured ? <CheckCircle2 size={16} className="text-emerald-400" /> : <CircleSlash size={16} className="text-muted" />}
                  <span className="font-medium">{p.label}</span>
                  <span className="text-muted">{p.configured ? "Ready" : `Not set up. Add ${p.env_var}`}</span>
                </div>
                <p className="mt-1 text-muted">{p.policy_note}</p>
                <p className="mt-1 text-xs text-muted">
                  Saving results: {p.allows_storage ? "allowed" : "not allowed"}. Exporting: {p.allows_export ? "allowed" : "not allowed"}.
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className={`${card} p-5`}>
        <h2 className="font-medium">AI analysis</h2>
        {ai.data && (
          <div className="mt-2 flex items-center gap-2 text-sm">
            {ai.data.configured ? <CheckCircle2 size={16} className="text-emerald-400" /> : <CircleSlash size={16} className="text-muted" />}
            <span>{ai.data.configured ? `Ready (model: ${ai.data.model})` : "Not set up. Add GROQ_API_KEY to backend/.env"}</span>
          </div>
        )}
        <p className="mt-2 text-sm text-muted">
          When you analyze a lead, the text of its public website and its basic business details are sent to Groq.
          Results are AI estimates and are always labeled as such.
        </p>
      </section>

      <section className={`${card} p-5`}>
        <h2 className="font-medium">Preferences</h2>
        <label htmlFor="pagesize" className="mt-3 block text-sm text-muted">Leads per page</label>
        <select id="pagesize" className={`${input} mt-1 w-32`} value={size} onChange={changeSize}>
          {[10, 25, 50, 100].map((n) => <option key={n}>{n}</option>)}
        </select>
      </section>
    </div>
  );
}
