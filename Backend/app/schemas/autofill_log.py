from typing import Optional

from pydantic import BaseModel, Field


class AutofillSummaryIn(BaseModel):
    ats: str
    filled: int = Field(ge=0)
    unresolved: int = Field(ge=0)
    pageUrl: Optional[str] = None


class AutofillBoardRate(BaseModel):
    ats: str
    label: str
    applied_jobs: int
    runs: int
    filled: int
    unresolved: int
    completion_pct: Optional[int] = None


class AutofillBoardsResponse(BaseModel):
    boards: list[AutofillBoardRate]
