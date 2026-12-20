from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_session import UserSession


DEMO_ACCOUNTS = {"alice": "alice@demo.example.test"}
SESSION_LIFETIME = timedelta(hours=8)


def find_demo_user(db: Session, account: str) -> User | None:
    email = DEMO_ACCOUNTS.get(account)
    if email is None:
        return None
    return db.scalar(
        select(User).where(
            func.lower(User.email) == email,
            User.is_active.is_(True),
            User.is_admin.is_(False),
        )
    )


def start_session(db: Session, user: User, previous_token: str | None) -> str:
    revoke_session(db, previous_token)
    token = token_urlsafe(32)
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=_token_hash(token),
            expires_at=datetime.now(UTC) + SESSION_LIFETIME,
        )
    )
    db.commit()
    return token


def get_session_user(db: Session, token: str | None) -> User | None:
    if not token:
        return None
    return db.scalar(
        select(User)
        .join(UserSession, UserSession.user_id == User.id)
        .where(
            UserSession.token_hash == _token_hash(token),
            UserSession.expires_at > func.now(),
            func.lower(User.email).in_(tuple(DEMO_ACCOUNTS.values())),
            User.is_active.is_(True),
            User.is_admin.is_(False),
        )
    )


def revoke_session(db: Session, token: str | None) -> None:
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == _token_hash(token)))


def _token_hash(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()
