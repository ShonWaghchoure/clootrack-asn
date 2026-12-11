import { NavLink, Outlet } from "react-router-dom";
import { BarChart3, Inbox, Import, Layers3, MessageSquareText, TrendingUp } from "lucide-react";

const navigation = [
  { to: "/", label: "Overview", icon: BarChart3, end: true },
  { to: "/themes", label: "Themes", icon: Layers3 },
  { to: "/reviews", label: "Reviews", icon: MessageSquareText },
  { to: "/trends", label: "Trends", icon: TrendingUp },
  { to: "/import", label: "Import", icon: Import },
];

export default function Layout() {
  return (
    <div className="min-h-screen bg-canvas lg:grid lg:grid-cols-[224px_minmax(0,1fr)]">
      <aside className="border-b border-line bg-white lg:min-h-screen lg:border-b-0 lg:border-r">
        <div className="flex h-[72px] items-center px-5">
          <div className="grid h-8 w-8 place-items-center rounded-md bg-ink text-white"><Inbox size={16} /></div>
          <div className="ml-3">
            <p className="text-sm font-semibold tracking-tight text-ink">Zesto</p>
            <p className="text-xs text-slate-500">Review Insights</p>
          </div>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 lg:block lg:space-y-1 lg:pb-0" aria-label="Primary navigation">
          {navigation.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex min-w-fit items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors ${
                  isActive ? "bg-slate-100 font-medium text-ink" : "text-slate-600 hover:bg-slate-50 hover:text-ink"
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="min-w-0">
        <div className="mx-auto max-w-[1180px] px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
