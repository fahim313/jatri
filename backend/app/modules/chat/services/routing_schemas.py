
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class QuestionType(str, Enum):
    MIGRATION = "migration"
    AGENCY = "agency"
    JOB = "job"
    OUT_OF_SCOPE = "out_of_scope"


class QuestionRoute(BaseModel):
    question_types: list[QuestionType] = Field(
        min_length=1,
        description=(
            "All supported categories relevant to the user's question. "
            "Use out_of_scope only when no supported category applies."
        ),
    )

    response_language: Literal[
        "bangla",
        "banglish",
        "english",
    ] = Field(
        description=(
            "The language and writing style of the user's latest message."
        )
    )

    reasoning: str = Field(
        description="A brief explanation of the routing decision."
    )
