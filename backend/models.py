import sqlite3
from contextlib import contextmanager
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE = ROOT_DIR / "database" / "tasks.db"
SCHEMA_FILE = ROOT_DIR / "database" / "schema.sql"


def connect(database=DEFAULT_DATABASE):
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def transaction(database=DEFAULT_DATABASE):
    connection = connect(database)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database(database=DEFAULT_DATABASE):
    Path(database).parent.mkdir(parents=True, exist_ok=True)
    with transaction(database) as connection:
        connection.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
        category_count = connection.execute(
            "SELECT COUNT(*) FROM categories"
        ).fetchone()[0]
        if category_count == 0:
            categories = [
                ("Product", "#7057ff"),
                ("Design", "#d65db1"),
                ("Engineering", "#16876c"),
                ("Personal", "#d28b26"),
            ]
            connection.executemany(
                "INSERT INTO categories (name, color) VALUES (?, ?)", categories
            )
        task_count = connection.execute(
            "SELECT COUNT(*) FROM tasks"
        ).fetchone()[0]
        if task_count == 0:
            tasks = [
                ("Finalize onboarding flow", "Review the welcome screens and confirm the first-run checklist.", "in_progress", "high", "2026-12-08", 1),
                ("Map Q1 product goals", "Turn the planning notes into three measurable outcomes.", "todo", "high", "2026-12-10", 1),
                ("Audit the component library", "Check buttons, fields, and empty states for consistency.", "todo", "medium", "2026-12-12", 2),
                ("Prepare dashboard wireframes", "Share desktop and mobile dashboard concepts for review.", "in_progress", "medium", "2026-12-09", 2),
                ("Add task filtering endpoint", "Support status, category, and search query parameters.", "todo", "high", "2026-12-07", 3),
                ("Write API integration tests", "Cover task creation, updates, validation, and deletion.", "todo", "medium", "2026-12-14", 3),
                ("Document local setup", "Explain how to install dependencies and start Flask.", "done", "low", "2026-12-03", 3),
                ("Organize weekly priorities", "Choose the three most important personal tasks.", "todo", "low", "2026-12-11", 4),
                ("Review accessibility labels", "Verify form labels, focus states, and keyboard navigation.", "todo", "medium", "2026-12-13", 2),
                ("Polish mobile navigation", "Test the header and task list at narrow widths.", "in_progress", "medium", "2026-12-06", 1),
                ("Set up static Pages build", "Publish the frontend from the docs directory.", "todo", "high", "2026-12-15", 3),
                ("Celebrate the first release", "Take a proper break after the launch checklist is done.", "done", "low", "2026-12-02", 4),
            ]
            connection.executemany(
                """INSERT INTO tasks
                   (title, description, status, priority, due_date, category_id)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                tasks,
            )


def row_to_dict(row):
    return dict(row) if row is not None else None
