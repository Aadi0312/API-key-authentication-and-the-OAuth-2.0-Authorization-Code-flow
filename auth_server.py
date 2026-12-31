import time
import secrets
from fastapi import FastAPI, HTTPException, Header, Form #type:ignore

app = FastAPI()

# Valid client credentials
VALID_CLIENT_ID = "demo_client"
VALID_CLIENT_SECRET = "demo_secret"

# In-memory token store: {token: expiry_timestamp}
TOKENS = {}
TOKEN_TTL_SECONDS = 30


@app.post("/token")
def issue_token(
    client_id: str = Form(...),
    client_secret: str = Form(...),
    grant_type: str = Form("client_credentials"),
):
    if grant_type != "client_credentials":
        raise HTTPException(status_code=400, detail="Unsupported grant_type")

    if client_id != VALID_CLIENT_ID or client_secret != VALID_CLIENT_SECRET:
        raise HTTPException(status_code=401, detail="Invalid client credentials")

    token = secrets.token_hex(16)
    TOKENS[token] = time.time() + TOKEN_TTL_SECONDS

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TOKEN_TTL_SECONDS,
    }


@app.get("/data")
def get_protected_data(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

    token = authorization.split(" ", 1)[1]
    expiry = TOKENS.get(token)

    if not expiry or time.time() > expiry:
        raise HTTPException(status_code=401, detail="Token expired or invalid")

    return {"status": "success", "data": "Here is your protected payload!"}