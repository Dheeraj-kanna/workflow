from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.user import User, UserSettings
from app.services.audit_service import log_activity


async def ensure_user_settings(db: AsyncSession, user_id: str) -> UserSettings:
    res = await db.execute(select(UserSettings).where(UserSettings.user_id == user_id))
    settings = res.scalar_one_or_none()
    if not settings:
        settings = UserSettings(user_id=user_id)
        db.add(settings)
        await db.flush()
    return settings


async def register_local_user(
    db: AsyncSession, *, email: str, name: str, password: str
) -> User:
    normalized_email = email.strip().lower()
    existing = await db.execute(select(User).where(User.email == normalized_email))
    if existing.scalar_one_or_none():
        raise ValueError("An account with this email already exists.")

    user = User(
        email=normalized_email,
        name=name.strip() or normalized_email.split("@")[0],
        auth_provider="local",
        password_hash=hash_password(password),
    )
    db.add(user)
    await db.flush()
    await ensure_user_settings(db, user.id)
    await log_activity(
        db,
        user_id=user.id,
        action="user.registered",
        resource_type="user",
        resource_id=user.id,
        details={"auth_provider": "local"},
    )
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate_local_user(
    db: AsyncSession, *, email: str, password: str
) -> User | None:
    normalized_email = email.strip().lower()
    res = await db.execute(select(User).where(User.email == normalized_email))
    user = res.scalar_one_or_none()
    if not user or not user.password_hash:
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    await ensure_user_settings(db, user.id)
    await log_activity(
        db,
        user_id=user.id,
        action="user.login",
        resource_type="user",
        resource_id=user.id,
        details={"auth_provider": "local"},
    )
    await db.commit()
    return user


async def upsert_google_user(
    db: AsyncSession,
    *,
    google_sub: str,
    email: str,
    name: str,
    avatar_url: str | None = None,
) -> User:
    normalized_email = email.strip().lower()
    res = await db.execute(select(User).where(User.google_sub == google_sub))
    user = res.scalar_one_or_none()
    if not user:
        res = await db.execute(select(User).where(User.email == normalized_email))
        user = res.scalar_one_or_none()

    if user:
        if not user.is_active:
            raise ValueError("This account has been deactivated.")
        user.google_sub = google_sub
        user.name = name or user.name
        if avatar_url:
            user.avatar_url = avatar_url
        user.auth_provider = "google"
    else:
        user = User(
            email=normalized_email,
            name=name or normalized_email.split("@")[0],
            avatar_url=avatar_url,
            auth_provider="google",
            google_sub=google_sub,
        )
        db.add(user)
        await db.flush()

    await ensure_user_settings(db, user.id)
    await log_activity(
        db,
        user_id=user.id,
        action="user.login",
        resource_type="user",
        resource_id=user.id,
        details={"auth_provider": "google"},
    )
    await db.commit()
    await db.refresh(user)
    return user
