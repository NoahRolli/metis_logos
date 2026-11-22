"""Chooses the correction implementation.

Kept separate from the HTTP layer so that scripts can build the same
corrector the service uses, without importing the web application.
"""

from app.config import settings
from app.corrector.base import Corrector


def build_corrector() -> Corrector:
    if settings.corrector_backend == "rules":
        from app.corrector.rules import RuleCorrector
        return RuleCorrector()
    if settings.corrector_backend == "model":
        from app.corrector.model import ModelCorrector
        return ModelCorrector()
    raise NotImplementedError(
        f"Backend '{settings.corrector_backend}' is not implemented yet."
    )
