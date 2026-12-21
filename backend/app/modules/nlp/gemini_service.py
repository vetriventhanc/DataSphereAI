import logging

from google import genai
from google.genai import types

from backend.app.core.config import settings


logger = logging.getLogger(__name__)


class GeminiService:
    """Handles communication with the Google Gemini API."""

    def __init__(self):
        if not settings.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY is not configured in the environment."
            )

        self.client = genai.Client(
            api_key=settings.GEMINI_API_KEY
        )

        self.model = settings.GEMINI_MODEL

    def generate_response(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        """Generate a response using Gemini."""

        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        try:
            config = types.GenerateContentConfig(
                system_instruction=system_instruction
                or "You are DataSphereAI, a helpful data analytics assistant."
            )

            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )

            if not response or not response.text:
                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            return response.text.strip()

        except Exception:
            logger.exception("Gemini response generation failed.")
            raise


gemini_service = GeminiService()