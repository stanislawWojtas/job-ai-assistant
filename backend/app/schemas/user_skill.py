from typing import Annotated

from pydantic import BaseModel, Field

from app.core.constants import POSTGRES_INTEGER_MAX


class UserSkillsUpdate(BaseModel):
    # The upper bound keeps oversized IDs from reaching the query, where PostgreSQL would reject them with an error
    skill_ids: list[Annotated[int, Field(le=POSTGRES_INTEGER_MAX)]] = Field(
        ...,
        description="IDs of dictionary skills; replaces the whole profile, an empty list clears it"
    )
