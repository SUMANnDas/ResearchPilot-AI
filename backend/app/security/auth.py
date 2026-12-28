"""Supabase JWT verification dependency for protected FastAPI endpoints."""

import asyncio
import logging
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status
from supabase import Client, create_client

from app.core.config import Settings, get_settings

logger = logging.getLogger("researchpilot.security.auth")


@dataclass(frozen=True)
class AuthenticatedUser:
    """Verified Supabase user identity extracted from a validated Bearer JWT."""

    id: str
    email: str | None = None
    display_name: str | None = None
    avatar_url: str | None = None


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid Bearer token.",
        )
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header format. Expected 'Bearer <token>'.",
        )
    return parts[1].strip()


def _verify_token_sync(settings: Settings, token: str) -> AuthenticatedUser:
    client: Client = create_client(settings.supabase_url, settings.supabase_anon_key)
    response = client.auth.get_user(token)
    user = getattr(response, "user", None)
    if user is None or not getattr(user, "id", None):
        raise ValueError("Token did not resolve to a valid user.")
    metadata = getattr(user, "user_metadata", None) or {}
    display_name = (
        metadata.get("full_name") or metadata.get("name") or None
    )
    avatar_url = metadata.get("avatar_url") or None
    return AuthenticatedUser(
        id=str(user.id),
        email=getattr(user, "email", None),
        display_name=str(display_name).strip() if display_name else None,
        avatar_url=str(avatar_url).strip() if avatar_url else None,
    )


async def get_current_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    """Independently verify Supabase Bearer JWT on protected endpoints."""
    token = _extract_bearer_token(authorization)
    if not settings.is_supabase_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase authentication is not configured yet.",
        )
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_verify_token_sync, settings, token),
            timeout=10,
        )
    except HTTPException:
        raise
    except Exception:
        logger.info("Rejected invalid or expired Supabase JWT.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session token is invalid or expired. Please sign in again.",
        ) from None
