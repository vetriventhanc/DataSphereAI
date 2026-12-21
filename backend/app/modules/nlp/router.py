import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.modules.nlp.assistant_service import assistant_service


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