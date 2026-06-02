from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import (
    ActivityLog,
    Event,
    Notification,
    RecurrenceSeries,
    Reminder,
    Task,
)

ROLLING_WINDOW_DAYS = 90
DATE_ONLY_TASK_TIME = time(9, 0)


def log_action(user, action_type, description, entity=None):
    return ActivityLog.objects.create(
        user=user,
        action_type=action_type,
        entity_type=entity.__class__.__name__.lower() if entity else "",
        entity_id=entity.pk if entity else None,
        description=description,
    )


def user_zone(user):
    try:
        return ZoneInfo(user.profile_settings.timezone)
    except (ZoneInfoNotFoundError, AttributeError):
        return ZoneInfo("UTC")


def calculate_trigger_at(item, lead_minutes):
    if isinstance(item, Event):
        target_at = item.start_datetime
    else:
        if not item.due_date:
            raise ValueError("A task needs a due date before a reminder can be added.")
        target_at = datetime.combine(item.due_date, item.due_time or DATE_ONLY_TASK_TIME, user_zone(item.user))
    return target_at - timedelta(minutes=lead_minutes)


def set_item_reminder(item, lead_minutes):
    model = Event if isinstance(item, Event) else Task
    field = "event" if model is Event else "task"
    if lead_minutes is None:
        Reminder.objects.filter(**{field: item}).delete()
        return None
    trigger_at = calculate_trigger_at(item, lead_minutes)
    reminder, _ = Reminder.objects.update_or_create(
        **{field: item},
        defaults={
            "user": item.user,
            "lead_minutes": lead_minutes,
            "trigger_at": trigger_at,
            "status": Reminder.Status.PENDING,
            "snoozed_until": None,
        },
    )
    return reminder


def recurrence_dates(series, range_start, range_end):
    index = 0
    while index < 10000:
        if series.frequency == RecurrenceSeries.Frequency.DAILY:
            occurrence = series.starts_on + timedelta(days=index * series.interval)
        elif series.frequency == RecurrenceSeries.Frequency.WEEKLY:
            occurrence = series.starts_on + timedelta(weeks=index * series.interval)
        elif series.frequency == RecurrenceSeries.Frequency.MONTHLY:
            occurrence = series.starts_on + relativedelta(months=index * series.interval)
        else:
            occurrence = series.starts_on + relativedelta(years=index * series.interval)
        if occurrence > range_end or (series.ends_on and occurrence > series.ends_on):
            break
        if occurrence >= range_start:
            yield occurrence
        index += 1


def _event_payload(event, reminder_lead_minutes=None):
    zone = user_zone(event.user)
    local_start = event.start_datetime.astimezone(zone)
    return {
        "title": event.title,
        "description": event.description,
        "location": event.location,
        "category_id": event.category_id,
        "color": event.color,
        "start_time": local_start.time().isoformat(),
        "duration_minutes": int((event.end_datetime - event.start_datetime).total_seconds() / 60),
        "reminder_lead_minutes": reminder_lead_minutes,
    }


def _task_payload(task, reminder_lead_minutes=None):
    return {
        "title": task.title,
        "description": task.description,
        "priority": task.priority,
        "category_id": task.category_id,
        "due_time": task.due_time.isoformat() if task.due_time else None,
        "reminder_lead_minutes": reminder_lead_minutes,
    }


def reminder_lead(item):
    try:
        return item.reminder.lead_minutes
    except Reminder.DoesNotExist:
        return None


def _validate_recurrence(recurrence, starts_on):
    if not recurrence:
        return None
    frequency = recurrence.get("frequency")
    if frequency not in RecurrenceSeries.Frequency.values:
        return None
    interval = int(recurrence.get("interval", 1))
    if interval < 1:
        raise ValueError("Repeat interval must be at least one.")
    ends_on = recurrence.get("ends_on")
    if isinstance(ends_on, str) and ends_on:
        ends_on = date.fromisoformat(ends_on)
    if ends_on and ends_on < starts_on:
        raise ValueError("Recurrence end must not precede its start.")
    return {"frequency": frequency, "interval": interval, "ends_on": ends_on}


@transaction.atomic
def configure_event(event, recurrence=None, reminder_lead_minutes=None):
    set_item_reminder(event, reminder_lead_minutes)
    recurrence = _validate_recurrence(recurrence, event.start_datetime.astimezone(user_zone(event.user)).date())
    if not recurrence:
        return event
    series = RecurrenceSeries.objects.create(
        user=event.user,
        target_type=RecurrenceSeries.TargetType.EVENT,
        starts_on=event.start_datetime.astimezone(user_zone(event.user)).date(),
        base_payload=_event_payload(event, reminder_lead_minutes),
        **recurrence,
    )
    event.series = series
    event.occurrence_date = series.starts_on
    event.save(update_fields=["series", "occurrence_date", "updated_at"])
    materialize_series(series, series.starts_on, series.starts_on + timedelta(days=ROLLING_WINDOW_DAYS))
    return event


@transaction.atomic
def configure_task(task, recurrence=None, reminder_lead_minutes=None):
    set_item_reminder(task, reminder_lead_minutes)
    if not recurrence:
        return task
    if not task.due_date:
        raise ValueError("A recurring task requires a due date.")
    recurrence = _validate_recurrence(recurrence, task.due_date)
    if not recurrence:
        return task
    series = RecurrenceSeries.objects.create(
        user=task.user,
        target_type=RecurrenceSeries.TargetType.TASK,
        starts_on=task.due_date,
        base_payload=_task_payload(task, reminder_lead_minutes),
        **recurrence,
    )
    task.series = series
    task.occurrence_date = series.starts_on
    task.save(update_fields=["series", "occurrence_date", "updated_at"])
    materialize_series(series, series.starts_on, series.starts_on + timedelta(days=ROLLING_WINDOW_DAYS))
    return task


def _event_values(series, occurrence):
    payload = series.base_payload
    zone = user_zone(series.user)
    start = datetime.combine(occurrence, time.fromisoformat(payload["start_time"]), zone)
    return {
        "user": series.user,
        "title": payload["title"],
        "description": payload.get("description", ""),
        "location": payload.get("location", ""),
        "category_id": payload.get("category_id"),
        "color": payload.get("color", "#38BDF8"),
        "start_datetime": start,
        "end_datetime": start + timedelta(minutes=payload["duration_minutes"]),
    }


def _task_values(series, occurrence):
    payload = series.base_payload
    return {
        "user": series.user,
        "title": payload["title"],
        "description": payload.get("description", ""),
        "priority": payload.get("priority", Task.Priority.MEDIUM),
        "category_id": payload.get("category_id"),
        "due_date": occurrence,
        "due_time": time.fromisoformat(payload["due_time"]) if payload.get("due_time") else None,
    }


@transaction.atomic
def materialize_series(series, range_start, range_end):
    model = Event if series.target_type == RecurrenceSeries.TargetType.EVENT else Task
    values_builder = _event_values if model is Event else _task_values
    for occurrence in recurrence_dates(series, range_start, range_end):
        item, created = model.objects.get_or_create(
            series=series,
            occurrence_date=occurrence,
            defaults=values_builder(series, occurrence),
        )
        if created:
            lead = series.base_payload.get("reminder_lead_minutes")
            set_item_reminder(item, lead)
            log_action(series.user, f"{series.target_type}_occurrence_generated", f"Generated {item.title}.", item)


def materialize_user_series(user, range_start, range_end):
    series_list = RecurrenceSeries.objects.filter(user=user, starts_on__lte=range_end).filter(
        Q(ends_on__isnull=True) | Q(ends_on__gte=range_start)
    )
    for series in series_list:
        materialize_series(series, range_start, range_end)


def _refresh_event_from_series(event):
    values = _event_values(event.series, event.occurrence_date)
    for key, value in values.items():
        if key != "user":
            setattr(event, key, value)
    event.save()
    set_item_reminder(event, event.series.base_payload.get("reminder_lead_minutes"))


def _refresh_task_from_series(task):
    values = _task_values(task.series, task.occurrence_date)
    for key, value in values.items():
        if key != "user":
            setattr(task, key, value)
    if task.status not in {Task.Status.COMPLETED, Task.Status.CANCELLED}:
        task.status = Task.Status.PENDING
    task.save()
    set_item_reminder(task, task.series.base_payload.get("reminder_lead_minutes"))


@transaction.atomic
def update_entire_series(item, recurrence=None, reminder_lead_minutes=None):
    series = item.series
    if not series:
        return
    if recurrence:
        cleaned = _validate_recurrence(recurrence, series.starts_on)
        if cleaned:
            for field, value in cleaned.items():
                setattr(series, field, value)
    series.base_payload = (
        _event_payload(item, reminder_lead_minutes)
        if isinstance(item, Event)
        else _task_payload(item, reminder_lead_minutes)
    )
    series.full_clean()
    series.save()
    refresh = _refresh_event_from_series if isinstance(item, Event) else _refresh_task_from_series
    for occurrence in type(item).objects.filter(series=series, is_override=False, is_cancelled=False):
        refresh(occurrence)
    materialize_series(series, timezone.localdate(), timezone.localdate() + timedelta(days=ROLLING_WINDOW_DAYS))


@transaction.atomic
def delete_item(item, scope="occurrence"):
    if item.series_id and scope == "series":
        log_action(item.user, f"{item.series.target_type}_series_deleted", f"Deleted series for {item.title}.", item)
        item.series.delete()
    elif item.series_id:
        item.is_cancelled = True
        item.save(update_fields=["is_cancelled", "updated_at"])
        if isinstance(item, Event):
            Reminder.objects.filter(event=item).delete()
        else:
            Reminder.objects.filter(task=item).delete()
        log_action(item.user, f"{item.series.target_type}_occurrence_cancelled", f"Cancelled {item.title}.", item)
    else:
        log_action(item.user, f"{item.__class__.__name__.lower()}_deleted", f"Deleted {item.title}.", item)
        item.delete()


def process_due_reminders(now=None):
    now = now or timezone.now()
    due = Reminder.objects.filter(
        Q(status=Reminder.Status.PENDING, trigger_at__lte=now)
        | Q(status=Reminder.Status.SNOOZED, snoozed_until__lte=now)
    ).select_related("event", "task", "user")
    count = 0
    for reminder in due:
        item = reminder.event or reminder.task
        if not item or item.is_cancelled:
            reminder.status = Reminder.Status.DISMISSED
            reminder.save(update_fields=["status", "updated_at"])
            continue
        item_type = Notification.Type.EVENT if reminder.event_id else Notification.Type.TASK
        Notification.objects.create(
            user=reminder.user,
            reminder=reminder,
            title=f"{item.title} reminder",
            message=f"{item.title} is coming up.",
            type=item_type,
        )
        reminder.status = Reminder.Status.SENT
        reminder.save(update_fields=["status", "updated_at"])
        log_action(reminder.user, "reminder_triggered", f"Triggered reminder for {item.title}.", reminder)
        count += 1
    return count


def update_overdue_tasks(now=None):
    now = now or timezone.now()
    count = 0
    candidates = Task.objects.filter(
        status__in=[Task.Status.PENDING, Task.Status.IN_PROGRESS], due_date__isnull=False, is_cancelled=False
    ).select_related("user", "user__profile_settings")
    for task in candidates:
        zone_now = now.astimezone(user_zone(task.user))
        due_at = datetime.combine(task.due_date, task.due_time or time.max, zone_now.tzinfo)
        if due_at < zone_now:
            task.status = Task.Status.OVERDUE
            task.save(update_fields=["status", "updated_at"])
            log_action(task.user, "task_overdue", f"Marked {task.title} as overdue.", task)
            count += 1
    return count


def process_schedule():
    today = timezone.localdate()
    for series in RecurrenceSeries.objects.all():
        materialize_series(series, today, today + timedelta(days=ROLLING_WINDOW_DAYS))
    return {"reminders": process_due_reminders(), "overdue_tasks": update_overdue_tasks()}
