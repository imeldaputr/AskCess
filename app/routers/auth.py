from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.user import User
from app.schemas.auth import DemoIdentity, DemoLogin
from app.services import demo_auth


router = APIRouter(prefix="/api/v1/auth", tags=["Demo authentication"])
SESSION_COOKIE = "askcess_demo_session"
Database = Annotated[Session, Depends(get_db)]
SessionCookie = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def require_demo_origin(origin: Annotated[str | None, Header()] = None) -> None:
    if origin is None or origin == "null" or origin != settings.demo_auth_origin:
        raise HTTPException(status_code=403, detail="Invalid request origin.")


def require_demo_user(db: Database, token: SessionCookie = None) -> User:
    user = demo_auth.get_session_user(db, token)
    if user is None:
        raise HTTPException(status_code=401, detail="No active demo session.")
    return user


@router.post("/demo-login", dependencies=[Depends(require_demo_origin)])
def login(
    data: DemoLogin, response: Response, db: Database, token: SessionCookie = None
) -> DemoIdentity:
    user = demo_auth.find_demo_user(db, data.account)
    if user is None:
        raise HTTPException(status_code=401, detail="Demo account unavailable.")
    identity = DemoIdentity.model_validate(user)
    session_token = demo_auth.start_session(db, user, token)
    response.set_cookie(
        SESSION_COOKIE,
        session_token,
        max_age=int(demo_auth.SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=settings.demo_cookie_secure,
        samesite="lax",
    )
    return identity


@router.get("/me")
def me(user: Annotated[User, Depends(require_demo_user)]) -> DemoIdentity:
    return DemoIdentity.model_validate(user)


@router.post("/logout", status_code=204, dependencies=[Depends(require_demo_origin)])
def logout(response: Response, db: Database, token: SessionCookie = None) -> None:
    demo_auth.revoke_session(db, token)
    db.commit()
    response.delete_cookie(
        SESSION_COOKIE, httponly=True, secure=settings.demo_cookie_secure, samesite="lax"
    )
