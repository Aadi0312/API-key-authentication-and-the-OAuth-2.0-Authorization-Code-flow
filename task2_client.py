import time
import requests


def safe_get(url: str, params: dict = None, headers: dict = None) -> requests.Response: #type:ignore
    """Checks X-RateLimit-Remaining and sleeps until X-RateLimit-Reset when it reaches 0."""
    response = requests.get(url, params=params, headers=headers, timeout=10)

    remaining = response.headers.get("X-RateLimit-Remaining")
    reset_at = response.headers.get("X-RateLimit-Reset")

    if remaining is not None and int(remaining) == 0 and reset_at is not None:
        sleep_seconds = max(int(reset_at) - int(time.time()), 0) + 1
        print(f"Rate limit reached. Sleeping for {sleep_seconds}s until reset...")
        time.sleep(sleep_seconds)
        response = requests.get(url, params=params, headers=headers, timeout=10)

    return response


def fetch_offset_posts(base_url: str, per_page: int = 20):
    """Offset pagination: loops using _page/_limit until an empty page is returned."""
    page = 1
    all_posts = []

    while True:
        response = safe_get(base_url, params={"_page": page, "_limit": per_page})
        response.raise_for_status()
        data = response.json()

        if not data:
            break

        all_posts.extend(data)
        page += 1

    print(f"Offset: fetched {len(all_posts)} posts in {page - 1} pages")
    return all_posts


def fetch_cursor_items(base_url: str, limit: int = 15):
    """Cursor pagination: loops using next_cursor until it is None."""
    cursor = 0
    all_items = []
    calls = 0

    while True:
        response = safe_get(base_url, params={"cursor": cursor, "limit": limit})
        response.raise_for_status()
        payload = response.json()

        all_items.extend(payload["items"])
        calls += 1

        next_cursor = payload.get("next_cursor")
        if next_cursor is None:
            break
        cursor = next_cursor

    print(f"Cursor: fetched {len(all_items)} items in {calls} calls")
    return all_items


def check_github_rate_limit():
    response = safe_get("https://api.github.com/rate_limit")
    response.raise_for_status()
    remaining = response.headers.get("X-RateLimit-Remaining", "unknown")
    print(f"Rate limit remaining: {remaining}")


if __name__ == "__main__":
    fetch_offset_posts("https://jsonplaceholder.typicode.com/posts", per_page=20)
    fetch_cursor_items("http://127.0.0.1:8001/items", limit=15)
    check_github_rate_limit()