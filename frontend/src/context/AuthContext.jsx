import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import * as auth from "../services/authService.js";
import { setUnauthorizedHandler } from "../services/session.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    auth.getMe().then(setUser).catch(() => setUser(null)).finally(() => setLoading(false));
    setUnauthorizedHandler(() => setUser(null)); // a 401 anywhere sends the user back to sign in
    return () => setUnauthorizedHandler(null);
  }, []);

  const signIn = useCallback(async (credentials) => setUser(await auth.login(credentials)), []);
  const signUp = useCallback(async (details) => setUser(await auth.register(details)), []);
  const signOut = useCallback(async () => {
    try {
      await auth.logout();
    } catch {
      /* the cookie may already be gone */
    }
    setUser(null);
  }, []);

  const value = useMemo(() => ({ user, loading, setUser, signIn, signUp, signOut }), [user, loading, signIn, signUp, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
