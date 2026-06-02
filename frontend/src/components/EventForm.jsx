import { useState } from "react";

import { api, toQuery } from "../api";
import { Button, Field } from "./ui";

function localDateTime(value) {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export default function EventForm({ event, categories, defaults = {}, onSaved, onCancel }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const series = event?.series;

  async function submit(formEvent) {
    formEvent.preventDefault();
    setBusy(true);
    setError("");
    const raw = Object.fromEntries(new FormData(formEvent.currentTarget));
    const payload = {
      title: raw.title,
      description: raw.description,
      location: raw.location,
      color: raw.color,
      category: raw.category || null,
      start_datetime: new Date(raw.start_datetime).toISOString(),
      end_datetime: new Date(raw.end_datetime).toISOString(),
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
      await api(event ? `/events/${event.id}/${toQuery({ scope })}` : "/events/", {
        method: event ? "PUT" : "POST",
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
    if (!window.confirm("Delete this event?")) return;
    await api(`/events/${event.id}/${toQuery({ scope })}`, { method: "DELETE" });
    onSaved();
  }

  return (
    <form className="grid gap-4 sm:grid-cols-2" onSubmit={submit}>
      <Field label="Title"><input defaultValue={event?.title} name="title" required /></Field>
      <Field label="Category">
        <select defaultValue={event?.category || ""} name="category">
          <option value="">No category</option>
          {categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </Field>
      <Field label="Starts"><input defaultValue={localDateTime(event?.start_datetime || defaults.start)} name="start_datetime" required type="datetime-local" /></Field>
      <Field label="Ends"><input defaultValue={localDateTime(event?.end_datetime || defaults.end)} name="end_datetime" required type="datetime-local" /></Field>
      <Field label="Location"><input defaultValue={event?.location} name="location" /></Field>
      <Field label="Color"><input defaultValue={event?.color || "#38BDF8"} name="color" type="color" /></Field>
      <Field label="Repeat">
        <select defaultValue={series?.frequency || ""} name="frequency">
          <option value="">Does not repeat</option>
          <option value="daily">Daily</option>
          <option value="weekly">Weekly</option>
          <option value="monthly">Monthly</option>
          <option value="yearly">Yearly</option>
        </select>
      </Field>
      <Field label="Repeat interval"><input defaultValue={series?.interval || 1} min="1" name="interval" type="number" /></Field>
      <Field label="Repeat until"><input defaultValue={series?.ends_on || ""} name="ends_on" type="date" /></Field>
      <Field label="Reminder">
        <select defaultValue={event?.reminder?.lead_minutes ?? ""} name="reminder_lead_minutes">
          <option value="">No reminder</option>
          <option value="0">At start time</option>
          <option value="15">15 minutes before</option>
          <option value="60">1 hour before</option>
          <option value="1440">1 day before</option>
        </select>
      </Field>
      <Field label="Description"><textarea className="min-h-24" defaultValue={event?.description} name="description" /></Field>
      {error && <p className="rounded-xl bg-rose-50 p-3 text-sm text-rose-700 sm:col-span-2">{error}</p>}
      <div className="flex flex-wrap gap-2 sm:col-span-2">
        <Button disabled={busy} type="submit">{busy ? "Saving..." : "Save event"}</Button>
        <Button type="button" variant="secondary" onClick={onCancel}>Cancel</Button>
        {event && <Button className="ml-auto" type="button" variant="danger" onClick={remove}>Delete</Button>}
      </div>
    </form>
  );
}
