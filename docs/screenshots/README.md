# Visual verification notes

No screenshots are committed yet. Use this checklist for a reproducible visual check after starting Flask with `python backend\app.py`:

1. Open `http://127.0.0.1:5000/` at desktop width. Confirm the shared sidebar, four dashboard metrics, progress bar, and upcoming task rows render from the seeded API data.
2. Open `/tasks.html`. Confirm search, status/project filters, task count, edit/delete controls, and the New task dialog are visible. Submit an empty title to confirm browser validation; then create, edit, filter, and delete a task.
3. Open `/projects.html`. Confirm four project cards show their task totals and sample tasks; follow a project link to its filtered task list.
4. Repeat at a narrow mobile viewport (about 375 px wide). Confirm the navigation becomes a compact top row, project cards stack, task controls remain usable, and there is no horizontal page overflow.
5. Stop the Flask server and reload a page. Confirm the frontend displays a readable API connection error rather than silently showing stale or empty data.

The Pages build is static. Its initial API URL is a placeholder until a separately hosted backend is configured in `docs/config.js`.
