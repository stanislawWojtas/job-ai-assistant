from fastapi import APIRouter, status, HTTPException, Depends
from app.schemas.job_offer import JobOfferCreate, JobOfferResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.job_offer import JobOffer
import uuid

router = APIRouter(prefix="/jobs", tags=["Jobs"])

@router.post(
    "",
    response_model=JobOfferResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new job offer"
)
def create_job_offer(
        payload: JobOfferCreate,
        db: Session = Depends(get_db)
):
    """
    Creates new offer
    """
    mock_user_id = uuid.UUID("968307d2-9fb7-47c6-a6c1-8eae7fa9eccf")

    db_job = JobOffer(
        title=payload.title,
        description=payload.description,
        user_id=mock_user_id
    )

    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    return db_job