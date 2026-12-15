from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resource import Resource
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

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "askcess-api",
    }

@app.get("/resources", response_model=list[ResourceResponse])
def get_resources(db: Session = Depends(get_db)): # call get_db() to get a database session
    return db.query(Resource).all() # SELECT * FROM resources

@app.get("/resources/{resource_id}", response_model=ResourceResponse)
def get_resource(resource_id: int, db: Session = Depends(get_db)):
    resource = db.query(Resource).filter(
        Resource.id == resource_id
    ).first() # Take first result of query, or None if no results found

    if resource is None:
        raise HTTPException(
            status_code=404,
            detail="Resource not found",
        )

    return resource

@app.post("/requests", status_code=201)
def create_access_request(request: AccessRequestCreate):
    return {
        "message": "Access request received.",
        "request": request,
    }