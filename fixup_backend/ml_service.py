# Re-export from services.ml_service for backward compatibility
from services.ml_service import (
    clean_text,
    model_service,
    ModelService,
    DEPARTMENT_MAPPING,
    DEFAULT_DEPARTMENT
)

__all__ = [
    "clean_text",
    "model_service",
    "ModelService",
    "DEPARTMENT_MAPPING",
    "DEFAULT_DEPARTMENT"
]
