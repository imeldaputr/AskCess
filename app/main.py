from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resource import Resource


class AccessRequestCreate(BaseModel):
    resource_id: int
    permission: str
    duration_days: int = Field(ge=1, le=30)
    purpose: str = Field(min_length=10, max_length=500)


app = FastAPI(
    title="AskCess API",
    version="0.1.0",
)

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "askcess-api",
    }

@app.get("/resources")
def get_resources(db: Session = Depends(get_db)): # call get_db() to get a database session
    resources = db.query(Resource).all() # SELECT * FROM resources
    return resources

@app.post("/requests", status_code=201)
def create_access_request(request: AccessRequestCreate):
    return {
        "message": "Access request received.",
        "request": request,
    }