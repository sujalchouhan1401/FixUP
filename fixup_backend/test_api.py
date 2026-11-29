import json
import unittest
from app import app
from ml_service import clean_text

class FixUpBackendTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_clean_text_preprocessing(self):
        """Verify that clean_text reproduces the exact 1.py logic."""
        raw_1 = "Students have reported that the hostel Wi-Fi is not working. The relevant facility team should inspect the issue."
        expected_1 = "the hostel wi-fi is not working."
        self.assertEqual(clean_text(raw_1), expected_1)

        raw_2 = "A facilities report indicates that a bus door is not closing properly while the vehicle is moving. A timely review would help restore normal campus operations."
        expected_2 = "a bus door is not closing properly while the vehicle is moving."
        self.assertEqual(clean_text(raw_2), expected_2)

        raw_3 = "The university community has raised a concern that several classroom lights are not working. This issue has been noticed during regular campus hours."
        expected_3 = "several classroom lights are not working."
        self.assertEqual(clean_text(raw_3), expected_3)

    def test_health_check(self):
        """Test GET /api/health returns healthy and models_loaded: true."""
        response = self.app.get('/api/health')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data.get("status"), "healthy")
        self.assertTrue(data.get("models_loaded"))

    def test_predict_five_complaints(self):
        """Test at least five varied complaint examples."""
        test_cases = [
            {
                "input": "The hostel Wi-Fi is not working.",
                "expected_category": "IT/Wi-Fi",
                "expected_dept": "IT Support"
            },
            {
                "input": "Water is leaking onto electrical equipment in a classroom.",
                "expected_category": "Infrastructure",
                "expected_dept": "Facilities / Maintenance"
            },
            {
                "input": "A campus bus has reported brake failure while in service.",
                "expected_category": "Transport",
                "expected_dept": "Transport Department"
            },
            {
                "input": "The library printer is repeatedly producing errors.",
                "expected_category": "Library",
                "expected_dept": "Library Administration"
            },
            {
                "input": "A vehicle is being driven dangerously through a pedestrian-only zone.",
                "expected_category": "Security",
                "expected_dept": "Campus Security"
            },
            {
                "input": "The hostel drinking-water supply may be contaminated.",
                "expected_category": "Hostel",
                "expected_dept": "Hostel Administration"
            },
            {
                "input": "The examination registration portal is unavailable near the deadline.",
                "expected_category": "Academics",
                "expected_dept": "Academic Administration"
            }
        ]

        for tc in test_cases:
            payload = {"complaint_text": tc["input"]}
            response = self.app.post(
                '/api/predict',
                data=json.dumps(payload),
                content_type='application/json'
            )
            self.assertEqual(response.status_code, 200, f"Failed for {tc['input']}: {response.data}")
            result = response.get_json()
            
            # Check structure
            self.assertIn("predicted_category", result)
            self.assertIn("predicted_priority", result)
            self.assertIn("suggested_department", result)
            
            # Verify predicted values match expectations
            self.assertEqual(result["predicted_category"], tc["expected_category"])
            self.assertEqual(result["suggested_department"], tc["expected_dept"])
            self.assertIn(result["predicted_priority"], ["High", "Medium", "Low"])
            print(f"PASS: '{tc['input']}' -> Category: {result['predicted_category']}, Priority: {result['predicted_priority']}, Dept: {result['suggested_department']}")

    def test_validation_missing_field(self):
        """Test validation when complaint_text field is missing."""
        response = self.app.post(
            '/api/predict',
            data=json.dumps({"wrong_key": "some text"}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Missing required field", response.get_json()["error"])

    def test_validation_empty_string(self):
        """Test validation when complaint_text is empty or whitespace."""
        response = self.app.post(
            '/api/predict',
            data=json.dumps({"complaint_text": "   "}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("cannot be empty", response.get_json()["error"])

    def test_validation_non_string(self):
        """Test validation when complaint_text is not a string."""
        response = self.app.post(
            '/api/predict',
            data=json.dumps({"complaint_text": 12345}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("must be a string", response.get_json()["error"])

    def test_validation_non_json(self):
        """Test validation when payload is not JSON."""
        response = self.app.post(
            '/api/predict',
            data="plain text",
            content_type='text/plain'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Content-Type", response.get_json()["error"])

if __name__ == '__main__':
    unittest.main()
