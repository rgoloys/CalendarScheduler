import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { format } from "date-fns";

import { api } from "../api";
import PageHeader from "../components/PageHeader";
import { Button, Card, Empty } from "../components/ui";

function List({ items, empty, render }) {
  if (!items?.length) return <Empty>{empty}</Empty>;
  return <div className="grid gap-2">{items.map(render)}</div>;
}

export default function DashboardPage() {
  const [data, setData] = useState(null);

  useEffect(() => {
    api("/dashboard/").then(setData);
  }, []);

  const counts = data?.counts || {};
  return (
    <>
      <PageHeader
        eyebrow="Personal workspace"
        title="Your day, in one view"
        description="Keep an eye on what is due, what is next, and what deserves your attention."
        actions={
          <div className="flex gap-2">
            <Link to="/calendar"><Button>Add event</Button></Link>
            <Link to="/tasks"><Button variant="secondary">Add task</Button></Link>
          </div>
        }
      />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          ["Pending tasks", counts.pending_tasks || 0],
          ["Completed", counts.completed_tasks || 0],
          ["Overdue", counts.overdue_tasks || 0],
          ["Reminders", counts.pending_reminders || 0],
        ].map(([label, value]) => (
          <Card key={label}>
            <p className="text-xs font-bold uppercase tracking-widest text-slate-400">{label}</p>
            <p className="mt-3 text-4xl font-bold">{value}</p>
          </Card>
        ))}
      </div>
      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <Card>
          <h2 className="mb-3 text-lg font-bold">Today's events</h2>
          <List
            empty="No events today."
            items={data?.today_events}
            render={(item) => (
              <div className="rounded-xl bg-sky-50 p-3 dark:bg-slate-800" key={item.id}>
                <p className="font-semibold">{item.title}</p>
                <p className="text-xs text-slate-500">{format(new Date(item.start_datetime), "p")}</p>
              </div>
            )}
          />
        </Card>
        <Card>
          <h2 className="mb-3 text-lg font-bold">Today's tasks</h2>
          <List
            empty="No tasks due today."
            items={data?.today_tasks}
            render={(item) => (
              <div className="rounded-xl bg-sky-50 p-3 dark:bg-slate-800" key={item.id}>
                <p className="font-semibold">{item.title}</p>
                <p className="text-xs capitalize text-slate-500">{item.priority} priority</p>
              </div>
            )}
          />
        </Card>
        <Card>
          <h2 className="mb-3 text-lg font-bold">Recent activity</h2>
          <List
            empty="Your activity feed is quiet."
            items={data?.recent_logs}
            render={(item) => (
              <div className="border-b border-slate-100 py-2 text-sm last:border-0 dark:border-slate-800" key={item.id}>
                <p>{item.description}</p>
                <p className="text-xs text-slate-400">{format(new Date(item.created_at), "PP p")}</p>
              </div>
            )}
          />
        </Card>
      </div>
    </>
  );
}

