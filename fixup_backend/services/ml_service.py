import os
import re
import logging
import joblib

logger = logging.getLogger(__name__)

# Base directory for resolving model files (checks fixup_backend root and services dir)
SERVICES_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SERVICES_DIR)

def resolve_model_path(filename: str) -> str:
    candidates = [
        os.path.join(PROJECT_ROOT, filename),
        os.path.join(SERVICES_DIR, filename),
        os.path.join(r"C:\Users\akshra\Downloads\Telegram Desktop\Coding\Coding\Model Training", filename)
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return candidates[0]

CATEGORY_MODEL_PATH = resolve_model_path('category_model.pkl')
PRIORITY_MODEL_PATH = resolve_model_path('priority_model.pkl')

# Category to Department mapping
DEPARTMENT_MAPPING = {
    # 7 Core mappings specified in requirements
    "Hostel": "Hostel Administration",
    "Infrastructure": "Facilities / Maintenance",
    "IT/Wi-Fi": "IT Support",
    "Academics": "Academic Administration",
    "Library": "Library Administration",
    "Security": "Campus Security",
    "Transport": "Transport Department",

    # Comprehensive mappings for all remaining dataset/model classes
    "Cleanliness / Sanitation": "Facilities / Maintenance",
    "Sports / Gym / Recreation": "Sports & Recreation Department",
    "Canteen / Food Services": "Canteen Management / Food Services",
    "Medical / Health Services": "Campus Medical Centre",
    "Parking / Vehicle Management": "Campus Security",
    "Finance / Fees / Scholarships": "Finance Office",
    "Administration / Student Services": "Student Affairs / Administration",
    "Placement / Career Development": "Career Development Cell",
    "Laboratory / Research Facilities": "Laboratory Management",
    "Accessibility / Special Assistance": "Student Support / Accessibility Services",
    "Events / Student Activities": "Student Activities & Events Council",
    "Environment / Sustainability": "Estate & Sustainability Management",
    "Campus Communication / Information": "Campus Communication Office",
}

DEFAULT_DEPARTMENT = "General Administration"


def clean_text(text: str) -> str:
    """
    Exact preprocessing logic from training script 1.py.
    Removes synthetic report prefixes and suffixes, then trims and converts to lowercase.
    """
    prefixes = [
        r"^A facilities report indicates that\s+",
        r"^Students have reported that\s+",
        r"^The university community has raised a concern that\s+"
    ]
    suffixes = [
        r"\s+A timely review would help restore normal campus operations\.$",
        r"\s+This issue has been noticed during regular campus hours\.$",
        r"\s+The concern has been raised for campus-level action\.$",
        r"\s+The relevant facility team should inspect the issue\.$"
    ]
    text_str = str(text)
    for p in prefixes:
        text_str = re.sub(p, "", text_str, flags=re.IGNORECASE)
    for s in suffixes:
        text_str = re.sub(s, "", text_str, flags=re.IGNORECASE)
    return text_str.strip().lower()


class ModelService:
    def __init__(self, cat_path: str = None, pri_path: str = None):
        self.cat_path = cat_path or resolve_model_path('category_model.pkl')
        self.pri_path = pri_path or resolve_model_path('priority_model.pkl')
        self.category_model = None
        self.priority_model = None
        self.load_models()

    def load_models(self):
        """Load category_model.pkl and priority_model.pkl using Joblib."""
        if not os.path.exists(self.cat_path):
            raise FileNotFoundError(f"Category model not found at: {self.cat_path}")
        if not os.path.exists(self.pri_path):
            raise FileNotFoundError(f"Priority model not found at: {self.pri_path}")

        logger.info(f"Loading category model from {self.cat_path}...")
        self.category_model = joblib.load(self.cat_path)

        logger.info(f"Loading priority model from {self.pri_path}...")
        self.priority_model = joblib.load(self.pri_path)

        logger.info("Both category and priority models loaded successfully.")

    def is_loaded(self) -> bool:
        """Check if both models are loaded and ready."""
        return self.category_model is not None and self.priority_model is not None

    def get_suggested_department(self, category: str) -> str:
        """Map predicted category to suggested department."""
        return DEPARTMENT_MAPPING.get(category, DEFAULT_DEPARTMENT)

    def predict(self, complaint_text: str) -> dict:
        """
        Preprocess complaint text using clean_text() and generate predictions
        from the loaded Category and Priority models.
        """
        if not self.is_loaded():
            raise RuntimeError("Models are not loaded.")

        cleaned = clean_text(complaint_text)

        # Scikit-learn pipeline expects an iterable of strings
        pred_category = str(self.category_model.predict([cleaned])[0])
        pred_priority = str(self.priority_model.predict([cleaned])[0])
        suggested_dept = self.get_suggested_department(pred_category)

        return {
            "predicted_category": pred_category,
            "predicted_priority": pred_priority,
            "suggested_department": suggested_dept
        }


# Singleton service instance initialized on startup
model_service = ModelService()
