from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resource import Resource
from app.routers.auth import router as auth_router
from app.routers.interpretation_demo import router as interpretation_demo_router
from app.routers.interpretations import router as interpretations_router
from app.routers.resources import router as resources_router
from app.schemas.resource import ResourceResponse


class AccessRequestCreate(BaseModel):
    resource_id: int
    permission: str
    duration_days: int = Field(ge=1, le=30)
    purpose: str = Field(min_length=10, max_length=500)


app = FastAPI(
    title="AskCess API",
    version="0.1.0",
)

app.include_router(resources_router) # Include the resources router in the main FastAPI app
app.include_router(interpretation_demo_router)
app.include_router(auth_router)
app.include_router(interpretations_router)

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "askcess-api",
    }

@app.post("/requests", status_code=201)
def create_access_request(request: AccessRequestCreate):
    return {
        "message": "Access request received.",
        "request": request,
    }
