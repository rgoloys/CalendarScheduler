# Architectural Context: ScheduleFlow

**Document status:** Approved implementation baseline  
**Version:** 1.0  
**Architecture:** ReactJS frontend + Django REST Framework API  

## 1. System Context

```text
Authenticated user
  -> ReactJS frontend
  -> Django REST Framework API
  -> SQLite locally or PostgreSQL in production
```

Background scheduling:

```text
Reminder and recurrence records
  -> Celery Beat every minute in production
  -> Redis broker
  -> Celery worker
  -> Persisted in-app notification
  -> Browser alert while ScheduleFlow is open and permission is granted
```

## 2. Privacy Boundary

ScheduleFlow supports multiple registered personal accounts without collaboration. Every category, event, task, recurrence series, reminder, notification, setting, and activity log belongs to one user.

All API querysets filter by the authenticated user. Linked records are validated against the same owner. Requests for another user's resources return no accessible record.

## 3. Backend Design

The Django `scheduler` app contains:

- Custom email-login user model and one-to-one user settings
- Categories
- Events and tasks
- Recurrence series and persisted editable occurrences
- Reminders and delivered notifications
- Immutable activity logs
- Dashboard and calendar-range queries
- A Celery task and local `process_schedule` management command

Timestamps are stored in UTC. Display and reminder calculations use the account's saved IANA timezone.

## 4. Recurrence Rules

- Frequencies: daily, weekly, monthly, yearly
- Repeat interval: positive integer
- End: optional date
- Generated occurrences: rolling 90-day window plus lazy calendar-range generation
- Edit scope: selected occurrence or entire series
- Delete scope: cancellation marker for one occurrence or deletion of the entire series
- Overrides: preserved during later series refreshes
- Monthly edge behavior: clamp to the final valid day of the month

## 5. API Surface

| Area | Endpoints |
|---|---|
| Authentication | `/api/auth/csrf/`, `/api/auth/register/`, `/api/auth/login/`, `/api/auth/logout/`, `/api/auth/me/` |
| Dashboard | `/api/dashboard/` |
| Calendar | `/api/calendar/?start=YYYY-MM-DD&end=YYYY-MM-DD` |
| Events | `/api/events/`, `/api/events/:id/?scope=occurrence|series` |
| Tasks | `/api/tasks/`, `/api/tasks/:id/`, `/api/tasks/:id/status/` |
| Categories | `/api/categories/` |
| Reminders | `/api/reminders/`, `/api/reminders/:id/snooze/`, `/api/reminders/:id/dismiss/` |
| Notifications | `/api/notifications/?unread=true`, `/api/notifications/:id/read/` |
| Logs | `/api/logs/` read-only |
| Settings | `/api/settings/` |

## 6. Frontend Design

The Vite frontend uses React Router, Tailwind CSS, FullCalendar React, date-fns, Zustand, and Fetch API. It provides:

- Login and registration
- Protected responsive application shell
- Dashboard summaries and quick actions
- FullCalendar day, week, and month views
- Task filters and reusable forms
- Reminder snooze and dismissal
- Read-only activity feed
- Settings, personal categories, themes, and browser-alert preferences

Unread notifications are polled every 30 seconds while the app is open. Closed-tab Web Push is outside version 1.

## 7. Deployment

Local development uses SQLite and the synchronous scheduler command. Production uses:

```text
Internet
  -> Nginx
  -> React static files and Gunicorn
  -> Django REST Framework
  -> PostgreSQL
  -> Redis
  -> Celery worker and Celery Beat
```

Production configuration must use environment variables, secure cookies, trusted origins, SSL, backups, and a process manager.

