import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUser, MatchAnalysisServiceDep
from app.schemas.match_analysis import MatchAnalysisCreate, MatchAnalysisResponse, MatchAnalysisSummary
from app.services.cv_service import CVNotFound
from app.services.job_offer_service import JobOfferNotFound
from app.services.match_analysis_service import DocumentNotProcessed, MatchAnalysisNotFound, OfferHasNoSkills

router = APIRouter(prefix="/analyses", tags=["Analyses"])


# Analyses of other users return the same 404 as missing ones, so their existence is not revealed
def analysis_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match analysis not found")


@router.post(
    "",
    response_model=MatchAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyze how a CV matches a job offer"
)
def create_analysis(
        payload: MatchAnalysisCreate,
        current_user: CurrentUser,
        analysis_service: MatchAnalysisServiceDep
):
    """
    Saves a snapshot: later edits of the CV or the offer don't change it, analyzing the pair again adds a new one.
    """
    try:
        return analysis_service.create_analysis(current_user.id, payload)
    except CVNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CV not found")
    except JobOfferNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job offer not found")
    except DocumentNotProcessed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The CV or the job offer was saved before skill extraction and embeddings existed. Please add it again"
        )
    except OfferHasNoSkills:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="No skills from the dictionary were found in the job offer, so it can't be analyzed"
        )


@router.get(
    "",
    response_model=list[MatchAnalysisSummary],
    summary="List match analyses of the current user"
)
def list_analyses(
        current_user: CurrentUser,
        analysis_service: MatchAnalysisServiceDep,
        cv_id: Annotated[uuid.UUID | None, Query(description="Only analyses of this CV")] = None,
        offer_id: Annotated[uuid.UUID | None, Query(description="Only analyses of this job offer")] = None
):
    """
    Newest first. Items don't include the skill lists - use GET /analyses/{analysis_id} for details.
    """
    return analysis_service.list_analyses(current_user.id, cv_id, offer_id)


@router.get(
    "/{analysis_id}",
    response_model=MatchAnalysisResponse,
    summary="Get match analysis details"
)
def get_analysis(
        analysis_id: uuid.UUID,
        current_user: CurrentUser,
        analysis_service: MatchAnalysisServiceDep
):
    try:
        return analysis_service.get_analysis(analysis_id, current_user.id)
    except MatchAnalysisNotFound:
        raise analysis_not_found()


@router.delete(
    "/{analysis_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a match analysis"
)
def delete_analysis(
        analysis_id: uuid.UUID,
        current_user: CurrentUser,
        analysis_service: MatchAnalysisServiceDep
):
    try:
        analysis_service.delete_analysis(analysis_id, current_user.id)
    except MatchAnalysisNotFound:
        raise analysis_not_found()
