# ScheduleFlow Linux VM Deployment

## Services

Install Nginx, PostgreSQL, Redis, Python 3.12, and Node.js. Create a dedicated `scheduleflow` system account and deploy the repository under `/srv/scheduleflow`.

Create `backend/.env` with production values:

```dotenv
DJANGO_SECRET_KEY=replace-with-a-long-random-value
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=scheduleflow.example.com
CORS_ALLOWED_ORIGINS=https://scheduleflow.example.com
CSRF_TRUSTED_ORIGINS=https://scheduleflow.example.com
DATABASE_URL=postgresql://scheduleflow:password@127.0.0.1:5432/scheduleflow
CELERY_BROKER_URL=redis://127.0.0.1:6379/0
CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/1
CELERY_TASK_ALWAYS_EAGER=False
DJANGO_SECURE_SSL_REDIRECT=True
DJANGO_SECURE_HSTS_SECONDS=31536000
```

Build the frontend with `npm ci && npm run build`, collect static files, and run migrations before starting services:

```bash
cd /srv/scheduleflow/backend
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
```

## Processes

Use a process manager such as systemd to keep these commands running:

```bash
/srv/scheduleflow/backend/.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000
/srv/scheduleflow/backend/.venv/bin/celery -A config worker --loglevel=INFO
/srv/scheduleflow/backend/.venv/bin/celery -A config beat --loglevel=INFO
```

Configure Nginx to serve `frontend/dist`, proxy `/api/` and `/admin/` to Gunicorn, and terminate HTTPS. Restrict PostgreSQL and Redis to local access. Enable firewall rules, automatic security updates, log rotation, monitored backups, and regular restore testing.
