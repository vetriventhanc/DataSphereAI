import logging
import time

from google import genai
from google.genai import types, errors

from backend.app.core.config import settings


logger = logging.getLogger(__name__)


class GeminiService:
    """Handles Gemini API requests with transient-error retries."""

    MAX_RETRIES = 3
    INITIAL_RETRY_DELAY = 2

    RETRYABLE_STATUS_CODES = {
        429,  # Too Many Requests
        500,  # Internal Server Error
        502,  # Bad Gateway
        503,  # Service Unavailable
        504,  # Gateway Timeout
    }

    def __init__(self):
        if not settings.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY is not configured."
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
        """Generate a response with retry handling."""

        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        config = None

        if system_instruction:
            config = types.GenerateContentConfig(
                system_instruction=system_instruction
            )

        for attempt in range(self.MAX_RETRIES + 1):

            try:
                logger.info(
                    "Sending Gemini request using model %s.",
                    self.model,
                )

                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=config,
                )

                if not response.text:
                    raise RuntimeError(
                        "Gemini returned an empty response."
                    )

                return response.text.strip()

            except errors.APIError as exc:

                status_code = (
                    getattr(exc, "code", None)
                    or getattr(exc, "status_code", None)
                )

                is_retryable = (
                    status_code in self.RETRYABLE_STATUS_CODES
                )

                if not is_retryable:
                    logger.exception(
                        "Non-retryable Gemini API error."
                    )
                    raise

                if attempt >= self.MAX_RETRIES:
                    logger.error(
                        "Gemini remained unavailable after %s attempts.",
                        self.MAX_RETRIES + 1,
                    )
                    raise

                delay = (
                    self.INITIAL_RETRY_DELAY * (2 ** attempt)
                )

                logger.warning(
                    "Gemini returned HTTP %s. "
                    "Retrying in %s seconds (attempt %s/%s).",
                    status_code,
                    delay,
                    attempt + 1,
                    self.MAX_RETRIES,
                )

                time.sleep(delay)

            except Exception:
                logger.exception(
                    "Gemini response generation failed."
                )
                raise


gemini_service = GeminiService()