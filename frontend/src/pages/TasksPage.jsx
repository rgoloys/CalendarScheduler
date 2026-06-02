import { useCallback, useEffect, useState } from "react";
import { format } from "date-fns";

import { api, toQuery } from "../api";
import PageHeader from "../components/PageHeader";
import TaskForm from "../components/TaskForm";
import { Button, Card, Empty, Modal } from "../components/ui";

export default function TasksPage() {
  const [tasks, setTasks] = useState([]);
  const [categories, setCategories] = useState([]);
  const [filters, setFilters] = useState({ status: "", priority: "", category: "" });
  const [selected, setSelected] = useState(null);

  const load = useCallback(async () => {
    const [items, categoryItems] = await Promise.all([api(`/tasks/${toQuery(filters)}`), api("/categories/")]);
    setTasks(items);
    setCategories(categoryItems);
  }, [filters]);

  useEffect(() => {
    load();
  }, [load]);

  async function toggle(task) {
    await api(`/tasks/${task.id}/status/`, {
      method: "PATCH",
      body: JSON.stringify({ status: task.status === "completed" ? "pending" : "completed" }),
    });
    load();
  }

  return (
    <>
      <PageHeader
        eyebrow="Tasks"
        title="Keep work moving"
        description="Prioritize, filter, complete, and repeat your to-do items."
        actions={<Button onClick={() => setSelected({})}>Add task</Button>}
      />
      <Card className="mb-4 grid gap-3 sm:grid-cols-3">
        <select value={filters.status} onChange={(event) => setFilters({ ...filters, status: event.target.value })}>
          <option value="">All statuses</option><option value="pending">Pending</option><option value="in_progress">In progress</option><option value="completed">Completed</option><option value="overdue">Overdue</option>
        </select>
        <select value={filters.priority} onChange={(event) => setFilters({ ...filters, priority: event.target.value })}>
          <option value="">All priorities</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option>
        </select>
        <select value={filters.category} onChange={(event) => setFilters({ ...filters, category: event.target.value })}>
          <option value="">All categories</option>{categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </Card>
      <div className="grid gap-3">
        {!tasks.length && <Empty>No tasks match these filters.</Empty>}
        {tasks.map((task) => (
          <Card className="flex flex-wrap items-center gap-3 p-4" key={task.id}>
            <button
              aria-label="Toggle completed"
              className={`h-5 w-5 rounded-md border ${task.status === "completed" ? "border-sky-500 bg-sky-500" : "border-slate-300"}`}
              onClick={() => toggle(task)}
            />
            <button className="min-w-0 flex-1 text-left" onClick={() => setSelected(task)}>
              <p className={`font-semibold ${task.status === "completed" ? "text-slate-400 line-through" : ""}`}>{task.title}</p>
              <p className="text-xs capitalize text-slate-500">
                {task.due_date ? format(new Date(`${task.due_date}T00:00:00`), "PP") : "No due date"} - {task.priority} - {task.status.replace("_", " ")}
              </p>
            </button>
            {task.series && <span className="rounded-full bg-sky-100 px-2 py-1 text-xs font-bold text-sky-700">Repeats</span>}
          </Card>
        ))}
      </div>
      {selected && (
        <Modal title={selected.id ? "Edit task" : "Add task"} onClose={() => setSelected(null)}>
          <TaskForm categories={categories} task={selected.id ? selected : null} onCancel={() => setSelected(null)} onSaved={() => { setSelected(null); load(); }} />
        </Modal>
      )}
    </>
  );
}
