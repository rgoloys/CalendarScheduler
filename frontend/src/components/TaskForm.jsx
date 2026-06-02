import { useState } from "react";

import { api, toQuery } from "../api";
import { Button, Field } from "./ui";

export default function TaskForm({ task, categories, onSaved, onCancel }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const series = task?.series;

  async function submit(formEvent) {
    formEvent.preventDefault();
    setBusy(true);
    setError("");
    const raw = Object.fromEntries(new FormData(formEvent.currentTarget));
    const payload = {
      title: raw.title,
      description: raw.description,
      category: raw.category || null,
      priority: raw.priority,
      status: raw.status,
      due_date: raw.due_date || null,
      due_time: raw.due_time || null,
    };
    payload.reminder_lead_minutes = raw.reminder_lead_minutes === "" ? null : Number(raw.reminder_lead_minutes);
    if (raw.frequency) {
      payload.recurrence = {
        frequency: raw.frequency,
        interval: Number(raw.interval || 1),
        ends_on: raw.ends_on || null,
      };
    }
    const scope = series && window.confirm("Apply this update to the entire recurring series? Select Cancel for this occurrence only.")
      ? "series"
      : "occurrence";
    try {
      await api(task ? `/tasks/${task.id}/${toQuery({ scope })}` : "/tasks/", {
        method: task ? "PUT" : "POST",
        body: JSON.stringify(payload),
      });
      onSaved();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    const scope = series && window.confirm("Delete the entire recurring series? Select Cancel to remove only this occurrence.")
      ? "series"
      : "occurrence";
    if (!window.confirm("Delete this task?")) return;
    await api(`/tasks/${task.id}/${toQuery({ scope })}`, { method: "DELETE" });
    onSaved();
  }

  return (
    <form className="grid gap-4 sm:grid-cols-2" onSubmit={submit}>
      <Field label="Title"><input defaultValue={task?.title} name="title" required /></Field>
      <Field label="Category">
        <select defaultValue={task?.category || ""} name="category">
          <option value="">No category</option>
          {categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </Field>
      <Field label="Due date"><input defaultValue={task?.due_date || ""} name="due_date" type="date" /></Field>
      <Field label="Due time"><input defaultValue={task?.due_time || ""} name="due_time" type="time" /></Field>
      <Field label="Priority">
        <select defaultValue={task?.priority || "medium"} name="priority">
          <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option>
        </select>
      </Field>
      <Field label="Status">
        <select defaultValue={task?.status || "pending"} name="status">
          <option value="pending">Pending</option><option value="in_progress">In progress</option><option value="completed">Completed</option><option value="cancelled">Cancelled</option>
        </select>
      </Field>
      <Field label="Repeat">
        <select defaultValue={series?.frequency || ""} name="frequency">
          <option value="">Does not repeat</option><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option><option value="yearly">Yearly</option>
        </select>
      </Field>
      <Field label="Repeat interval"><input defaultValue={series?.interval || 1} min="1" name="interval" type="number" /></Field>
      <Field label="Repeat until"><input defaultValue={series?.ends_on || ""} name="ends_on" type="date" /></Field>
      <Field label="Reminder">
        <select defaultValue={task?.reminder?.lead_minutes ?? ""} name="reminder_lead_minutes">
          <option value="">No reminder</option><option value="0">At due time</option><option value="15">15 minutes before</option><option value="60">1 hour before</option><option value="1440">1 day before</option>
        </select>
      </Field>
      <Field label="Description"><textarea className="min-h-24" defaultValue={task?.description} name="description" /></Field>
      {error && <p className="rounded-xl bg-rose-50 p-3 text-sm text-rose-700 sm:col-span-2">{error}</p>}
      <div className="flex flex-wrap gap-2 sm:col-span-2">
        <Button disabled={busy} type="submit">{busy ? "Saving..." : "Save task"}</Button>
        <Button type="button" variant="secondary" onClick={onCancel}>Cancel</Button>
        {task && <Button className="ml-auto" type="button" variant="danger" onClick={remove}>Delete</Button>}
      </div>
    </form>
  );
}
