import asyncio
import hmac
import json
import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import auth_rate_limiter, rate_limit_dependency
from app.core.security import (
    create_session_token,
    create_short_lived_token,
    generate_csrf_token,
    verify_short_lived_token,
)
from app.models.user import User
from app.schemas import GoogleAuthRequest, LoginRequest, OAuthExchangeRequest, RegisterRequest
from app.services.auth_service import (
    authenticate_local_user,
    ensure_user_settings,
    register_local_user,
    upsert_google_user,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, user: User) -> str:
    settings = get_settings()
    token = create_session_token(user.id, user.email)
    is_prod = settings.APP_ENV == "production"
    # Cross-site Netlify -> Render cookies require SameSite=None and Secure=True in production
    samesite_policy = "none" if is_prod else "lax"
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite=samesite_policy,
        secure=is_prod,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        path="/",
    )
    response.set_cookie(
        key="onespace_csrf",
        value=generate_csrf_token(),
        httponly=False,
        samesite=samesite_policy,
        secure=is_prod,
        max_age=settings.SESSION_MAX_AGE_SECONDS,
        path="/",
    )
    return token


def _serialize_user(user: User, settings_obj) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "avatar_url": user.avatar_url,
        "auth_provider": user.auth_provider,
        "created_at": user.created_at,
        "settings": {
            "theme": settings_obj.theme,
            "default_provider_slug": settings_obj.default_provider_slug,
            "default_model_id": settings_obj.default_model_id,
            "routing_mode": settings_obj.routing_mode,
            "auto_fallback_enabled": settings_obj.auto_fallback_enabled,
            "require_fallback_confirmation": settings_obj.require_fallback_confirmation,
            "preferred_fallback_providers": json.loads(settings_obj.preferred_fallback_providers_json),
            "max_estimated_request_cost_usd": settings_obj.max_estimated_request_cost_usd,
        },
    }


@router.get("/config")
async def auth_config():
    settings = get_settings()
    return {
        "google_oauth_enabled": settings.google_oauth_configured,
        "google_redirect_enabled": settings.google_redirect_oauth_configured,
        "google_client_id": settings.GOOGLE_CLIENT_ID if settings.google_id_token_configured else None,
        "dev_auth_enabled": settings.ENABLE_DEV_AUTH,
    }


@router.post("/register", dependencies=[Depends(rate_limit_dependency(auth_rate_limiter))])
async def register(
    body: RegisterRequest, response: Response, db: AsyncSession = Depends(get_db)
):
    settings = get_settings()
    if not settings.ENABLE_DEV_AUTH:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Local registration is disabled. Please sign in with Google.",
        )
    try:
        user = await register_local_user(
            db, email=body.email, name=body.name, password=body.password
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    user_settings = await ensure_user_settings(db, user.id)
    token = _set_session_cookie(response, user)
    return {"user": _serialize_user(user, user_settings), "access_token": token}


@router.post("/login", dependencies=[Depends(rate_limit_dependency(auth_rate_limiter))])
async def login(
    body: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)
):
    settings = get_settings()
    if not settings.ENABLE_DEV_AUTH:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Local login is disabled. Please sign in with Google.",
        )
    user = await authenticate_local_user(db, email=body.email, password=body.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    user_settings = await ensure_user_settings(db, user.id)
    token = _set_session_cookie(response, user)
    return {"user": _serialize_user(user, user_settings), "access_token": token}


@router.post("/logout")
async def logout(response: Response):
    settings = get_settings()
    is_prod = settings.APP_ENV == "production"
    samesite_policy = "none" if is_prod else "lax"
    response.delete_cookie(
        settings.SESSION_COOKIE_NAME, path="/", samesite=samesite_policy, secure=is_prod
    )
    response.delete_cookie(
        "onespace_csrf", path="/", samesite=samesite_policy, secure=is_prod
    )
    return {"ok": True}


@router.get("/me")
async def me(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    user_settings = await ensure_user_settings(db, user.id)
    return {"user": _serialize_user(user, user_settings)}


@router.post("/google", dependencies=[Depends(rate_limit_dependency(auth_rate_limiter))])
async def google_id_token_login(
    body: GoogleAuthRequest, response: Response, db: AsyncSession = Depends(get_db)
):
    """Verify a Google Identity Services ID token server-side and establish a session."""
    settings = get_settings()
    if not settings.google_id_token_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Sign-In is not configured on this server. Set GOOGLE_CLIENT_ID.",
        )

    try:
        idinfo = await asyncio.to_thread(
            google_id_token.verify_oauth2_token,
            body.credential,
            google_requests.Request(),
            settings.GOOGLE_CLIENT_ID,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google credential.",
        ) from exc

    issuer = idinfo.get("iss")
    if issuer not in ("accounts.google.com", "https://accounts.google.com"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token issuer.",
        )

    google_sub = idinfo.get("sub")
    email = idinfo.get("email")
    if not google_sub or not email or not idinfo.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account email is missing or not verified.",
        )

    try:
        user = await upsert_google_user(
            db,
            google_sub=google_sub,
            email=email,
            name=idinfo.get("name") or email.split("@")[0],
            avatar_url=idinfo.get("picture"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    user_settings = await ensure_user_settings(db, user.id)
    token = _set_session_cookie(response, user)
    return {"user": _serialize_user(user, user_settings), "access_token": token}


@router.get("/google/login")
async def google_login():
    settings = get_settings()
    if not settings.google_redirect_oauth_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth redirect flow is not configured on this server. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.",
        )
    nonce = secrets.token_urlsafe(24)
    state = create_short_lived_token(nonce, purpose="oauth_state", ttl_seconds=600)
    params = urlencode(
        {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.effective_google_redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "offline",
            "prompt": "select_account",
            "state": state,
        }
    )
    resp = RedirectResponse(url=f"https://accounts.google.com/o/oauth2/v2/auth?{params}")
    resp.set_cookie(
        "oauth_state",
        state,
        httponly=True,
        samesite="lax",
        secure=settings.APP_ENV == "production",
        max_age=600,
        path="/",
    )
    return resp


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    frontend_url = settings.FRONTEND_URL.rstrip("/")
    if error or not code:
        return RedirectResponse(url=f"{frontend_url}/signin?error=google_auth_failed")

    expected_state = request.cookies.get("oauth_state")
    if (
        not expected_state
        or not state
        or not hmac.compare_digest(expected_state, state)
        or not verify_short_lived_token(state, "oauth_state")
    ):
        return RedirectResponse(url=f"{frontend_url}/signin?error=invalid_oauth_state")

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            token_resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": settings.effective_google_redirect_uri,
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                return RedirectResponse(url=f"{frontend_url}/signin?error=google_token_error")
            tokens = token_resp.json()
            access_token = tokens.get("access_token")
            if not access_token:
                return RedirectResponse(url=f"{frontend_url}/signin?error=google_token_error")

            userinfo_resp = await client.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if userinfo_resp.status_code != 200:
                return RedirectResponse(url=f"{frontend_url}/signin?error=google_userinfo_error")
            profile = userinfo_resp.json()
    except httpx.HTTPError:
        return RedirectResponse(url=f"{frontend_url}/signin?error=google_token_error")

    if not profile.get("email") or not profile.get("sub") or profile.get("email_verified") is False:
        return RedirectResponse(url=f"{frontend_url}/signin?error=google_email_unverified")

    try:
        user = await upsert_google_user(
            db,
            google_sub=profile["sub"],
            email=profile["email"],
            name=profile.get("name", profile["email"].split("@")[0]),
            avatar_url=profile.get("picture"),
        )
    except ValueError:
        return RedirectResponse(url=f"{frontend_url}/signin?error=account_inactive")

    exchange_code = create_short_lived_token(
        user.id, purpose="oauth_exchange", ttl_seconds=60, extra={"email": user.email}
    )
    redirect = RedirectResponse(
        url=f"{frontend_url}/auth/callback?{urlencode({'code': exchange_code})}"
    )
    _set_session_cookie(redirect, user)
    redirect.delete_cookie(
        "oauth_state",
        path="/",
        samesite="lax",
        secure=settings.APP_ENV == "production",
    )
    return redirect


@router.post(
    "/oauth/exchange", dependencies=[Depends(rate_limit_dependency(auth_rate_limiter))]
)
async def exchange_oauth_code(
    body: OAuthExchangeRequest, response: Response, db: AsyncSession = Depends(get_db)
):
    """Exchange a short-lived OAuth callback code for a session cookie and access token."""
    payload = verify_short_lived_token(body.code, "oauth_exchange")
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired OAuth exchange code.",
        )

    res = await db.execute(
        select(User).where(User.id == payload["sub"], User.is_active.is_(True))
    )
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )

    user_settings = await ensure_user_settings(db, user.id)
    token = _set_session_cookie(response, user)
    return {"user": _serialize_user(user, user_settings), "access_token": token}
