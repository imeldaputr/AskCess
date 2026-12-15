from pydantic import BaseModel, ConfigDict, Field


# Client -> API
# Validate data when creating a resource
class ResourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=5, max_length=500)


# Client -> API
# Validate field that will be updated
class ResourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, min_length=5, max_length=500)


# API -> Client
# Determine response model
class ResourceResponse(BaseModel):
    id: int
    name: str
    description: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)