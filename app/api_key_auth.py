import hmac
import os
from fastapi import Depends, Header, HTTPException, status #type:ignore


def get_expected_api_key() -> str:
    expected = os.getenv("API_KEY", "").strip()
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API_KEY is not configured on the server",
        )
    return expected


def verify_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    expected_key: str = Depends(get_expected_api_key),
) -> str:
    if x_api_key is None or not x_api_key.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key missing",
        )

    if not hmac.compare_digest(x_api_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
        )

    return x_api_key