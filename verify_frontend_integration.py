import requests
import json

FRONTEND_URL = "http://127.0.0.1:5173"
BACKEND_URL = "http://127.0.0.1:5000"

def test_full_user_flow():
    print("=" * 60)
    print("FIXUP FULL USER JOURNEY VERIFICATION")
    print("=" * 60)

    # 1. Open FixUp and land directly on dashboard
    print("\n[Step 1] Verifying Frontend and Backend availability:")
    r_fe = requests.get(FRONTEND_URL)
    assert r_fe.status_code == 200, f"Frontend failed: {r_fe.status_code}"
    print(f"[PASS] Frontend is accessible at {FRONTEND_URL} (Status 200)")

    r_health = requests.get(f"{BACKEND_URL}/api/health")
    assert r_health.status_code == 200, f"Backend health failed: {r_health.status_code}"
    health_data = r_health.json()
    assert health_data["models_loaded"] is True, "Models not loaded"
    print(f"[PASS] Backend AI engine is healthy: {health_data}")

    # Fetch initial dashboard metrics
    r_dash_init = requests.get(f"{BACKEND_URL}/api/dashboard/summary")
    assert r_dash_init.status_code == 200
    init_stats = r_dash_init.json()
    init_total = init_stats["total_complaints"]
    print(f"[PASS] Initial Dashboard Metrics: Total={init_total}, Pending={init_stats['pending_complaints']}, Resolved={init_stats['resolved_complaints']}")

    # 2 & 3. Submit a new complaint
    print("\n[Steps 2 & 3] Submitting new complaint from student portal:")
    test_complaint = "The air conditioning in lecture hall 3 is leaking water onto laptops during classes."
    sub_payload = {"complaint_text": test_complaint}
    r_sub = requests.post(f"{BACKEND_URL}/api/complaints", json=sub_payload)
    assert r_sub.status_code == 201, f"Submission failed: {r_sub.text}"
    sub_data = r_sub.json()

    # 4 & 5 & 6. Verify predictions, department, and complaint ID
    print("\n[Steps 4, 5, 6] Verifying AI Prediction Result Card data:")
    complaint_id = sub_data["complaint_id"]
    category = sub_data["predicted_category"]
    priority = sub_data["predicted_priority"]
    dept = sub_data["suggested_department"]
    status = sub_data["current_status"]

    print(f"[PASS] Unique Complaint ID: {complaint_id}")
    print(f"[PASS] Predicted Category:  {category}")
    print(f"[PASS] Predicted Priority:  {priority}")
    print(f"[PASS] Suggested Department: {dept}")
    print(f"[PASS] Initial Status:      {status}")

    assert complaint_id.startswith("FIX-")
    assert len(category) > 0
    assert priority in ["High", "Medium", "Low"]
    assert len(dept) > 0
    assert status == "Submitted"

    # 7 & 8. Track the complaint using that ID
    print(f"\n[Steps 7 & 8] Tracking complaint with ID: {complaint_id}:")
    r_track = requests.get(f"{BACKEND_URL}/api/complaints/{complaint_id}")
    assert r_track.status_code == 200, f"Tracking failed: {r_track.text}"
    track_data = r_track.json()

    print(f"[PASS] Tracked ID: {track_data['complaint_id']}")
    print(f"[PASS] Complaint Text: '{track_data['complaint_text']}'")
    print(f"[PASS] Status History Entries: {len(track_data['status_history'])}")
    for h in track_data["status_history"]:
        print(f"   * [{h['updated_at']}] Status: {h['new_status']} (Remarks: {h['remarks']})")

    assert track_data["complaint_id"] == complaint_id
    assert track_data["current_status"] == "Submitted"
    assert len(track_data["status_history"]) >= 1

    # 9. View complaint in complaint history
    print("\n[Step 9] Verifying complaint in history list:")
    r_hist = requests.get(f"{BACKEND_URL}/api/complaints")
    assert r_hist.status_code == 200
    history_items = r_hist.json()
    found = any(c["complaint_id"] == complaint_id for c in history_items)
    assert found, f"Complaint {complaint_id} not found in history!"
    print(f"[PASS] Complaint {complaint_id} confirmed in history (Total history count: {len(history_items)})")

    # 10. Return to dashboard and verify updated statistics
    print("\n[Step 10] Verifying updated dashboard statistics:")
    r_dash_after = requests.get(f"{BACKEND_URL}/api/dashboard/summary")
    assert r_dash_after.status_code == 200
    after_stats = r_dash_after.json()
    new_total = after_stats["total_complaints"]
    print(f"[PASS] Dashboard Total Complaints updated: {init_total} -> {new_total} (incremented by 1)")
    assert new_total == init_total + 1, "Total complaints was not incremented!"

    # Verify recent complaints list includes the new one
    recent_ids = [c["complaint_id"] for c in after_stats["recent_complaints"]]
    assert complaint_id in recent_ids, f"{complaint_id} not in recent complaints: {recent_ids}"
    print(f"[PASS] Complaint {complaint_id} appears in recent complaints list.")

    print("\n" + "=" * 60)
    print("ALL 10 USER JOURNEY TEST STEPS PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    test_full_user_flow()
