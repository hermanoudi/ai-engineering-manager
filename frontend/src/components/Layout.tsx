import { NavLink, Navigate, Outlet, useNavigate } from "react-router-dom";

import { clearSession, getSessionUser, isAuthenticated } from "../lib/auth";

const navItems = [
  { to: "/", label: "Dashboard", icon: "monitoring", end: true },
  { to: "/dashboard-geral", label: "Dashboard Geral", icon: "space_dashboard" },
  { to: "/squads", label: "Minhas Squads", icon: "groups" },
  { to: "/membros", label: "Membros da Squad", icon: "person" },
  { to: "/fluxo", label: "Métricas de Fluxo", icon: "timeline" },
  { to: "/ingestao", label: "Configurações de Ingestão", icon: "settings_input_component" },
];

export function RequireAuth() {
  if (!isAuthenticated()) return <Navigate to="/login" replace />;
  return <AppLayout />;
}

function AppLayout() {
  const navigate = useNavigate();
  const user = getSessionUser();

  function handleLogout() {
    clearSession();
    navigate("/login");
  }

  return (
    <div className="flex min-h-screen">
      <aside className="hidden lg:flex w-60 shrink-0 flex-col bg-surface min-h-screen sticky top-0">
        <div className="flex items-center gap-2 px-6 py-6">
          <span className="material-symbols-outlined text-primary text-2xl">insights</span>
          <div>
            <p className="font-bold leading-tight">FlowControl AI</p>
            <p className="font-mono text-[10px] uppercase tracking-[0.05em] text-text-secondary">
              Engineering Insights
            </p>
          </div>
        </div>
        <nav className="flex-1 px-3 space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded px-3 py-2.5 text-sm transition-colors ${
                  isActive
                    ? "bg-surface-elevated text-primary font-semibold"
                    : "text-text-secondary hover:text-white hover:bg-surface-elevated"
                }`
              }
            >
              <span className="material-symbols-outlined">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="px-6 py-5 border-t border-surface-elevated">
          <p className="text-sm font-semibold">{user?.name || "Engineering Manager"}</p>
          <p className="text-xs text-text-secondary truncate">{user?.email}</p>
          <button
            onClick={handleLogout}
            className="mt-3 flex items-center gap-2 text-xs text-text-secondary hover:text-white"
          >
            <span className="material-symbols-outlined text-base">logout</span>
            Sair
          </button>
        </div>
      </aside>
      <main className="flex-1 px-6 lg:px-10 py-8 max-w-[1440px]">
        <Outlet />
      </main>
    </div>
  );
}

export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <header className="mb-8">
      <h1 className="text-3xl font-bold tracking-tight">{title}</h1>
      {subtitle && <p className="mt-1 text-text-secondary">{subtitle}</p>}
    </header>
  );
}
