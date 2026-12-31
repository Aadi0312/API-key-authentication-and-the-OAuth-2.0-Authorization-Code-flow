import os
import secrets
from urllib.parse import urlencode

import httpx #type:ignore
from fastapi import APIRouter, Cookie, HTTPException, Request, Response, status #type:ignore
from fastapi.responses import RedirectResponse #type:ignore

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"
STATE_COOKIE_NAME = "gh_oauth_state"

router = APIRouter(tags=["github-oauth"])


def _mask_token(token: str) -> str:
    prefix = token.split("_", 1)[0] if "_" in token else token[:3]
    return f"{prefix}_****"


def _get_oauth_config() -> tuple[str, str, str, str]:
    client_id = os.getenv("GITHUB_CLIENT_ID", "").strip()
    client_secret = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
    redirect_uri = os.getenv(
        "GITHUB_REDIRECT_URI", "http://localhost:8000/callback"
    ).strip()
    scope = os.getenv("GITHUB_SCOPE", "read:user").strip()

    if not client_id or not client_secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="GITHUB_CLIENT_ID or GITHUB_CLIENT_SECRET is missing in .env",
        )
    return client_id, client_secret, redirect_uri, scope


@router.get("/login")
def login(request: Request) -> RedirectResponse:
    client_id, _, redirect_uri, scope = _get_oauth_config()
    state = secrets.token_urlsafe(32)

    query = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "scope": scope,
            "state": state,
        }
    )
    response = RedirectResponse(
        url=f"{GITHUB_AUTHORIZE_URL}?{query}",
        status_code=status.HTTP_302_FOUND,
    )
    is_https = request.url.scheme == "https"
    response.set_cookie(
        key=STATE_COOKIE_NAME,
        value=state,
        httponly=True,
        samesite="lax",
        secure=is_https,
        max_age=600,
        path="/callback",
    )
    return response


@router.get("/callback")
async def callback(
    response: Response,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
    cookie_state: str | None = Cookie(default=None, alias=STATE_COOKIE_NAME),
) -> dict[str, str]:
    if error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"GitHub OAuth error: {error} ({error_description or ''})",
        )

    if not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing authorization code",
        )

    # Bonus: CSRF state verification
    if not state or not cookie_state or not secrets.compare_digest(state, cookie_state):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or missing OAuth state parameter (CSRF check failed)",
        )

    response.delete_cookie(
        key=STATE_COOKIE_NAME,
        path="/callback",
        httponly=True,
        samesite="lax",
    )

    client_id, client_secret, redirect_uri, _ = _get_oauth_config()

    async with httpx.AsyncClient(timeout=15.0) as client:
        token_resp = await client.post(
            GITHUB_TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            },
        )
        token_resp.raise_for_status()
        token_payload = token_resp.json()

        access_token = token_payload.get("access_token")
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Token exchange failed: {token_payload}",
            )

        user_resp = await client.get(
            GITHUB_USER_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
            },
        )
        user_resp.raise_for_status()
        user_payload = user_resp.json()

    username = user_payload.get("login", "unknown")
    masked_token = _mask_token(access_token)
    print(f"Token received (masked): {masked_token}")
    print(f"Logged in as: {username}")

    return {
        "token_masked": masked_token,
        "logged_in_as": username,
    }