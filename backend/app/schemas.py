
from pydantic import BaseModel, Field
from typing import Literal


class CaseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    case_type: str = Field(default="Civil", max_length=80)
    age_days: int = Field(ge=0, le=20000)
    severity: float = Field(ge=0, le=10)
    complexity: float = Field(ge=0, le=10)
    public_interest: float = Field(ge=0, le=10)
    vulnerability: float = Field(ge=0, le=10)
    hearing_minutes: int = Field(default=60, ge=5, le=1440)
    status: Literal[
        "Pending",
        "Scheduled",
        "Under Review",
        "Closed",
    ] = "Pending"


class CaseRecord(CaseCreate):
    id: str
    priority_score: float
    priority_band: str
    explanation: str


class OptimizeRequest(BaseModel):
    cases: list[CaseRecord] | None = None

    # Genetic Algorithm parameters
    population_size: int = Field(default=40, ge=10, le=200)
    generations: int = Field(default=80, ge=10, le=500)
    mutation_rate: float = Field(default=0.15, ge=0.01, le=0.9)

    # Court scheduling constraints
    daily_available_minutes: int = Field(
        default=360,
        ge=30,
        le=1440,
        description="Total available hearing time per day in minutes",
    )

    max_cases_per_day: int = Field(
        default=6,
        ge=1,
        le=100,
        description="Maximum number of hearings scheduled per day",
    )

    max_daily_workload_minutes: int = Field(
        default=360,
        ge=30,
        le=1440,
        description="Maximum hearing workload per day in minutes",
    )


class ExplainRequest(BaseModel):
    case_id: str
    use_ai: bool = True
