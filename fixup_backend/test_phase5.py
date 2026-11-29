import os
import json
import unittest
import tempfile
from app import create_app
from database.db import get_db_connection
from services.status_service import update_complaint_status
from services.clarity_service import check_complaint_clarity
from services.duplicate_service import find_similar_complaints
from services.vote_service import record_vote, remove_vote, get_community_complaints


class Phase5TestSuite(unittest.TestCase):
    def setUp(self):
        self.temp_db_fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        os.environ["DATABASE_PATH"] = self.temp_db_path
        self.app = create_app(db_path=self.temp_db_path)
        self.client = self.app.test_client()
        self.app.testing = True

    def tearDown(self):
        try:
            os.close(self.temp_db_fd)
        except OSError:
            pass
        import gc
        gc.collect()
        try:
            if os.path.exists(self.temp_db_path):
                os.remove(self.temp_db_path)
        except PermissionError:
            pass

    # ----------------------------------------------------
    # FEATURE 1: CLARITY CHECKER TESTS
    # ----------------------------------------------------
    def test_clarity_checker_very_short_and_vague(self):
        res1 = check_complaint_clarity("Wi-Fi is not working.")
        self.assertEqual(res1["clarity_status"], "Too vague")
        self.assertTrue(len(res1["suggestions"]) >= 2)
        self.assertFalse(res1["detected_dimensions"]["has_location"])
        self.assertTrue(res1["detected_dimensions"]["has_problem"])

        res2 = check_complaint_clarity("problem please fix it")
        self.assertEqual(res2["clarity_status"], "Too vague")

    def test_clarity_checker_needs_more_details(self):
        # Has problem and location, but no timeline or impact
        res = check_complaint_clarity("The library printer is showing paper jam error.")
        self.assertIn(res["clarity_status"], ["Needs more details", "Clear"])
        self.assertTrue(res["detected_dimensions"]["has_location"])
        self.assertTrue(res["detected_dimensions"]["has_problem"])

    def test_clarity_checker_detailed_and_clear(self):
        text = "The air conditioner in classroom 302 of academic block is leaking water onto desks since yesterday morning affecting all students."
        res = check_complaint_clarity(text)
        self.assertEqual(res["clarity_status"], "Clear")
        self.assertTrue(res["score"] >= 75)
        self.assertTrue(res["detected_dimensions"]["has_location"])
        self.assertTrue(res["detected_dimensions"]["has_problem"])
        self.assertTrue(res["detected_dimensions"]["has_timeline"])

    def test_clarity_checker_api_endpoint(self):
        resp = self.client.post(
            "/api/complaints/check-clarity",
            json={"complaint_text": "Wi-Fi is not working in hostel."}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("clarity_status", data)
        self.assertIn("suggestions", data)
        self.assertIn("score", data)

    # ----------------------------------------------------
    # FEATURE 2: DUPLICATE DETECTION TESTS
    # ----------------------------------------------------
    def test_duplicate_detection(self):
        # 1. Insert initial complaint
        sub = self.client.post(
            "/api/complaints",
            json={"complaint_text": "The hostel Wi-Fi connection is not working properly."}
        )
        c_id = sub.get_json()["complaint_id"]

        # 2. Check similar text
        res = find_similar_complaints(
            "The hostel Wi-Fi is down and not working.",
            threshold=0.30
        )
        self.assertTrue(res["duplicates_found"])
        self.assertTrue(len(res["similar_complaints"]) >= 1)
        self.assertEqual(res["similar_complaints"][0]["complaint_id"], c_id)
        self.assertTrue(res["similar_complaints"][0]["similarity_score"] >= 0.30)

        # 3. Check completely unrelated text
        res_unrelated = find_similar_complaints(
            "A campus bus reported brake failure near the main gate.",
            threshold=0.50
        )
        self.assertFalse(res_unrelated["duplicates_found"])

        # 4. Exclude self comparison
        res_self = find_similar_complaints(
            "The hostel Wi-Fi connection is not working properly.",
            threshold=0.30,
            exclude_complaint_id=c_id
        )
        self.assertFalse(res_self["duplicates_found"])

    def test_duplicate_detection_api_endpoint(self):
        self.client.post(
            "/api/complaints",
            json={"complaint_text": "Water leaking in classroom 101."}
        )
        resp = self.client.post(
            "/api/complaints/check-duplicates",
            json={"complaint_text": "Water is leaking in classroom 101."}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data["duplicates_found"])
        self.assertTrue(len(data["similar_complaints"]) > 0)

    # ----------------------------------------------------
    # FEATURE 3: COMMUNITY UPVOTING TESTS
    # ----------------------------------------------------
    def test_community_upvoting_lifecycle(self):
        sub = self.client.post(
            "/api/complaints",
            json={"complaint_text": "The library printer is repeatedly producing errors."}
        )
        c_id = sub.get_json()["complaint_id"]

        token_a = "browser-token-alpha"
        token_b = "browser-token-beta"

        # 1. First vote succeeds
        v1 = self.client.post(
            f"/api/community/complaints/{c_id}/vote",
            headers={"X-Voter-Token": token_a}
        )
        self.assertEqual(v1.status_code, 200)
        self.assertEqual(v1.get_json()["upvotes_count"], 1)
        self.assertTrue(v1.get_json()["has_voted"])

        # 2. Repeated vote from same browser token is rejected with 409
        v1_repeat = self.client.post(
            f"/api/community/complaints/{c_id}/vote",
            headers={"X-Voter-Token": token_a}
        )
        self.assertEqual(v1_repeat.status_code, 409)
        self.assertTrue(v1_repeat.get_json()["already_voted"])

        # 3. Different browser token can vote
        v2 = self.client.post(
            f"/api/community/complaints/{c_id}/vote",
            headers={"X-Voter-Token": token_b}
        )
        self.assertEqual(v2.status_code, 200)
        self.assertEqual(v2.get_json()["upvotes_count"], 2)

        # 4. Remove vote
        unvote_a = self.client.delete(
            f"/api/community/complaints/{c_id}/vote",
            headers={"X-Voter-Token": token_a}
        )
        self.assertEqual(unvote_a.status_code, 200)
        self.assertEqual(unvote_a.get_json()["upvotes_count"], 1)

        # 5. Invalid complaint ID
        inv = self.client.post(
            "/api/community/complaints/FIX-FAKE-ID/vote",
            headers={"X-Voter-Token": token_a}
        )
        self.assertEqual(inv.status_code, 404)

    def test_voting_rules_for_resolved_and_rejected(self):
        sub = self.client.post(
            "/api/complaints",
            json={"complaint_text": "A vehicle is being driven dangerously through pedestrian zone."}
        )
        c_id = sub.get_json()["complaint_id"]

        conn = get_db_connection(self.temp_db_path)
        update_complaint_status(c_id, "Resolved", "Resolved by security team", conn)
        conn.close()

        # Voting on resolved complaint should fail with 400
        resp = self.client.post(
            f"/api/community/complaints/{c_id}/vote",
            headers={"X-Voter-Token": "voter-xyz"}
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("resolved", resp.get_json()["error"])

    # ----------------------------------------------------
    # FEATURE 4: SMART PRIORITY RANKING TESTS
    # ----------------------------------------------------
    def test_smart_priority_ranking(self):
        conn = get_db_connection(self.temp_db_path)

        # Manually create controlled complaints:
        # High complaint H1 with 1 vote
        # Medium complaint M1 with 10 votes
        # Medium complaint M2 with 3 votes
        # Low complaint L1 with 5 votes
        now = "2026-11-29 10:00:00"
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO Complaints (complaint_id, complaint_text, predicted_category, predicted_priority, suggested_department, current_status, created_at, updated_at)
            VALUES ('FIX-H1', 'High priority issue', 'Security', 'High', 'Campus Security', 'Submitted', '2026-11-29 10:01:00', '2026-11-29 10:01:00'),
                   ('FIX-M1', 'Medium with 10 votes', 'IT/Wi-Fi', 'Medium', 'IT Support', 'Submitted', '2026-11-29 10:02:00', '2026-11-29 10:02:00'),
                   ('FIX-M2', 'Medium with 3 votes', 'IT/Wi-Fi', 'Medium', 'IT Support', 'Submitted', '2026-11-29 10:03:00', '2026-11-29 10:03:00'),
                   ('FIX-L1', 'Low with 5 votes', 'Hostel', 'Low', 'Hostel Administration', 'Submitted', '2026-11-29 10:04:00', '2026-11-29 10:04:00')
        """)

        # Add votes:
        # H1: 1 vote
        cur.execute("INSERT INTO Votes (complaint_id, voter_token_hash, created_at) VALUES ('FIX-H1', 'hash_h1', ?)", (now,))

        # M1: 10 votes
        for i in range(10):
            cur.execute("INSERT INTO Votes (complaint_id, voter_token_hash, created_at) VALUES ('FIX-M1', ?, ?)", (f'hash_m1_{i}', now))

        # M2: 3 votes
        for i in range(3):
            cur.execute("INSERT INTO Votes (complaint_id, voter_token_hash, created_at) VALUES ('FIX-M2', ?, ?)", (f'hash_m2_{i}', now))

        # L1: 5 votes
        for i in range(5):
            cur.execute("INSERT INTO Votes (complaint_id, voter_token_hash, created_at) VALUES ('FIX-L1', ?, ?)", (f'hash_l1_{i}', now))

        conn.commit()

        # Query ranked complaints
        ranked = get_community_complaints(db_conn=conn)
        conn.close()

        # VERIFICATIONS:
        # 1. First item MUST be High Priority H1, even though it only has 1 vote vs M1's 10 votes!
        self.assertEqual(ranked[0]["complaint_id"], "FIX-H1")
        self.assertEqual(ranked[0]["priority"], "High")
        self.assertEqual(ranked[0]["community_rank"], 1)

        # 2. Second item MUST be Medium M1 with 10 votes!
        self.assertEqual(ranked[1]["complaint_id"], "FIX-M1")
        self.assertEqual(ranked[1]["priority"], "Medium")
        self.assertEqual(ranked[1]["upvotes_count"], 10)
        self.assertEqual(ranked[1]["community_rank"], 1)  # #1 in Medium group

        # 3. Third item MUST be Medium M2 with 3 votes!
        self.assertEqual(ranked[2]["complaint_id"], "FIX-M2")
        self.assertEqual(ranked[2]["priority"], "Medium")
        self.assertEqual(ranked[2]["upvotes_count"], 3)
        self.assertEqual(ranked[2]["community_rank"], 2)  # #2 in Medium group

        # 4. Fourth item MUST be Low L1 with 5 votes!
        self.assertEqual(ranked[3]["complaint_id"], "FIX-L1")
        self.assertEqual(ranked[3]["priority"], "Low")
        self.assertEqual(ranked[3]["community_rank"], 1)  # #1 in Low group

        # 5. Verify NO priority classes were changed
        for item in ranked:
            self.assertIn(item["priority"], ["High", "Medium", "Low"])

    # ----------------------------------------------------
    # REGRESSION TESTS
    # ----------------------------------------------------
    def test_regression_existing_endpoints(self):
        # 1. Health check
        h = self.client.get("/api/health")
        self.assertEqual(h.status_code, 200)

        # 2. Submission
        sub = self.client.post("/api/complaints", json={"complaint_text": "The hostel Wi-Fi is not working."})
        self.assertEqual(sub.status_code, 201)
        cid = sub.get_json()["complaint_id"]

        # 3. Tracking
        track = self.client.get(f"/api/complaints/{cid}")
        self.assertEqual(track.status_code, 200)

        # 4. Dashboard Summary
        dash = self.client.get("/api/dashboard/summary")
        self.assertEqual(dash.status_code, 200)
        self.assertTrue(dash.get_json()["total_complaints"] >= 1)


if __name__ == "__main__":
    unittest.main()
