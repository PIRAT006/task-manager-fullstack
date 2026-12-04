# Taskflow — Full-Stack Task Manager

A responsive task-management app built with HTML5, CSS3, vanilla JavaScript, Python Flask, and SQLite. It includes a dashboard, task manager, and project overview, backed by a JSON REST API.

## Live links

- **GitHub repository:** [PIRAT006/task-manager-fullstack](https://github.com/PIRAT006/task-manager-fullstack)
- **GitHub Pages frontend:** [Open Taskflow](https://PIRAT006.github.io/task-manager-fullstack/)
- **Backend API:** run locally at `http://127.0.0.1:5000/api`; a separately hosted API URL can be configured for Pages.

> GitHub Pages serves static files only. It cannot run Flask or SQLite. The Pages frontend will show a clear connection error until `TASK_API_BASE_URL` points to a separately deployed backend.

## Features

- **Overview:** task totals, progress, completion rate, and upcoming deadlines.
- **My tasks:** create, read, edit, filter, search, and delete tasks; client and server validation.
- **Projects:** project-level task counts and progress summaries.
- Responsive shared navigation and layout, accessible form labels, keyboard-focus states, and helpful API error messages.
- Fetch API client with a configurable API base URL.
- SQLite tables for tasks and categories with primary keys, a foreign key, validation constraints, and indexes.
- REST endpoints for health, summary, category listing, and task CRUD.
- Four seeded projects and twelve example tasks (sixteen records total).

## Requirements

- Python 3.10 or later
- pip

## Run locally

From the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python backend\app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). Flask serves the frontend and API on the same origin; the first start creates `database/tasks.db` and seeds the sample data. The SQLite database is intentionally ignored by Git.

To serve only the frontend separately, use any static file server and set `window.TASK_API_BASE_URL` in `frontend/config.js` to the Flask API base URL, such as `http://127.0.0.1:5000/api`. Add the frontend origin to `FRONTEND_ORIGINS` in `.env` for cross-origin requests. Restart Flask after changing `.env`.

## REST API

All task and category endpoints return JSON. Errors have the shape `{"error": "Readable explanation."}`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/summary` | Dashboard counts and upcoming tasks |
| GET | `/api/categories` | Categories with task counts |
| GET | `/api/tasks` | List tasks; supports `status`, `category_id`, and `search` filters |
| POST | `/api/tasks` | Create a task |
| GET | `/api/tasks/{id}` | Read one task |
| PUT | `/api/tasks/{id}` | Replace task fields |
| PATCH | `/api/tasks/{id}` | Update supplied task fields |
| DELETE | `/api/tasks/{id}` | Delete a task |

Example:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/tasks
```

## Database

`database/schema.sql` defines `categories` and `tasks`. Every task references a category through `tasks.category_id → categories.id`; foreign-key enforcement is enabled by SQLite on each connection. `backend/models.py` initializes this schema and seeds the four categories and twelve tasks when the database is empty.

## GitHub Pages

The static site is mirrored in `docs/`, including `.nojekyll`. Repository settings should use **Deploy from a branch → `main` → `/docs`**.

To connect Pages to a live API:

1. Deploy the Flask API and SQLite database to a Python-capable host. A persistent volume is required if the host's filesystem is ephemeral; GitHub Pages itself cannot host the API or database.
2. Set `FRONTEND_ORIGINS` on the API host to `https://pirat006.github.io`.
3. Edit `docs/config.js` and set `window.TASK_API_BASE_URL` to the deployed API base URL ending in `/api`.
4. Commit and push the config change; GitHub Pages will publish the updated static frontend.

The `your-backend.example.com` value in the frontend is deliberately a placeholder, not a working backend deployment.

## Tests

```powershell
python -m unittest discover -s backend -v
```

The tests use temporary SQLite databases and cover seeded relational data, CRUD, filtering, validation, foreign-key errors, CORS, summary, health, and frontend serving.

## Visual verification

See [`docs/screenshots/README.md`](docs/screenshots/README.md) for a screen-by-screen visual verification checklist. The app can be checked locally at the three routes `/`, `/tasks.html`, and `/projects.html` after starting Flask.

## Project structure

```text
backend/
  app.py
  models.py
  test_app.py
database/
  schema.sql
docs/                  # GitHub Pages copy of the static frontend
  screenshots/
frontend/
  api.js
  app.js
  config.js
  index.html
  projects.html
  styles.css
  tasks.html
.env.example
.gitignore
requirements.txt
```
