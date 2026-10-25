from fastapi import APIRouter, status

from app.api.deps import CurrentUser, JobOfferServiceDep
from app.schemas.job_offer import JobOfferCreate, JobOfferResponse

router = APIRouter(prefix="/jobs", tags=["Jobs"])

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
