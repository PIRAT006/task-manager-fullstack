import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import app
from models import initialize_database, transaction


class TaskApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.database = str(Path(self.temp_directory.name) / "test.sqlite")
        self.original_database = app.config["DATABASE"]
        app.config["DATABASE"] = self.database
        initialize_database(self.database)
        self.client = app.test_client()

    def tearDown(self):
        app.config["DATABASE"] = self.original_database
        self.temp_directory.cleanup()

    def test_seed_data_has_related_categories_and_tasks(self):
        with transaction(self.database) as connection:
            category_count = connection.execute(
                "SELECT COUNT(*) FROM categories"
            ).fetchone()[0]
            task_count = connection.execute(
                "SELECT COUNT(*) FROM tasks"
            ).fetchone()[0]
            orphan_count = connection.execute(
                """SELECT COUNT(*) FROM tasks t
                   LEFT JOIN categories c ON c.id = t.category_id
                   WHERE c.id IS NULL"""
            ).fetchone()[0]
        self.assertEqual(category_count, 4)
        self.assertEqual(task_count, 12)
        self.assertEqual(orphan_count, 0)

    def test_create_update_filter_and_delete_task(self):
        task = {
            "title": "Ship the task manager",
            "description": "Complete the CRUD workflow",
            "status": "todo",
            "priority": "high",
            "due_date": "2026-12-20",
            "category_id": 3,
        }
        created = self.client.post("/api/tasks", json=task)
        self.assertEqual(created.status_code, 201)
        task_id = created.get_json()["id"]

        updated = self.client.patch(
            f"/api/tasks/{task_id}", json={"status": "done"}
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["status"], "done")

        filtered = self.client.get("/api/tasks?status=done&search=Ship")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual([item["id"] for item in filtered.get_json()], [task_id])

        deleted = self.client.delete(f"/api/tasks/{task_id}")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/api/tasks/{task_id}").status_code, 404)

    def test_validation_and_missing_task_errors_are_json(self):
        invalid = self.client.post(
            "/api/tasks",
            json={
                "title": " ",
                "status": "blocked",
                "priority": "medium",
                "category_id": 1,
            },
        )
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("error", invalid.get_json())
        self.assertEqual(self.client.put("/api/tasks/9999", json={}).status_code, 400)
        self.assertEqual(self.client.get("/api/tasks/9999").status_code, 404)

    def test_category_foreign_key_and_cors(self):
        with patch.dict(
            "os.environ", {"FRONTEND_ORIGINS": "https://pirat006.github.io"}
        ):
            response = self.client.post(
                "/api/tasks",
                headers={"Origin": "https://pirat006.github.io"},
                json={
                    "title": "Invalid relation",
                    "status": "todo",
                    "priority": "low",
                    "category_id": 9999,
                },
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.headers["Access-Control-Allow-Origin"],
            "https://pirat006.github.io",
        )

    def test_health_summary_and_frontend_home(self):
        self.assertEqual(self.client.get("/api/health").get_json()["status"], "ok")
        summary = self.client.get("/api/summary").get_json()
        self.assertEqual(summary["total"], 12)
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        home.close()


if __name__ == "__main__":
    unittest.main()
