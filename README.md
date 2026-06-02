# ScheduleFlow

ScheduleFlow is a private personal calendar and task-management web system built with React and Django REST Framework.

## Local Development

### Backend

The included `backend/.venv` was created with the bundled Python 3.12 runtime.

```powershell
cd backend
Copy-Item .env.example .env
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

Run the local synchronous schedule processor whenever reminder and overdue-task checks are needed:

```powershell
.\.venv\Scripts\python.exe manage.py process_schedule
```

### Frontend

```powershell
cd frontend
Copy-Item .env.example .env
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to `http://127.0.0.1:8000`.

## Verification

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test

cd ..\frontend
npm.cmd run build
```

## Production

See [`backend/deploy/VM_DEPLOYMENT.md`](backend/deploy/VM_DEPLOYMENT.md) for the Linux VM checklist and service examples.

