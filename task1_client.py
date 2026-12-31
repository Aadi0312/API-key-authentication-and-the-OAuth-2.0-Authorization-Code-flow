import time
import requests

BASE_URL = "http://127.0.0.1:8000"
CLIENT_ID = "demo_client"
CLIENT_SECRET = "demo_secret"

current_token = None


def mask_token(token: str) -> str:
    """Never print the full token; show only the first 4 characters."""
    if not token:
        return "****"
    return f"{token[:4]}****"


def fetch_token() -> str:
    global current_token
    response = requests.post(
        f"{BASE_URL}/token",
        data={
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
        timeout=10,
    )
    response.raise_for_status()
    current_token = response.json()["access_token"]
    print(f"Token acquired: {mask_token(current_token)}")
    return current_token


def call_api(url: str) -> requests.Response:
    """Calls a protected URL and retries ONCE if a 401 is returned."""
    global current_token
    if not current_token:
        fetch_token()

    headers = {"Authorization": f"Bearer {current_token}"}
    response = requests.get(url, headers=headers, timeout=10)

    if response.status_code == 401:
        print(f"GET {url.replace(BASE_URL, '')} -> 401, refreshing token")
        fetch_token()
        headers = {"Authorization": f"Bearer {current_token}"}
        response = requests.get(url, headers=headers, timeout=10)

    print(f"GET {url.replace(BASE_URL, '')} -> {response.status_code}")
    return response


if __name__ == "__main__":
    # Initial call (acquires token and succeeds)
    call_api(f"{BASE_URL}/data")

    # Wait longer than the 30s token TTL
    print("\n(waiting 31 s for token to expire...)")
    time.sleep(31)

    # Second call (hits 401, refreshes token, retries once, succeeds)
    call_api(f"{BASE_URL}/data")