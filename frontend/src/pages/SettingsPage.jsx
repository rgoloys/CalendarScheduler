import { useCallback, useEffect, useState } from "react";

import { api } from "../api";
import PageHeader from "../components/PageHeader";
import { Button, Card, Empty, Field } from "../components/ui";

export default function SettingsPage() {
  const [settings, setSettings] = useState(null);
  const [categories, setCategories] = useState([]);
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    const [settingsData, categoryData] = await Promise.all([api("/settings/"), api("/categories/")]);
    setSettings(settingsData);
    setCategories(categoryData);
  }, []);

  useEffect(() => { load(); }, [load]);

  async function save(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    values.browser_notifications = event.currentTarget.browser_notifications.checked;
    if (values.browser_notifications && window.Notification?.permission === "default") {
      await window.Notification.requestPermission();
    }
    const updated = await api("/settings/", { method: "PUT", body: JSON.stringify(values) });
    setSettings(updated);
    document.documentElement.classList.toggle("dark", updated.theme === "dark");
    setMessage("Settings saved.");
  }

  async function addCategory(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    await api("/categories/", { method: "POST", body: JSON.stringify(values) });
    event.currentTarget.reset();
    load();
  }

  async function removeCategory(id) {
    await api(`/categories/${id}/`, { method: "DELETE" });
    load();
  }

  if (!settings) return <p className="text-sm text-slate-500">Loading settings...</p>;
  return (
    <>
      <PageHeader eyebrow="Settings" title="Make ScheduleFlow yours" description="Profile details and preferences stay private to your account." />
      <div className="grid gap-5 xl:grid-cols-[1.3fr_0.7fr]">
        <Card>
          <h2 className="mb-4 text-lg font-bold">Account preferences</h2>
          <form className="grid gap-4 sm:grid-cols-2" onSubmit={save}>
            <Field label="Name"><input defaultValue={settings.name} name="name" required /></Field>
            <Field label="Email"><input defaultValue={settings.email} name="email" required type="email" /></Field>
            <Field label="Timezone"><input defaultValue={settings.timezone} name="timezone" required /></Field>
            <Field label="Default calendar view">
              <select defaultValue={settings.default_calendar_view} name="default_calendar_view">
                <option value="dayGridMonth">Month</option><option value="timeGridWeek">Week</option><option value="timeGridDay">Day</option>
              </select>
            </Field>
            <Field label="Theme">
              <select defaultValue={settings.theme} name="theme"><option value="light">Light</option><option value="dark">Dark</option></select>
            </Field>
            <label className="flex items-center gap-2 text-sm font-medium text-slate-600 dark:text-slate-300">
              <input className="h-4 w-4" defaultChecked={settings.browser_notifications} name="browser_notifications" type="checkbox" />
              Browser alerts while the app is open
            </label>
            <div className="flex items-center gap-3 sm:col-span-2">
              <Button type="submit">Save preferences</Button>
              {message && <p className="text-sm text-emerald-600">{message}</p>}
            </div>
          </form>
        </Card>
        <Card>
          <h2 className="mb-4 text-lg font-bold">Categories</h2>
          <form className="mb-4 flex gap-2" onSubmit={addCategory}>
            <input name="name" placeholder="Category name" required />
            <input className="max-w-14 p-1" defaultValue="#38BDF8" name="color" type="color" />
            <Button type="submit">Add</Button>
          </form>
          {!categories.length && <Empty>Add a category to color-code events and tasks.</Empty>}
          <div className="grid gap-2">
            {categories.map((item) => (
              <div className="flex items-center gap-2 rounded-xl bg-slate-50 p-3 dark:bg-slate-800" key={item.id}>
                <span className="h-3 w-3 rounded-full" style={{ backgroundColor: item.color }} />
                <span className="flex-1 text-sm font-semibold">{item.name}</span>
                <Button variant="ghost" onClick={() => removeCategory(item.id)}>Remove</Button>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </>
  );
}

