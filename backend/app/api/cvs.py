import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.api.deps import CurrentUser, CVServiceDep
from app.schemas.cv import CVDocumentCreate, CVDocumentResponse, CVDocumentSummary, CVDocumentUpdate
from app.services.cv_service import CVNotFound
from app.services.pdf_text_extractor import MAX_PDF_SIZE_BYTES, InvalidPDF, PDFHasNoText, PDFTooLarge

router = APIRouter(prefix="/cvs", tags=["CVs"])

# Other users' CVs return the same 404 as missing ones, so their existence is not revealed
def cv_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CV not found")


@router.post(
    "",
    response_model=CVDocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a CV from pasted text"
)
def create_cv(
        payload: CVDocumentCreate,
        current_user: CurrentUser,
        cv_service: CVServiceDep
):
    return cv_service.create_cv(current_user.id, payload)


@router.post(
    "/upload",
    response_model=CVDocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a CV from a PDF file"
)
def upload_cv(
        name: Annotated[str, Form(min_length=1, max_length=100, description="Name of the CV variant")],
        file: Annotated[UploadFile, File(description="PDF with a text layer, max 5 MB (scans are not supported)")],
        current_user: CurrentUser,
        cv_service: CVServiceDep
):
    """
    Extracts the text layer of the PDF and stores it as the CV content.
    """
    # Read at most one byte over the limit so huge uploads are never loaded into memory
    data = file.file.read(MAX_PDF_SIZE_BYTES + 1)
    try:
        return cv_service.create_cv_from_pdf(current_user.id, name, data)
    except PDFTooLarge:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="PDF file is larger than 5 MB"
        )
    except InvalidPDF:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="File is not a valid PDF"
        )
    except PDFHasNoText:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Could not extract text from the PDF (it may be a scan). Please paste the CV text manually"
        )


@router.get(
    "",
    response_model=list[CVDocumentSummary],
    summary="List CVs of the current user"
)
def list_cvs(
        current_user: CurrentUser,
        cv_service: CVServiceDep
):
    """
    Newest first. Items don't include the full CV text - use GET /cvs/{cv_id} for details.
    """
    return cv_service.list_cvs(current_user.id)


@router.get(
    "/{cv_id}",
    response_model=CVDocumentResponse,
    summary="Get CV details"
)
def get_cv(
        cv_id: uuid.UUID,
        current_user: CurrentUser,
        cv_service: CVServiceDep
):
    try:
        return cv_service.get_cv(cv_id, current_user.id)
    except CVNotFound:
        raise cv_not_found()


@router.patch(
    "/{cv_id}",
    response_model=CVDocumentResponse,
    summary="Update CV name and/or content"
)
def update_cv(
        cv_id: uuid.UUID,
        payload: CVDocumentUpdate,
        current_user: CurrentUser,
        cv_service: CVServiceDep
):
    """
    Changing the content clears the extracted skills and embedding, as they no longer match the text.
    """
    try:
        return cv_service.update_cv(cv_id, current_user.id, payload)
    except CVNotFound:
        raise cv_not_found()


@router.delete(
    "/{cv_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a CV"
)
def delete_cv(
        cv_id: uuid.UUID,
        current_user: CurrentUser,
        cv_service: CVServiceDep
):
    """
    Also deletes match analyses based on this CV.
    """
    try:
        cv_service.delete_cv(cv_id, current_user.id)
    except CVNotFound:
        raise cv_not_found()
