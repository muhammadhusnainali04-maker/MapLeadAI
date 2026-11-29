import { Download, History, LayoutDashboard, LogOut, MapPin, Search, Settings, Users } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/search", label: "New search", icon: Search },
  { to: "/leads", label: "My leads", icon: Users },
  { to: "/history", label: "Search history", icon: History },
  { to: "/exports", label: "Exports", icon: Download },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function AppLayout() {
  const { user, signOut } = useAuth();
  return (
    <div className="min-h-screen md:flex">
      <aside className="border-b border-edge bg-sidebar md:flex md:min-h-screen md:w-60 md:shrink-0 md:flex-col md:border-b-0 md:border-r">
        <div className="flex items-center gap-2 px-5 py-4">
          <div className="rounded-lg bg-accent p-1.5 text-navy">
            <MapPin size={18} />
          </div>
          <span className="font-semibold">MapLead AI</span>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:overflow-visible md:pb-0">
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-sm ${
                  isActive ? "bg-card text-ink" : "text-muted hover:text-ink"
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="flex items-center justify-between gap-2 border-t border-edge px-4 py-3 md:mt-auto">
          <span className="min-w-0 truncate text-xs text-muted" title={user?.email}>{user?.full_name || user?.email}</span>
          <button onClick={signOut} className="flex shrink-0 items-center gap-1 text-xs text-muted hover:text-ink" aria-label="Sign out">
            <LogOut size={14} /> Sign out
          </button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 p-5 md:p-10">
        <Outlet />
      </main>
    </div>
  );
}
