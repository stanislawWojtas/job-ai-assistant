import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CoverLetterServiceDep, CurrentUser, cover_letter_rate_limiter
from app.schemas.cover_letter import CoverLetterCreate, CoverLetterResponse, CoverLetterUpdate
from app.services.cover_letter_service import CoverLetterNotFound
from app.services.llm_client import LLMNotConfigured, LLMRequestFailed
from app.services.match_analysis_service import MatchAnalysisNotFound

router = APIRouter(prefix="/cover-letters", tags=["Cover letters"])


# Letters of other users return the same 404 as missing ones, so their existence is not revealed
def cover_letter_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cover letter not found")


@router.post(
    "",
    response_model=CoverLetterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a cover letter from a match analysis"
)
def generate_cover_letter(
        payload: CoverLetterCreate,
        current_user: CurrentUser,
        cover_letter_service: CoverLetterServiceDep
):
    """
    The LLM writes the letter only from the skills matched by the analysis. unsupported_skills lists
    skills of the letter outside them; the letter is saved anyway, for the user to review and edit.
    """
    if not cover_letter_rate_limiter.allow(str(current_user.id)):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many cover letters generated. Please try again later"
        )
    try:
        return cover_letter_service.generate_cover_letter(current_user.id, payload)
    except MatchAnalysisNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match analysis not found")
    except LLMNotConfigured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cover letter generation is not configured on the server"
        )
    except LLMRequestFailed:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The language model did not return a cover letter. Please try again later"
        )


@router.get(
    "",
    response_model=list[CoverLetterResponse],
    summary="List cover letters of the current user"
)
def list_cover_letters(
        current_user: CurrentUser,
        cover_letter_service: CoverLetterServiceDep,
        match_analysis_id: Annotated[uuid.UUID | None, Query(description="Only letters of this analysis")] = None
):
    """
    Newest first.
    """
    return cover_letter_service.list_cover_letters(current_user.id, match_analysis_id)


@router.get(
    "/{letter_id}",
    response_model=CoverLetterResponse,
    summary="Get a cover letter"
)
def get_cover_letter(
        letter_id: uuid.UUID,
        current_user: CurrentUser,
        cover_letter_service: CoverLetterServiceDep
):
    try:
        return cover_letter_service.get_cover_letter(letter_id, current_user.id)
    except CoverLetterNotFound:
        raise cover_letter_not_found()


@router.patch(
    "/{letter_id}",
    response_model=CoverLetterResponse,
    summary="Edit the text of a cover letter"
)
def update_cover_letter(
        letter_id: uuid.UUID,
        payload: CoverLetterUpdate,
        current_user: CurrentUser,
        cover_letter_service: CoverLetterServiceDep
):
    """
    Does not call the LLM. unsupported_skills is computed again for the new text.
    """
    try:
        return cover_letter_service.update_cover_letter(letter_id, current_user.id, payload)
    except CoverLetterNotFound:
        raise cover_letter_not_found()


@router.delete(
    "/{letter_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a cover letter"
)
def delete_cover_letter(
        letter_id: uuid.UUID,
        current_user: CurrentUser,
        cover_letter_service: CoverLetterServiceDep
):
    try:
        cover_letter_service.delete_cover_letter(letter_id, current_user.id)
    except CoverLetterNotFound:
        raise cover_letter_not_found()
