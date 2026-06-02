import { useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import AppShell from "./components/AppShell";
import { useAuth } from "./store/auth";
import AuthPage from "./pages/AuthPage";
import CalendarPage from "./pages/CalendarPage";
import DashboardPage from "./pages/DashboardPage";
import LogsPage from "./pages/LogsPage";
import RemindersPage from "./pages/RemindersPage";
import SettingsPage from "./pages/SettingsPage";
import TasksPage from "./pages/TasksPage";

function Protected({ children }) {
  const user = useAuth((state) => state.user);
  const loading = useAuth((state) => state.loading);
  if (loading) return <div className="p-8 text-sm text-slate-500">Loading ScheduleFlow...</div>;
  return user ? children : <Navigate replace to="/login" />;
}

export default function App() {
  const bootstrap = useAuth((state) => state.bootstrap);
  const user = useAuth((state) => state.user);

  useEffect(() => {
    bootstrap();
  }, [bootstrap]);

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate replace to="/dashboard" /> : <AuthPage />} />
      <Route path="/register" element={user ? <Navigate replace to="/dashboard" /> : <AuthPage register />} />
      <Route
        element={
          <Protected>
            <AppShell />
          </Protected>
        }
      >
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/calendar" element={<CalendarPage />} />
        <Route path="/tasks" element={<TasksPage />} />
        <Route path="/reminders" element={<RemindersPage />} />
        <Route path="/logs" element={<LogsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate replace to={user ? "/dashboard" : "/login"} />} />
    </Routes>
  );
}

