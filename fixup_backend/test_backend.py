import os
import json
import unittest
import tempfile
import sqlite3
from app import create_app
from database.db import get_db_connection, init_db
from services.status_service import update_complaint_status, ALLOWED_STATUSES
from services.complaint_service import generate_unique_complaint_id


class FixUpFullBackendTestCase(unittest.TestCase):
    def setUp(self):
        # Create an isolated temporary SQLite database for each test run
        self.temp_db_fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        os.environ["DATABASE_PATH"] = self.temp_db_path

        # Initialize test app with isolated DB
        self.app = create_app(db_path=self.temp_db_path)
        self.client = self.app.test_client()
        self.app.testing = True

    def tearDown(self):
        # Close and remove isolated temporary test DB
        os.close(self.temp_db_fd)
        if os.path.exists(self.temp_db_path):
            os.remove(self.temp_db_path)

    def test_database_tables_created(self):
        """Step 1 Test: Verify Complaints and StatusHistory tables exist and no Users table exists."""
        conn = get_db_connection(self.temp_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row["name"] for row in cursor.fetchall()]
        conn.close()

        self.assertIn("Complaints", tables)
        self.assertIn("StatusHistory", tables)
        self.assertNotIn("Users", tables, "Users table must NOT exist!")

    def test_complaint_submission_and_ml_prediction(self):
        """Step 2 Test: Submit complaint, verify real ML predictions, ID generation and persistence."""
        payload = {"complaint_text": "The Wi-Fi is not working in the hostel."}
        response = self.client.post(
            "/api/complaints",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 201)
        data = response.get_json()

        # Check returned fields
        self.assertIn("complaint_id", data)
        self.assertTrue(data["complaint_id"].startswith("FIX-"))
        self.assertEqual(data["predicted_category"], "IT/Wi-Fi")
        self.assertEqual(data["suggested_department"], "IT Support")
        self.assertIn(data["predicted_priority"], ["High", "Medium", "Low"])
        self.assertEqual(data["current_status"], "Submitted")
        self.assertIn("created_at", data)

        # Check SQLite DB records directly
        conn = get_db_connection(self.temp_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Complaints WHERE complaint_id = ?", (data["complaint_id"],))
        c_row = cursor.fetchone()
        self.assertIsNotNone(c_row)
        self.assertEqual(c_row["current_status"], "Submitted")

        # Check StatusHistory initial record
        cursor.execute("SELECT * FROM StatusHistory WHERE complaint_id = ?", (data["complaint_id"],))
        h_rows = cursor.fetchall()
        self.assertEqual(len(h_rows), 1)
        self.assertIsNone(h_rows[0]["old_status"])
        self.assertEqual(h_rows[0]["new_status"], "Submitted")
        conn.close()

    def test_complaint_tracking_by_id(self):
        """Step 3 Test: Track complaint by unique ID without login."""
        # Submit a complaint first
        sub_resp = self.client.post(
            "/api/complaints",
            data=json.dumps({"complaint_text": "A campus bus has reported brake failure while in service."}),
            content_type="application/json"
        )
        complaint_id = sub_resp.get_json()["complaint_id"]

        # Track complaint
        track_resp = self.client.get(f"/api/complaints/{complaint_id}")
        self.assertEqual(track_resp.status_code, 200)
        data = track_resp.get_json()

        self.assertEqual(data["complaint_id"], complaint_id)
        self.assertEqual(data["complaint_text"], "A campus bus has reported brake failure while in service.")
        self.assertEqual(data["predicted_category"], "Transport")
        self.assertEqual(data["suggested_department"], "Transport Department")
        self.assertEqual(data["predicted_priority"], "High")
        self.assertEqual(data["current_status"], "Submitted")
        self.assertIn("submission_date", data)
        self.assertEqual(len(data["status_history"]), 1)
        self.assertEqual(data["status_history"][0]["new_status"], "Submitted")

        # Test tracking non-existent ID
        not_found_resp = self.client.get("/api/complaints/FIX-99999999-XXXX")
        self.assertEqual(not_found_resp.status_code, 404)
        self.assertIn("error", not_found_resp.get_json())

    def test_complaint_history_list(self):
        """Step 4 Test: Retrieve complaint list for public view."""
        self.client.post(
            "/api/complaints",
            data=json.dumps({"complaint_text": "Several classroom lights are not working."}),
            content_type="application/json"
        )
        self.client.post(
            "/api/complaints",
            data=json.dumps({"complaint_text": "Water is leaking onto electrical equipment in a classroom."}),
            content_type="application/json"
        )

        resp = self.client.get("/api/complaints")
        self.assertEqual(resp.status_code, 200)
        complaints = resp.get_json()
        self.assertEqual(len(complaints), 2)
        for c in complaints:
            self.assertIn("complaint_id", c)
            self.assertIn("category", c)
            self.assertIn("priority", c)
            self.assertIn("current_status", c)
            self.assertIn("submission_date", c)

    def test_dashboard_summary_metrics(self):
        """Step 5 Test: Dashboard summary calculated from actual SQLite records."""
        # 1. Initially empty
        resp0 = self.client.get("/api/dashboard/summary")
        self.assertEqual(resp0.status_code, 200)
        data0 = resp0.get_json()
        self.assertEqual(data0["total_complaints"], 0)
        self.assertEqual(data0["pending_complaints"], 0)
        self.assertEqual(data0["resolved_complaints"], 0)

        # 2. Add complaints
        r1 = self.client.post("/api/complaints", json={"complaint_text": "The hostel Wi-Fi is not working."})
        r2 = self.client.post("/api/complaints", json={"complaint_text": "Broken tiles are creating an uneven surface in the corridor."})
        r3 = self.client.post("/api/complaints", json={"complaint_text": "The library printer is repeatedly producing errors."})

        c1_id = r1.get_json()["complaint_id"]
        c2_id = r2.get_json()["complaint_id"]

        # Update c1 to Resolved and c2 to Under Review via backend status service
        conn = get_db_connection(self.temp_db_path)
        update_complaint_status(c1_id, "Resolved", "Repaired router", conn)
        update_complaint_status(c2_id, "Under Review", "Inspection assigned", conn)
        conn.close()

        # 3. Query dashboard summary again
        resp1 = self.client.get("/api/dashboard/summary")
        self.assertEqual(resp1.status_code, 200)
        data1 = resp1.get_json()

        self.assertEqual(data1["total_complaints"], 3)
        self.assertEqual(data1["resolved_complaints"], 1)
        self.assertEqual(data1["pending_complaints"], 2)  # c2 (Under Review) + c3 (Submitted)
        self.assertIn("category_wise_counts", data1)
        self.assertIn("priority_wise_counts", data1)
        self.assertEqual(len(data1["recent_complaints"]), 3)

    def test_controlled_status_management(self):
        """Step 6 Test: Controlled status service transitions and validation."""
        sub = self.client.post("/api/complaints", json={"complaint_text": "A heavy bookshelf is unstable and may fall."})
        cid = sub.get_json()["complaint_id"]

        conn = get_db_connection(self.temp_db_path)

        # Test valid transition
        res = update_complaint_status(cid, "In Progress", "Carpentry team dispatched", conn)
        self.assertEqual(res["old_status"], "Submitted")
        self.assertEqual(res["new_status"], "In Progress")

        # Test invalid status rejected
        with self.assertRaises(ValueError):
            update_complaint_status(cid, "AutoCompletedByAI", "AI claimed fixed", conn)

        # Verify tracking reflects the transition and history
        track = self.client.get(f"/api/complaints/{cid}").get_json()
        self.assertEqual(track["current_status"], "In Progress")
        self.assertEqual(len(track["status_history"]), 2)
        self.assertEqual(track["status_history"][0]["new_status"], "Submitted")
        self.assertEqual(track["status_history"][1]["old_status"], "Submitted")
        self.assertEqual(track["status_history"][1]["new_status"], "In Progress")
        self.assertEqual(track["status_history"][1]["remarks"], "Carpentry team dispatched")

        conn.close()

    def test_input_validation(self):
        """Step 8 Test: Negative cases and input validation."""
        # Empty text
        r1 = self.client.post("/api/complaints", json={"complaint_text": ""})
        self.assertEqual(r1.status_code, 400)

        # Whitespace text
        r2 = self.client.post("/api/complaints", json={"complaint_text": "    "})
        self.assertEqual(r2.status_code, 400)

        # Missing field
        r3 = self.client.post("/api/complaints", json={"message": "hello"})
        self.assertEqual(r3.status_code, 400)

        # Non-string
        r4 = self.client.post("/api/complaints", json={"complaint_text": 12345})
        self.assertEqual(r4.status_code, 400)

        # Non-JSON
        r5 = self.client.post("/api/complaints", data="plain string", content_type="text/plain")
        self.assertEqual(r5.status_code, 400)

    def test_backward_compatibility(self):
        """Verify existing /api/health and /api/predict endpoints still work."""
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertTrue(health.get_json()["models_loaded"])

        predict = self.client.post(
            "/api/predict",
            json={"complaint_text": "The hostel Wi-Fi is not working."}
        )
        self.assertEqual(predict.status_code, 200)
        self.assertEqual(predict.get_json()["predicted_category"], "IT/Wi-Fi")


if __name__ == "__main__":
    unittest.main()
