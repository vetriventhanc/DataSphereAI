
import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.modules.nlp.assistant_service import assistant_service
from backend.app.modules.nlp.business_insights_service import (
    business_insights_ai_service,
)
from backend.app.modules.ingestion.service import (
    generate_business_insights,
)
from backend.app.database.dependencies import get_db
from fastapi import Depends
from sqlalchemy.orm import Session


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/nlp",
    tags=["AI Assistant"],
)


class AssistantRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="Question for the DataSphereAI Assistant.",
    )

    context: str | None = Field(
        default=None,
        max_length=15000,
        description="Optional dataset or analysis context.",
    )


class AssistantResponse(BaseModel):
    success: bool
    question: str
    answer: str


class BusinessInsightsAIResponse(BaseModel):
    success: bool
    dataset_id: str
    answer: str


@router.post(
    "/ask",
    response_model=AssistantResponse,
)
def ask_assistant(request: AssistantRequest):
    """Ask the DataSphereAI AI Assistant a question."""

    try:
        answer = assistant_service.ask(
            question=request.question,
            context=request.context,
        )

        return AssistantResponse(
            success=True,
            question=request.question,
            answer=answer,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("AI Assistant API request failed.")

        raise HTTPException(
            status_code=502,
            detail="The AI Assistant could not generate a response.",
        ) from exc


@router.post(
    "/business-insights/{dataset_id}",
    response_model=BusinessInsightsAIResponse,
)
def generate_ai_business_insights(
    dataset_id: str,
    db: Session = Depends(get_db),
):
    """Generate AI interpretations of calculated dataset insights."""

    try:
        calculated_insights = generate_business_insights(
            dataset_id,
            db,
        )

        answer = business_insights_ai_service.generate_insights(
            calculated_insights
        )

        return BusinessInsightsAIResponse(
            success=True,
            dataset_id=dataset_id,
            answer=answer,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception(
            "AI business insights generation failed."
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to generate AI business insights.",
        ) from exc
