from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, SkillServiceDep
from app.schemas.skill import SkillResponse
from app.schemas.user_skill import UserSkillsUpdate
from app.services.skill_service import UnknownSkillIds

router = APIRouter(tags=["Skills"])


@router.get(
    "/skills",
    response_model=list[SkillResponse],
    summary="List the skill dictionary"
)
def list_skills(
        current_user: CurrentUser,
        skill_service: SkillServiceDep
):
    """
    Whole dictionary, sorted by name.
    """
    return skill_service.list_skills()


@router.get(
    "/me/skills",
    response_model=list[SkillResponse],
    summary="Get the skill profile of the current user"
)
def get_my_skills(
        current_user: CurrentUser,
        skill_service: SkillServiceDep
):
    """
    Skills confirmed by the user, sorted by name.
    """
    return skill_service.get_user_skills(current_user.id)


@router.put(
    "/me/skills",
    response_model=list[SkillResponse],
    status_code=status.HTTP_200_OK,
    summary="Replace the skill profile of the current user"
)
def set_my_skills(
        payload: UserSkillsUpdate,
        current_user: CurrentUser,
        skill_service: SkillServiceDep
):
    """
    Replaces the whole profile and returns its new state. An empty list clears it.
    Unknown skill IDs return 422 and leave the profile unchanged.
    """
    try:
        return skill_service.set_user_skills(current_user.id, payload.skill_ids)
    except UnknownSkillIds as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc)
        )
