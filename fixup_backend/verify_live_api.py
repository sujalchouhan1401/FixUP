import time
import requests
import json

BASE_URL = "http://127.0.0.1:5000"

def test_api():
    print("Waiting for server to be responsive...")
    for _ in range(10):
        try:
            r = requests.get(f"{BASE_URL}/api/health", timeout=2)
            if r.status_code == 200:
                print("Server is UP and HEALTHY!")
                print("Health check response:", r.json())
                break
        except Exception:
            time.sleep(1)
    else:
        print("Failed to reach server.")
        return

    complaint_samples = [
        "The hostel Wi-Fi is not working.",
        "Water is leaking onto electrical equipment in a classroom.",
        "A campus bus has reported brake failure while in service.",
        "The library printer is repeatedly producing errors.",
        "A vehicle is being driven dangerously through a pedestrian-only zone.",
        "The hostel drinking-water supply may be contaminated.",
        "The examination registration portal is unavailable near the deadline."
    ]

    print("\n--- Testing /api/predict with complaints ---")
    for i, complaint in enumerate(complaint_samples, 1):
        payload = {"complaint_text": complaint}
        resp = requests.post(
            f"{BASE_URL}/api/predict",
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=5
        )
        print(f"\n[Complaint #{i}]")
        print(f"Input: {complaint}")
        print(f"Status Code: {resp.status_code}")
        print(f"Response: {json.dumps(resp.json(), indent=2)}")

if __name__ == "__main__":
    test_api()
