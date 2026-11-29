import requests
import json
import time

BASE_URL = "http://127.0.0.1:5000"

def run_checks():
    # Wait for server
    print("Waiting for server to respond...")
    for _ in range(10):
        try:
            r = requests.get(f"{BASE_URL}/api/health", timeout=2)
            if r.status_code == 200:
                print("Server is ONLINE!")
                break
        except Exception:
            time.sleep(1)
    else:
        print("Server not responding.")
        return

    # 1. Health check
    r_health = requests.get(f"{BASE_URL}/api/health")
    print(f"\n[1] GET /api/health -> {r_health.status_code}")
    print(json.dumps(r_health.json(), indent=2))

    # 2. Existing predict check
    r_predict = requests.post(f"{BASE_URL}/api/predict", json={"complaint_text": "The hostel Wi-Fi is not working."})
    print(f"\n[2] POST /api/predict -> {r_predict.status_code}")
    print(json.dumps(r_predict.json(), indent=2))

    # 3. Submit complaints (POST /api/complaints)
    sample_texts = [
        "The hostel Wi-Fi is not working.",
        "Water is leaking onto electrical equipment in a classroom.",
        "A campus bus has reported brake failure while in service.",
        "The library printer is repeatedly producing errors.",
        "A vehicle is being driven dangerously through a pedestrian-only zone."
    ]

    created_ids = []
    print("\n[3] POST /api/complaints -> Submitting complaints:")
    for text in sample_texts:
        res = requests.post(f"{BASE_URL}/api/complaints", json={"complaint_text": text})
        print(f"Status: {res.status_code} | Created: {res.json()['complaint_id']} | Category: {res.json()['predicted_category']} | Priority: {res.json()['predicted_priority']} | Dept: {res.json()['suggested_department']}")
        created_ids.append(res.json()['complaint_id'])

    # 4. Track complaint by ID (GET /api/complaints/<id>)
    test_id = created_ids[0]
    r_track = requests.get(f"{BASE_URL}/api/complaints/{test_id}")
    print(f"\n[4] GET /api/complaints/{test_id} -> {r_track.status_code}")
    print(json.dumps(r_track.json(), indent=2))

    # 5. List all complaints (GET /api/complaints)
    r_list = requests.get(f"{BASE_URL}/api/complaints")
    print(f"\n[5] GET /api/complaints -> {r_list.status_code} (Count: {len(r_list.json())})")
    print("Top 2 entries:")
    print(json.dumps(r_list.json()[:2], indent=2))

    # 6. Dashboard summary (GET /api/dashboard/summary)
    r_dash = requests.get(f"{BASE_URL}/api/dashboard/summary")
    print(f"\n[6] GET /api/dashboard/summary -> {r_dash.status_code}")
    print(json.dumps(r_dash.json(), indent=2))

    # 7. Negative testing
    print("\n[7] Negative input validation:")
    r_empty = requests.post(f"{BASE_URL}/api/complaints", json={"complaint_text": "   "})
    print(f"Empty text -> Status: {r_empty.status_code}, Response: {r_empty.json()}")

    r_missing = requests.post(f"{BASE_URL}/api/complaints", json={"other_key": "val"})
    print(f"Missing field -> Status: {r_missing.status_code}, Response: {r_missing.json()}")

    r_404 = requests.get(f"{BASE_URL}/api/complaints/FIX-NONEXISTENT")
    print(f"Non-existent ID -> Status: {r_404.status_code}, Response: {r_404.json()}")

if __name__ == "__main__":
    run_checks()
