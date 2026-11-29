import sys
import time
import uuid
import requests

BASE_URL = "http://127.0.0.1:5000"
FRONTEND_URL = "http://127.0.0.1:5173"

def print_result(name: str, passed: bool, extra: str = ""):
    status = "[PASS]" if passed else "[FAIL]"
    msg = f"{status} {name}"
    if extra:
        msg += f" - {extra}"
    print(msg)
    if not passed:
        sys.exit(1)

def run_tests():
    print("=" * 60)
    print("FIXUP PHASE 5: LIVE END-TO-END VERIFICATION")
    print("=" * 60)

    # 1. Health check
    try:
        r = requests.get(f"{BASE_URL}/api/health", timeout=5)
        data = r.json()
        print_result("Backend Health Check", r.status_code == 200 and data.get("models_loaded") is True, f"Status: {r.status_code}, Models: {data.get('models_loaded')}")
    except Exception as e:
        print_result("Backend Health Check", False, str(e))

    # 2. AI Clarity Checker - Vague Input
    try:
        r = requests.post(f"{BASE_URL}/api/complaints/check-clarity", json={"complaint_text": "broken"}, timeout=5)
        data = r.json()
        passed = (
            r.status_code == 200
            and data.get("clarity_status") == "Too vague"
            and len(data.get("suggestions", [])) > 0
        )
        print_result(
            "AI Clarity Checker (Vague Input)",
            passed,
            f"Status: {data.get('clarity_status')}, Score: {data.get('clarity_score')}, Suggestions: {len(data.get('suggestions', []))}"
        )
    except Exception as e:
        print_result("AI Clarity Checker (Vague Input)", False, str(e))

    # 3. AI Clarity Checker - Detailed Input
    try:
        r = requests.post(f"{BASE_URL}/api/complaints/check-clarity", json={
            "complaint_text": "Hostel Block B room 204 ceiling fan is producing sparks and burning smell since yesterday afternoon which is a safety hazard"
        }, timeout=5)
        data = r.json()
        passed = (
            r.status_code == 200
            and data.get("clarity_status") == "Clear"
            and data.get("clarity_score", 0) >= 70
        )
        print_result(
            "AI Clarity Checker (Detailed Input)",
            passed,
            f"Status: {data.get('clarity_status')}, Score: {data.get('clarity_score')}"
        )
    except Exception as e:
        print_result("AI Clarity Checker (Detailed Input)", False, str(e))

    # 4. Duplicate Complaint Detection
    try:
        r = requests.post(f"{BASE_URL}/api/complaints/check-duplicates", json={
            "complaint_text": "Hostel Wi-Fi connection is down and not working in hostel room"
        }, timeout=5)
        data = r.json()
        passed = (
            r.status_code == 200
            and "has_duplicates" in data
            and "similar_complaints" in data
        )
        similar_count = len(data.get("similar_complaints", []))
        print_result(
            "Duplicate Detection Engine",
            passed,
            f"Has duplicates: {data.get('has_duplicates')}, Matches: {similar_count}"
        )
    except Exception as e:
        print_result("Duplicate Detection Engine", False, str(e))

    # 5. Smart Priority Ranking Verification
    voter_token = str(uuid.uuid4())
    headers = {"X-Voter-Token": voter_token}
    try:
        r = requests.get(f"{BASE_URL}/api/community/complaints", headers=headers, timeout=5)
        data = r.json()
        complaints = data.get("complaints", [])
        passed = r.status_code == 200 and len(complaints) > 0

        # Check ranking order: High group first, then Medium, then Low
        priorities_seen = []
        for c in complaints:
            p = (c.get("priority") or c.get("predicted_priority") or "").capitalize()
            if not priorities_seen or priorities_seen[-1] != p:
                priorities_seen.append(p)

        # Expected priority progression: High -> Medium -> Low (or subset)
        order_valid = True
        priority_map = {"High": 1, "Medium": 2, "Low": 3}
        for i in range(len(priorities_seen) - 1):
            if priority_map.get(priorities_seen[i], 99) > priority_map.get(priorities_seen[i + 1], 99):
                order_valid = False
                break

        print_result(
            "Smart Priority Ranking Global Ordering",
            passed and order_valid,
            f"Priority sequence: {' -> '.join(priorities_seen)}, Total tickets: {len(complaints)}"
        )
    except Exception as e:
        print_result("Smart Priority Ranking Global Ordering", False, str(e))

    # 6. Community Voting Lifecycle & Status Protection
    active_complaints = [c for c in complaints if c.get("current_status") not in ("Resolved", "Rejected")]
    resolved_complaints = [c for c in complaints if c.get("current_status") == "Resolved"]

    test_complaint = active_complaints[0]
    test_id = test_complaint["complaint_id"]
    initial_votes = test_complaint["upvotes_count"]

    try:
        # A. Vote on active complaint
        r = requests.post(f"{BASE_URL}/api/community/complaints/{test_id}/vote", headers=headers, timeout=5)
        vote_data = r.json()
        voted_ok = r.status_code == 200 and vote_data.get("success") is True and vote_data.get("upvotes_count") == initial_votes + 1

        # B. Duplicate Vote Prevention (409)
        r_dup = requests.post(f"{BASE_URL}/api/community/complaints/{test_id}/vote", headers=headers, timeout=5)
        dup_prevented = r_dup.status_code == 409

        # C. Unvote
        r_unvote = requests.delete(f"{BASE_URL}/api/community/complaints/{test_id}/vote", headers=headers, timeout=5)
        unvote_data = r_unvote.json()
        unvoted_ok = r_unvote.status_code == 200 and unvote_data.get("upvotes_count") == initial_votes

        # D. Protection: Attempt vote on Resolved complaint -> Must return 400
        resolved_blocked = True
        if resolved_complaints:
            res_id = resolved_complaints[0]["complaint_id"]
            r_res = requests.post(f"{BASE_URL}/api/community/complaints/{res_id}/vote", headers=headers, timeout=5)
            resolved_blocked = r_res.status_code == 400

        print_result(
            "Community Voting Lifecycle & Status Protection",
            voted_ok and dup_prevented and unvoted_ok and resolved_blocked,
            f"Active Vote (+1) -> 409 Prevented -> Unvote (-1) -> Resolved Blocked (400)"
        )
    except Exception as e:
        print_result("Community Voting Lifecycle & Status Protection", False, str(e))

    # 7. Regression: Submit New Complaint
    try:
        new_payload = {
            "complaint_text": f"Library 3rd floor study room AC is leaking water heavily during hot afternoon, verified at {time.time()}"
        }
        r = requests.post(f"{BASE_URL}/api/complaints", json=new_payload, timeout=5)
        sub_data = r.json()
        created_id = sub_data.get("complaint_id")
        sub_passed = (
            r.status_code == 201
            and created_id is not None
            and "predicted_category" in sub_data
            and "predicted_priority" in sub_data
            and "suggested_department" in sub_data
        )
        print_result(
            "Regression: Submit New Complaint",
            sub_passed,
            f"Created: {created_id}, Priority: {sub_data.get('predicted_priority')}, Dept: {sub_data.get('suggested_department')}"
        )
    except Exception as e:
        print_result("Regression: Submit New Complaint", False, str(e))

    # 8. Regression: Track Complaint
    try:
        r = requests.get(f"{BASE_URL}/api/complaints/{created_id}", timeout=5)
        track_data = r.json()
        history_items = track_data.get("status_history") or track_data.get("history") or []
        track_passed = (
            r.status_code == 200
            and track_data.get("complaint_id") == created_id
            and len(history_items) >= 1
        )
        print_result(
            "Regression: Track Complaint Details",
            track_passed,
            f"ID: {created_id}, Status: {track_data.get('current_status')}, History steps: {len(history_items)}"
        )
    except Exception as e:
        print_result("Regression: Track Complaint Details", False, str(e))

    # 9. Regression: Dashboard Summary
    try:
        r = requests.get(f"{BASE_URL}/api/dashboard/summary", timeout=5)
        dash_data = r.json()
        dash_passed = (
            r.status_code == 200
            and dash_data.get("total_complaints", 0) > 0
            and "category_wise_counts" in dash_data
            and "priority_wise_counts" in dash_data
        )
        print_result(
            "Regression: Dashboard Analytics Summary",
            dash_passed,
            f"Total complaints: {dash_data.get('total_complaints')}, Pending: {dash_data.get('pending_complaints')}"
        )
    except Exception as e:
        print_result("Regression: Dashboard Analytics Summary", False, str(e))

    # 10. Frontend Accessibility
    try:
        r_home = requests.get(FRONTEND_URL, timeout=5)
        r_comm = requests.get(f"{FRONTEND_URL}/community", timeout=5)
        fe_passed = r_home.status_code == 200 and r_comm.status_code == 200 and "<html" in r_home.text.lower()
        print_result(
            "Frontend Server Availability",
            fe_passed,
            f"Home: {r_home.status_code}, /community: {r_comm.status_code}"
        )
    except Exception as e:
        print_result("Frontend Server Availability", False, str(e))

    print("=" * 60)
    print("ALL 10 VERIFICATION CHECKS PASSED WITH ZERO ERRORS!")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
