import { useEffect } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { api } from "../api";
import { useNotifications } from "../hooks/useNotifications";
import { useAuth } from "../store/auth";
import { Button } from "./ui";

const links = [
  ["Dashboard", "/dashboard"],
  ["Calendar", "/calendar"],
  ["Tasks", "/tasks"],
  ["Reminders", "/reminders"],
  ["Activity", "/logs"],
  ["Settings", "/settings"],
];

export default function AppShell() {
  const user = useAuth((state) => state.user);
  const logout = useAuth((state) => state.logout);
  const navigate = useNavigate();
  const { notifications, markRead } = useNotifications();

  useEffect(() => {
    api("/settings/").then((settings) => {
      document.documentElement.classList.toggle("dark", settings.theme === "dark");
    });
  }, []);

  async function signOut() {
    await logout();
    navigate("/login");
  }

  return (
    <div className="min-h-screen lg:flex">
      <aside className="border-b border-white/70 bg-white/80 p-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90 lg:min-h-screen lg:w-64 lg:border-b-0 lg:border-r lg:p-6">
        <div className="mb-5">
          <p className="text-xs font-bold uppercase tracking-[0.3em] text-sky-600">ScheduleFlow</p>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">{user?.name}</p>
        </div>
        <nav className="flex gap-2 overflow-x-auto lg:grid">
          {links.map(([label, to]) => (
            <NavLink
              className={({ isActive }) =>
                `whitespace-nowrap rounded-xl px-3 py-2 text-sm font-semibold ${
                  isActive
                    ? "bg-skycard text-slate-900"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                }`
              }
              key={to}
              to={to}
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <Button className="mt-5 hidden w-full lg:block" variant="ghost" onClick={signOut}>
          Log out
        </Button>
      </aside>
      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">
        <div className="mx-auto max-w-7xl">
          <div className="mb-4 flex justify-end lg:hidden">
            <Button variant="ghost" onClick={signOut}>Log out</Button>
          </div>
          <Outlet />
        </div>
      </main>
      <div className="fixed bottom-4 right-4 z-40 grid w-[min(24rem,calc(100vw-2rem))] gap-2">
        {notifications.slice(0, 4).map((item) => (
          <button
            className="rounded-xl border border-sky-200 bg-white p-4 text-left shadow-soft dark:border-slate-700 dark:bg-slate-900"
            key={item.id}
            onClick={() => markRead(item.id)}
          >
            <span className="block text-sm font-bold">{item.title}</span>
            <span className="text-xs text-slate-500 dark:text-slate-400">{item.message}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

