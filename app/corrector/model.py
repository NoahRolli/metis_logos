"""Model based correction via an Azure ML online endpoint.

Action and brightness come from the rule based implementation and stay
unchanged. Only the entity is predicted by the deployed model, so a
comparison between both variants isolates exactly one difference.
"""

import json
import logging
import urllib.request

from app.config import settings
from app.corrector.base import Correction
from app.corrector.rules import RuleCorrector
from app.vocabulary import resolve

logger = logging.getLogger("metis_logos.model")


class ModelCorrector:
    """Asks the deployed model which entity a transcript refers to."""

    name = "model"

    def __init__(self) -> None:
        if not settings.azure_endpoint_url or not settings.azure_endpoint_key:
            raise RuntimeError(
                "AZURE_ENDPOINT_URL and AZURE_ENDPOINT_KEY must be set "
                "to use the model backend."
            )
        self.url = settings.azure_endpoint_url
        self.key = settings.azure_endpoint_key
        self.rules = RuleCorrector()

    def _predict(self, text: str) -> str | None:
        """Sends one transcript to the endpoint and returns the entity."""
        payload = {
            "input_data": {
                "columns": ["text"],
                "index": [0],
                "data": [[text]],
            }
        }
        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.key,
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            body = response.read().decode("utf-8")

        logger.debug("endpoint response: %s", body)
        parsed = json.loads(body)

        # The response shape depends on the deployment, so handle the
        # known forms and log anything else instead of guessing.
        if isinstance(parsed, list) and parsed:
            return str(parsed[0])
        if isinstance(parsed, dict):
            for key in ("predictions", "result", "output"):
                value = parsed.get(key)
                if isinstance(value, list) and value:
                    return str(value[0])
        logger.warning("unexpected endpoint response: %s", body)
        return None

    def correct(self, text: str) -> Correction:
        result = self.rules.correct(text)

        try:
            entity = self._predict(text)
        except Exception as error:
            # An unreachable endpoint must not take the house down.
            # Falling back to the rules keeps the service usable.
            logger.error("endpoint call failed: %s", error)
            return result

        if entity is None:
            return result

        try:
            targets = resolve(entity)
        except KeyError:
            # The model can return a label that no longer exists in the
            # vocabulary, for example after a device was renamed. Acting
            # on it would be worse than staying with the rule result.
            logger.warning("model returned unknown entity: %s", entity)
            return result

        result.entity = entity
        result.targets = targets
        result.status = "command"
        # The endpoint returns a label without a probability, so the
        # confidence of the rule based match no longer applies: it was
        # computed for a possibly different entity. Reporting it here
        # would be a number that measures nothing.
        result.confidence = 0.0
        result.candidates = []
        return result
