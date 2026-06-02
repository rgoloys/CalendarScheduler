import { useEffect, useRef, useState } from "react";
import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import interactionPlugin from "@fullcalendar/interaction";
import timeGridPlugin from "@fullcalendar/timegrid";

import { api, toQuery } from "../api";
import EventForm from "../components/EventForm";
import PageHeader from "../components/PageHeader";
import { Button, Card, Modal } from "../components/ui";

export default function CalendarPage() {
  const calendar = useRef();
  const [categories, setCategories] = useState([]);
  const [defaultView, setDefaultView] = useState(null);
  const [selected, setSelected] = useState(null);
  const [defaults, setDefaults] = useState({});

  useEffect(() => {
    Promise.all([api("/categories/"), api("/settings/")]).then(([categoryItems, settings]) => {
      setCategories(categoryItems);
      setDefaultView(settings.default_calendar_view);
    });
  }, []);

  async function loadEvents(info, success, failure) {
    try {
      const data = await api(`/calendar/${toQuery({ start: info.startStr, end: info.endStr })}`);
      success([
        ...data.events.map((event) => ({
          id: `event:${event.id}`,
          title: event.title,
          start: event.start_datetime,
          end: event.end_datetime,
          color: event.color,
          extendedProps: { kind: "event", item: event },
        })),
        ...data.tasks.map((task) => ({
          id: `task:${task.id}`,
          title: `Task: ${task.title}`,
          start: task.due_time ? `${task.due_date}T${task.due_time}` : task.due_date,
          allDay: !task.due_time,
          color: "#90A1B9",
          extendedProps: { kind: "task" },
        })),
      ]);
    } catch (error) {
      failure(error);
    }
  }

  function refresh() {
    setSelected(null);
    calendar.current?.getApi().refetchEvents();
  }

  function openCreate(selection) {
    setDefaults({
      start: selection?.start || new Date(),
      end: selection?.end || new Date(Date.now() + 60 * 60 * 1000),
    });
    setSelected({});
  }

  return (
    <>
      <PageHeader
        eyebrow="Calendar"
        title="Plan your time"
        description="Switch between day, week, and month views. Due-date tasks appear alongside your events."
        actions={<Button onClick={() => openCreate()}>Add event</Button>}
      />
      <Card className="overflow-x-auto">
        <div className="min-w-[760px]">
          {defaultView ? <FullCalendar
            editable={false}
            events={loadEvents}
            headerToolbar={{ left: "prev,next today", center: "title", right: "dayGridMonth,timeGridWeek,timeGridDay" }}
            initialView={defaultView}
            plugins={[dayGridPlugin, timeGridPlugin, interactionPlugin]}
            ref={calendar}
            select={(selection) => openCreate(selection)}
            selectable
            eventClick={({ event }) => {
              if (event.extendedProps.kind === "event") setSelected(event.extendedProps.item);
            }}
          /> : <p className="text-sm text-slate-500">Loading calendar...</p>}
        </div>
      </Card>
      {selected && (
        <Modal title={selected.id ? "Edit event" : "Add event"} onClose={() => setSelected(null)}>
          <EventForm categories={categories} defaults={defaults} event={selected.id ? selected : null} onCancel={() => setSelected(null)} onSaved={refresh} />
        </Modal>
      )}
    </>
  );
}
