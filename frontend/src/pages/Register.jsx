import { Loader2 } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import AuthShell from "../components/AuthShell.jsx";
import { btnPrimary, input } from "../components/ui.js";
import { useAuth } from "../context/AuthContext.jsx";
import useFetch from "../hooks/useFetch.js";
import { errorMessage } from "../services/apiError.js";
import { getAuthConfig } from "../services/authService.js";

export default function Register() {
  const { user, signUp } = useAuth();
  const navigate = useNavigate();
  const config = useFetch(getAuthConfig);
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function onSubmit(e) {
    e.preventDefault();
    if (!form.email.trim()) return setError("Enter your email.");
    if (form.password.length < 10) return setError("Use a password with at least 10 characters.");
    setBusy(true);
    setError(null);
    try {
      await signUp({ email: form.email, password: form.password, full_name: form.full_name.trim() || null });
      navigate("/", { replace: true });
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  if (config.data && !config.data.registration_open) {
    return (
      <AuthShell title="Registration is closed" subtitle="New accounts are not being accepted right now.">
        <Link to="/login" className="text-sm text-accent hover:underline">Back to sign in</Link>
      </AuthShell>
    );
  }

  return (
    <AuthShell title="Create your account">
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        <div>
          <label htmlFor="name" className="mb-1 block text-sm text-muted">Name (optional)</label>
          <input id="name" autoComplete="name" className={input} value={form.full_name} onChange={set("full_name")} />
        </div>
        <div>
          <label htmlFor="email" className="mb-1 block text-sm text-muted">Email</label>
          <input id="email" type="email" autoComplete="email" className={input} value={form.email} onChange={set("email")} />
        </div>
        <div>
          <label htmlFor="password" className="mb-1 block text-sm text-muted">Password</label>
          <input id="password" type="password" autoComplete="new-password" className={input} value={form.password} onChange={set("password")} />
          <p className="mt-1 text-xs text-muted">At least 10 characters.</p>
        </div>
        {error && <p className="text-sm text-red-400" role="alert">{error}</p>}
        <button className={`${btnPrimary} w-full`} disabled={busy}>
          {busy && <Loader2 size={16} className="animate-spin" />} Create account
        </button>
      </form>
      <p className="mt-4 text-center text-sm text-muted">
        Already registered? <Link to="/login" className="text-accent hover:underline">Sign in</Link>
      </p>
    </AuthShell>
  );
}
