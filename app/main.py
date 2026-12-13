from fastapi import FastAPI
from pydantic import BaseModel, Field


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
def get_resources():
    return [
        {
            "id": 1,
            "name": "Finance Database",
            "permissions": ["read", "write"],
        },
        {
            "id": 2,
            "name": "Marketing Dashboard",
            "permissions": ["read"],
        }
    ]

@app.post("/requests", status_code=201)
def create_access_request(request: AccessRequestCreate):
    return {
        "message": "Access request received.",
        "request": request,
    }