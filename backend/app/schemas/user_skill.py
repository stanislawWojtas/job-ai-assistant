from typing import Annotated

from pydantic import BaseModel, Field

from app.core.constants import POSTGRES_INTEGER_MAX


class UserSkillsUpdate(BaseModel):
    # Primary keys are positive INTEGERs; IDs outside that range would make PostgreSQL fail the query with an error
    skill_ids: list[Annotated[int, Field(gt=0, le=POSTGRES_INTEGER_MAX)]] = Field(
        ...,
        description="IDs of dictionary skills; replaces the whole profile, an empty list clears it"
    )
