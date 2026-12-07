from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, computed_field, model_validator
from processors.age import datetime_to_age_string
from sponsorship.h1b import recent_sponsor_filings as h1b_filings
from sponsorship.h1b import recent_sponsor_name as h1b_employer_name


def infer_ats_source(apply_url: Optional[str], fallback: str) -> str:
    if not apply_url:
        return fallback

    url = apply_url.lower()
    if "greenhouse" in url or "gh_jid=" in url:
        return "Greenhouse"
    if "lever.co" in url:
        return "Lever"
    if "ashbyhq.com" in url or "ashby" in url:
        return "Ashby"
    if "myworkdayjobs.com" in url or "workday" in url:
        return "Workday"
    if "icims.com" in url:
        return "iCIMS"
    if "smartrecruiters.com" in url:
        return "SmartRecruiters"
    if "jobvite.com" in url:
        return "Jobvite"
    return fallback


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    company: str
    role: str
    location: str
    apply_url: Optional[str]
    age: str
    posted_at: Optional[datetime] = None
    source: str
    faang: bool
    no_sponsorship: bool
    citizenship_required: bool
    clearance_required: bool = False
    advanced_degree: bool
    closed: bool
    min_years_required: Optional[float] = None
    applied: bool = False
    applied_at: Optional[datetime] = None
    follow_up_on: Optional[date] = None
    saved: bool = False
    saved_at: Optional[datetime] = None
    flagged: bool = False
    flagged_at: Optional[datetime] = None
    ats: Optional[str] = None
    external_id: Optional[str] = None
    role_family: Optional[str] = None
    is_active: bool = True
    sponsorship_available: Optional[bool] = None
    sponsorship_match: Optional[str] = None
    sponsorship_confidence: float = 0.0

    @computed_field  # type: ignore[prop-decorator]
    @property
    def recent_sponsor(self) -> bool:
        """True when FY2026 certified software H-1B filings match this company."""
        return h1b_filings(self.company) > 0

    @computed_field  # type: ignore[prop-decorator]
    @property
    def recent_sponsor_filings(self) -> int:
        return h1b_filings(self.company)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def recent_sponsor_name(self) -> Optional[str]:
        return h1b_employer_name(self.company)
    created_at: datetime
    updated_at: datetime
    # Populated when listing with ?resumeId=… from saved resume_analyses.
    match_score: Optional[int] = None

    @model_validator(mode="after")
    def refresh_age_from_posted_at(self) -> "JobResponse":
        """Show age from the stored timestamp so a stale ``3d`` string cannot linger."""
        if self.posted_at is not None:
            self.age = datetime_to_age_string(self.posted_at)
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def ats_source(self) -> str:
        if self.ats:
            return self.ats.title() if self.ats.islower() else self.ats
        return infer_ats_source(self.apply_url, self.source)


class JobStats(BaseModel):
    total: int
    applied: int
    remaining: int
    saved: int = 0
    flagged: int = 0
    # Visible roles (the same set as ``total``) whose description is still empty.
    missing_description: int = 0
    missing_description_pct: int = 0


class JobListResponse(BaseModel):
    jobs: list[JobResponse]
    total: int
    has_more: bool
    stats: JobStats


class AppliedUpdate(BaseModel):
    applied: bool


class FollowUpUpdate(BaseModel):
    follow_up_on: Optional[date] = None


class SavedUpdate(BaseModel):
    saved: bool


class FlaggedUpdate(BaseModel):
    flagged: bool
