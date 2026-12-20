from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints


class DemoLogin(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    account: Annotated[str, StringConstraints(min_length=1, max_length=64)]


class DemoIdentity(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    roles: tuple[Literal["EMPLOYEE"], ...] = ("EMPLOYEE",)
