import { useEffect, useState } from "react";
import { format } from "date-fns";

import { api } from "../api";
import PageHeader from "../components/PageHeader";
import { Card, Empty } from "../components/ui";

export default function LogsPage() {
  const [logs, setLogs] = useState([]);
  useEffect(() => { api("/logs/").then(setLogs); }, []);

  return (
    <>
      <PageHeader eyebrow="Activity log" title="A record of your workspace" description="Activity history is read-only so important account actions remain traceable." />
      <Card>
        {!logs.length && <Empty>No activity recorded yet.</Empty>}
        <div className="divide-y divide-slate-100 dark:divide-slate-800">
          {logs.map((item) => (
            <div className="py-3" key={item.id}>
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <p className="font-semibold">{item.description}</p>
                <p className="text-xs text-slate-400">{format(new Date(item.created_at), "PP p")}</p>
              </div>
              <p className="mt-1 text-xs uppercase tracking-wider text-slate-400">{item.action_type.replaceAll("_", " ")}</p>
            </div>
          ))}
        </div>
      </Card>
    </>
  );
}

