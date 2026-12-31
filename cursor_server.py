from typing import Optional
from fastapi import FastAPI, Query #type:ignore

app = FastAPI()

ITEMS = [{"id": i, "name": f"Item {i}"} for i in range(1, 46)]


@app.get("/items")
def get_items(
    cursor: Optional[int] = Query(default=0),
    limit: int = Query(default=15, ge=1, le=50),
):
    start = cursor or 0
    end = start + limit
    batch = ITEMS[start:end]
    next_cursor = end if end < len(ITEMS) else None

    return {
        "items": batch,
        "next_cursor": next_cursor,
    }