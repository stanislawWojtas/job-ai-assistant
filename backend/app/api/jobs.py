import uuid

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, JobOfferServiceDep
from app.schemas.job_offer import JobOfferCreate, JobOfferResponse, JobOfferSummary, JobOfferUpdate
from app.services.job_offer_service import JobOfferNotFound

router = APIRouter(prefix="/jobs", tags=["Jobs"])


# Offers of other users return the same 404 as missing ones, so their existence is not revealed
def job_offer_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job offer not found")


@router.post(
    "",
    response_model=JobOfferResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new job offer"
)
def create_job_offer(
        payload: JobOfferCreate,
        current_user: CurrentUser,
        job_offer_service: JobOfferServiceDep
):
    """
    Creates new offer
    """
    return job_offer_service.create_job_offer(current_user.id, payload)


@router.get(
    "",
    response_model=list[JobOfferSummary],
    summary="List job offers of the current user"
)
def list_job_offers(
        current_user: CurrentUser,
        job_offer_service: JobOfferServiceDep
):
    """
    Newest first. Items don't include the full description - use GET /jobs/{job_id} for details.
    """
    return job_offer_service.list_job_offers(current_user.id)


@router.get(
    "/{job_id}",
    response_model=JobOfferResponse,
    summary="Get job offer details"
)
def get_job_offer(
        job_id: uuid.UUID,
        current_user: CurrentUser,
        job_offer_service: JobOfferServiceDep
):
    try:
        return job_offer_service.get_job_offer(job_id, current_user.id)
    except JobOfferNotFound:
        raise job_offer_not_found()


@router.patch(
    "/{job_id}",
    response_model=JobOfferResponse,
    summary="Update a job offer"
)
def update_job_offer(
        job_id: uuid.UUID,
        payload: JobOfferUpdate,
        current_user: CurrentUser,
        job_offer_service: JobOfferServiceDep
):
    """
    Changing the description clears the extracted skills and embedding, as they no longer match the text.
    """
    try:
        return job_offer_service.update_job_offer(job_id, current_user.id, payload)
    except JobOfferNotFound:
        raise job_offer_not_found()


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a job offer"
)
def delete_job_offer(
        job_id: uuid.UUID,
        current_user: CurrentUser,
        job_offer_service: JobOfferServiceDep
):
    """
    Also deletes match analyses based on this offer.
    """
    try:
        job_offer_service.delete_job_offer(job_id, current_user.id)
    except JobOfferNotFound:
        raise job_offer_not_found()
