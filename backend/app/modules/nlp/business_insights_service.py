
import json
import logging

from backend.app.modules.nlp.gemini_service import gemini_service


logger = logging.getLogger(__name__)


class BusinessInsightsAIService:
    """Generates AI-powered interpretations of calculated business insights."""

    SYSTEM_INSTRUCTION = """
    You are DataSphereAI Business Insights Analyst.

    Your role is to interpret business findings calculated by the
    DataSphereAI analytics engine.

    RULES:

    1. Use only the supplied analytical findings.
    2. Never invent statistics, metrics, products, categories or trends.
    3. Preserve all supplied numerical values accurately.
    4. Distinguish observed facts from interpretations and recommendations.
    5. Identify business opportunities and potential risks.
    6. Provide practical recommendations supported by the evidence.
    7. Never infer profitability or profit margins from revenue or prices.
    8. Do not assume a currency when none is specified.
    9. Statistical anomalies are not automatically errors or fraud.
    10. Mention limitations when the available data is insufficient.

    FORMAT YOUR RESPONSE USING THESE SECTIONS:

    # Executive Interpretation

    Summarize the most important business findings.

    # Key Business Opportunities

    Identify evidence-supported opportunities.

    # Potential Business Risks

    Discuss observed patterns that deserve attention.

    # Strategic Recommendations

    Provide five practical, evidence-based recommendations.

    # Data Limitations

    Explain what cannot be concluded from the supplied findings.

    Write professionally and clearly for business managers.
    """

    def generate_insights(self, calculated_insights: dict) -> str:
        """Interpret backend-calculated business findings using Gemini."""

        if not isinstance(calculated_insights, dict):
            raise ValueError("Business insights must be a dictionary.")

        if not calculated_insights.get("insights"):
            raise ValueError(
                "No calculated business insights are available."
            )

        context = json.dumps(
            calculated_insights,
            indent=2,
            ensure_ascii=False,
            default=str,
        )

        if len(context) > 15000:
            raise ValueError(
                "Business insights context exceeds 15,000 characters."
            )

        prompt = (
            "Analyze the following calculated DataSphereAI business "
            "insights and provide an evidence-based interpretation.\n\n"
            "CALCULATED BUSINESS FINDINGS:\n"
            f"{context}"
        )

        try:
            return gemini_service.generate_response(
                prompt=prompt,
                system_instruction=self.SYSTEM_INSTRUCTION,
            )

        except Exception:
            logger.exception(
                "Gemini business insights generation failed."
            )
            raise


business_insights_ai_service = BusinessInsightsAIService()
