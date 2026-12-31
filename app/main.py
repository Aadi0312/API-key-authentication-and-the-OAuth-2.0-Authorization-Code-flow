from dotenv import load_dotenv #type:ignore
load_dotenv() 

from fastapi import Depends, FastAPI #type:ignore

from app.api_key_auth import verify_api_key #type:ignore
from app.github_oauth import router as github_oauth_router #type:ignore



app = FastAPI(title="Week 2 Day 4 - Auth Demo")


@app.get("/secure-data", dependencies=[Depends(verify_api_key)])
def secure_data() -> dict[str, str]:
    return {"data": "secret"}


@app.get("/secure-summary")
def secure_summary(_: str = Depends(verify_api_key)) -> dict[str, str]:
    return {"summary": "authenticated-summary"}


app.include_router(github_oauth_router)