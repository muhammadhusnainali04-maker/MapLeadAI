import { BrowserRouter, Route, Routes } from "react-router-dom";
import RequireAuth from "./components/RequireAuth.jsx";
import { AuthProvider } from "./context/AuthContext.jsx";
import { ToastProvider } from "./context/ToastContext.jsx";
import AppLayout from "./layouts/AppLayout.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Exports from "./pages/Exports.jsx";
import Leads from "./pages/Leads.jsx";
import Login from "./pages/Login.jsx";
import NewSearch from "./pages/NewSearch.jsx";
import Register from "./pages/Register.jsx";
import SearchHistory from "./pages/SearchHistory.jsx";
import Settings from "./pages/Settings.jsx";

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route element={<RequireAuth />}>
              <Route element={<AppLayout />}>
                <Route path="/" element={<Dashboard />} />
                <Route path="/search" element={<NewSearch />} />
                <Route path="/leads" element={<Leads />} />
                <Route path="/history" element={<SearchHistory />} />
                <Route path="/exports" element={<Exports />} />
                <Route path="/settings" element={<Settings />} />
              </Route>
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
}
