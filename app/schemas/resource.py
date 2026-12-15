from pydantic import BaseModel, ConfigDict


class ResourceResponse(BaseModel):
    id: int
    name: str
    description: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)