from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app import experiment
from app.auth import current_user
from app.config import Settings, get_settings
from app.db import get_session
from app.models import (
    ExperimentOverview,
    ExperimentQuestion,
    ExperimentSearchRequest,
    ExperimentSearchResult,
    User,
)

router = APIRouter(prefix="/experiment", tags=["experiment"])


@router.get("", response_model=ExperimentOverview)
def get_overview(
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    _: User = Depends(current_user),
) -> ExperimentOverview:
    """The experiment's design, settings and results, and what live search can use."""
    return experiment.overview(session, settings)


@router.get("/questions", response_model=list[ExperimentQuestion])
def get_questions(
    settings: Settings = Depends(get_settings),
    _: User = Depends(current_user),
) -> list[ExperimentQuestion]:
    """Every question the main run used."""
    return experiment.questions(settings)


@router.post("/search", response_model=ExperimentSearchResult)
def post_search(
    request: ExperimentSearchRequest,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    _: User = Depends(current_user),
) -> ExperimentSearchResult:
    """Search the experiment's books with the chosen methods."""
    try:
        return experiment.run_search(session, settings, request)
    except experiment.QuestionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="No question of the run has this id") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
