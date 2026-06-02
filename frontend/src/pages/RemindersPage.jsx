import { useCallback, useEffect, useState } from "react";
import { format } from "date-fns";

import { api } from "../api";
import PageHeader from "../components/PageHeader";
import { Button, Card, Empty } from "../components/ui";

export default function RemindersPage() {
  const [reminders, setReminders] = useState([]);

  const load = useCallback(() => api("/reminders/").then(setReminders), []);
  useEffect(() => { load(); }, [load]);

  async function act(id, action, payload = {}) {
    await api(`/reminders/${id}/${action}/`, { method: "PATCH", body: JSON.stringify(payload) });
    load();
  }

  return (
    <>
      <PageHeader eyebrow="Reminders" title="Stay ahead of due dates" description="Snooze or dismiss scheduled in-app reminders. Browser alerts appear while ScheduleFlow is open." />
      <div className="grid gap-3">
        {!reminders.length && <Empty>No reminders scheduled yet. Add one while creating an event or task.</Empty>}
        {reminders.map((item) => (
          <Card className="flex flex-wrap items-center gap-3 p-4" key={item.id}>
            <div className="min-w-0 flex-1">
              <p className="font-semibold">{item.event ? "Event reminder" : "Task reminder"}</p>
              <p className="text-xs text-slate-500">{format(new Date(item.snoozed_until || item.trigger_at), "PP p")} - {item.status}</p>
            </div>
            <Button variant="secondary" onClick={() => act(item.id, "snooze", { minutes: 10 })}>Snooze 10m</Button>
            <Button variant="ghost" onClick={() => act(item.id, "dismiss")}>Dismiss</Button>
          </Card>
        ))}
      </div>
    </>
  );
}
