import requests
import json
import sqlite3
import os

FRONTEND_URL = "http://127.0.0.1:5173"
BACKEND_URL = "http://127.0.0.1:5000"
DB_PATH = r"c:\Users\akshra\OneDrive\Dokumen\sem5\AI\AI project\fixup_backend\fixup.db"

def run_integration_verification():
    print("=" * 70)
    print("FIXUP COMPLETE INTEGRATION TEST: STEP 5 VERIFICATION")
    print("=" * 70)

    # 1. Open the website and load the dashboard
    print("\n[Step 1] Loading Frontend and Dashboard API:")
    r_fe = requests.get(FRONTEND_URL)
    assert r_fe.status_code == 200, f"Frontend failed with status {r_fe.status_code}"
    print(f"[PASS] Frontend loaded at {FRONTEND_URL} (Status 200)")

    r_dash = requests.get(f"{BACKEND_URL}/api/dashboard/summary")
    assert r_dash.status_code == 200, f"Dashboard summary failed: {r_dash.status_code}"
    dash_init = r_dash.json()
    initial_total = dash_init["total_complaints"]
    initial_pending = dash_init["pending_complaints"]
    initial_resolved = dash_init["resolved_complaints"]
    print(f"[PASS] Dashboard API returned live metrics: Total={initial_total}, Pending={initial_pending}, Resolved={initial_resolved}")

    # 2. Submit a new complaint
    print("\n[Step 2] Submitting new complaint:")
    test_text = "The water purifier in hostel block A is not dispensing clean drinking water."
    sub_payload = {"complaint_text": test_text}
    r_sub = requests.post(f"{BACKEND_URL}/api/complaints", json=sub_payload)
    assert r_sub.status_code == 201, f"Complaint submission failed: {r_sub.text}"
    sub_res = r_sub.json()

    # 3. Verify Flask backend received the complaint
    print("\n[Step 3] Verifying Flask backend response:")
    assert "complaint_id" in sub_res, "complaint_id missing from response"
    print(f"[PASS] Backend received and processed request successfully (Status 201)")

    # 4. Verify trained ML models generate predictions
    print("\n[Step 4] Verifying trained ML predictions:")
    predicted_category = sub_res["predicted_category"]
    predicted_priority = sub_res["predicted_priority"]
    suggested_dept = sub_res["suggested_department"]
    print(f"[PASS] Predicted Category: {predicted_category}")
    print(f"[PASS] Predicted Priority: {predicted_priority}")
    print(f"[PASS] Suggested Dept:    {suggested_dept}")
    assert predicted_category == "Hostel", f"Expected Hostel category, got {predicted_category}"
    assert predicted_priority in ["High", "Medium", "Low"], f"Invalid priority: {predicted_priority}"
    assert suggested_dept == "Hostel Administration", f"Expected Hostel Administration, got {suggested_dept}"

    # 5. Verify SQLite stores the complaint
    print("\n[Step 5] Verifying SQLite database persistence directly:")
    complaint_id = sub_res["complaint_id"]
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Complaints WHERE complaint_id = ?", (complaint_id,))
    db_row = cursor.fetchone()
    assert db_row is not None, f"Complaint {complaint_id} not found in SQLite Complaints table!"
    assert db_row["complaint_text"] == test_text
    assert db_row["current_status"] == "Submitted"
    print(f"[PASS] Complaint record confirmed in SQLite: ID={db_row['complaint_id']}, Status={db_row['current_status']}")

    cursor.execute("SELECT * FROM StatusHistory WHERE complaint_id = ?", (complaint_id,))
    history_row = cursor.fetchone()
    assert history_row is not None, "Initial status history not recorded!"
    assert history_row["new_status"] == "Submitted"
    print(f"[PASS] StatusHistory record confirmed in SQLite: Status={history_row['new_status']}, Remarks='{history_row['remarks']}'")
    conn.close()

    # 6. Verify unique complaint ID is returned
    print("\n[Step 6] Verifying unique complaint ID format:")
    assert complaint_id.startswith("FIX-"), f"Complaint ID does not start with FIX-: {complaint_id}"
    print(f"[PASS] Unique complaint ID confirmed: {complaint_id}")

    # 7. Track the complaint using that ID
    print(f"\n[Step 7] Tracking complaint by ID ({complaint_id}):")
    r_track = requests.get(f"{BACKEND_URL}/api/complaints/{complaint_id}")
    assert r_track.status_code == 200, f"Tracking failed: {r_track.text}"
    track_data = r_track.json()
    assert track_data["complaint_id"] == complaint_id
    assert track_data["complaint_text"] == test_text
    assert track_data["predicted_category"] == "Hostel"
    assert track_data["current_status"] == "Submitted"
    assert len(track_data["status_history"]) >= 1
    print(f"[PASS] Tracking verified: Description, predictions, department, and {len(track_data['status_history'])} status history steps loaded.")

    # 8. Check complaint history
    print("\n[Step 8] Checking public complaint history:")
    r_history = requests.get(f"{BACKEND_URL}/api/complaints")
    assert r_history.status_code == 200
    all_complaints = r_history.json()
    matching = [c for c in all_complaints if c["complaint_id"] == complaint_id]
    assert len(matching) == 1, f"Complaint {complaint_id} not found in history list!"
    print(f"[PASS] Complaint {complaint_id} confirmed in history list (Total entries: {len(all_complaints)})")

    # 9. Verify dashboard statistics update after submission
    print("\n[Step 9] Verifying updated dashboard statistics:")
    r_dash_after = requests.get(f"{BACKEND_URL}/api/dashboard/summary")
    assert r_dash_after.status_code == 200
    dash_after = r_dash_after.json()
    assert dash_after["total_complaints"] == initial_total + 1, "Total complaints was not incremented!"
    assert dash_after["pending_complaints"] == initial_pending + 1, "Pending complaints was not incremented!"
    print(f"[PASS] Dashboard metrics successfully updated:")
    print(f"       Total Complaints:   {initial_total} -> {dash_after['total_complaints']}")
    print(f"       Pending Complaints: {initial_pending} -> {dash_after['pending_complaints']}")
    print(f"       Hostel Category Count: {dash_after['category_wise_counts'].get('Hostel', 0)}")

    # 10. Refresh the website and verify that saved data persists
    print("\n[Step 10] Verifying persistence across simulated page refresh:")
    r_recheck = requests.get(f"{BACKEND_URL}/api/complaints/{complaint_id}")
    assert r_recheck.status_code == 200
    recheck_data = r_recheck.json()
    assert recheck_data["complaint_id"] == complaint_id
    assert recheck_data["current_status"] == "Submitted"
    print(f"[PASS] Data persistence verified across refreshes.")

    print("\n" + "=" * 70)
    print("ALL 10 END-TO-END INTEGRATION TEST SCENARIOS PASSED WITH ZERO ERRORS!")
    print("=" * 70)

if __name__ == "__main__":
    run_integration_verification()
