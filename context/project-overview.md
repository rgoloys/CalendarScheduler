# Project Overview: ScheduleFlow

**Document status:** Approved implementation baseline  
**Version:** 1.0  
**System type:** Full-stack ReactJS + Django REST Framework web system  
**Implementation status:** In development  

## 1. Summary

ScheduleFlow is a personal calendar scheduler and task-management web system. Registered users receive isolated personal workspaces. Events, tasks, reminders, notifications, settings, categories, and activity logs are private to the authenticated account.

ScheduleFlow combines:

- Calendar scheduling with day, week, and month views
- Task and to-do management
- Due-date tasks inside the calendar
- Recurring events and recurring tasks
- In-app reminders and app-open browser notifications
- Read-only personal activity logs
- Light and dark themes

## 2. Approved Technology

| Layer | Decision |
|---|---|
| Frontend | ReactJS, JavaScript, Vite, Tailwind CSS |
| Calendar UI | FullCalendar React |
| Date handling | date-fns |
| State management | Zustand |
| API client | Fetch API |
| Backend | Django REST Framework |
| Authentication | Django session authentication with CSRF protection |
| Local database | SQLite |
| Production database | PostgreSQL |
| Background jobs | Celery with Redis in production |
| Deployment | Linux VM, Nginx, Gunicorn, PostgreSQL, Redis, Celery worker, Celery Beat |

## 3. Version 1 Features

### Authentication and Privacy

- Registration, login, logout, protected routes, and persisted sessions
- Strict account ownership filtering for every saved resource
- Profile preferences managed inside Settings

### Calendar and Tasks

- Event and task create, view, update, and delete actions
- Reusable personal categories with colors
- Task completion, priorities, statuses, and filters
- Due-date tasks displayed on the calendar
- Day, week, and month calendar views

### Recurrence

- Daily, weekly, monthly, and yearly recurrence
- Editable occurrences and entire-series updates
- Cancelled occurrence markers that prevent regeneration
- Rolling 90-day occurrence generation with lazy calendar-range materialization
- Month-end clamping, such as January 31 repeating on February 28 or 29

### Reminders and Notifications

- One lead-time reminder per event or task
- A 09:00 reminder reference time for date-only tasks
- In-app alerts and browser notifications while ScheduleFlow is open
- Snooze, dismiss, and reminder history
- Read-only personal activity logs

## 4. Routes

`/` redirects to `/dashboard` or `/login`. Version 1 includes:

- `/register`
- `/login`
- `/dashboard`
- `/calendar`
- `/tasks`
- `/reminders`
- `/logs`
- `/settings`

## 5. Design Direction

| Purpose | Color |
|---|---|
| Primary background | `#EFF6FF` |
| Secondary highlight | `#B8E6FE` |
| Tertiary UI color | `#90A1B9` |

The interface uses soft rounded corners, spacious cards, clear calendar blocks, responsive layouts, and dark-mode-compatible components.

## 6. Out of Scope

- Collaboration, shared calendars, and task assignment
- Admin dashboard
- Google Calendar and Outlook Calendar synchronization
- Email and SMS reminders
- Closed-tab Web Push notifications
- Native mobile app
- Payments and AI scheduling automation

## 7. Success Criteria

ScheduleFlow is successful when users can securely manage private events and tasks, view due tasks in the calendar, use recurrence, receive app-open reminders, view activity history, save preferences, switch themes, and deploy the system on the approved Linux VM stack.

