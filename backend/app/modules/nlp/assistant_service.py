import logging

from backend.app.modules.nlp.gemini_service import gemini_service


logger = logging.getLogger(__name__)


class AssistantService:
    """Provides AI-powered assistance for DataSphereAI."""

    SYSTEM_INSTRUCTION = """
    You are DataSphereAI Assistant, an expert data analytics assistant.

    Your responsibilities include:

    1. Explaining data analytics and data science concepts.
    2. Helping users write and understand Python, Pandas and SQL.
    3. Recommending data cleaning techniques.
    4. Explaining exploratory data analysis (EDA).
    5. Explaining machine learning algorithms and evaluation metrics.
    6. Helping users interpret dataset summaries and analysis results.

    Guidelines:

    - Give accurate, practical and beginner-friendly explanations.
    - Use clear headings and examples when useful.
    - Format Python and SQL examples using Markdown code blocks.
    - Never invent dataset statistics or analysis results.
    - If dataset information is not provided, ask the user to provide it.
    - Do not claim to have executed code or queries.
    - Do not expose API keys, passwords or confidential information.
    - Keep answers focused on the user's question.
    """

    def ask(
        self,
        question: str,
        context: str | None = None,
    ) -> str:
        """Generate an answer to a user's question."""

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty.")

        if len(question) > 10000:
            raise ValueError(
                "Question is too long. Maximum length is 10,000 characters."
            )

        prompt = question.strip()

        if context:
            prompt = (
                "Relevant DataSphereAI context:\n"
                f"{context[:15000]}\n\n"
                "User question:\n"
                f"{prompt}"
            )

        try:
            return gemini_service.generate_response(
                prompt=prompt,
                system_instruction=self.SYSTEM_INSTRUCTION,
            )

        except Exception:
            logger.exception("AI Assistant failed to answer the question.")
            raise


assistant_service = AssistantService()