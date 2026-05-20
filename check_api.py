"""
Test mock banking APIs (Step 4).

Mode 1 — In-process (no separate server needed):
  python check_api.py

Mode 2 — Against running uvicorn:
  uvicorn apis.mock_banking:app --reload --port 8000
  python check_api.py --live

Requires: docker compose up -d postgres
"""

from __future__ import annotations

import argparse
import json
import sys

import httpx

from utils.config_loader import load_settings


# Exercise all mock banking endpoints via in-process FastAPI TestClient.
def run_with_test_client() -> None:
    from fastapi.testclient import TestClient

    from apis.mock_banking import app

    client = TestClient(app)
    print("Mode: in-process TestClient (uvicorn not required)\n")

    # Send one HTTP request to the in-process app and print JSON response.
    def request(method: str, path: str, payload: dict | None = None):
        if method == "GET":
            response = client.get(path)
        else:
            response = client.post(path, json=payload)
        print(f"\n{method} {path} -> {response.status_code}")
        try:
            data = response.json()
        except Exception:
            data = {"raw": response.text}
        print(json.dumps(data, indent=2))
        if response.status_code >= 500:
            raise RuntimeError(f"Server error on {path}: {data}")
        return response

    health = request("GET", "/health")
    if health.status_code != 200:
        raise RuntimeError("Health check failed")

    request("POST", "/api/v1/validate/account", {"account_number": "1234567890"})
    request("POST", "/api/v1/validate/card", {"card_number": "999999999"})
    request("POST", "/api/v1/account/balance", {"account_number": "1234567890"})
    request(
        "POST",
        "/api/v1/card/transactions",
        {"card_number": "4567XXXX8901", "limit": 3},
    )
    request(
        "POST",
        "/api/v1/account/statement",
        {"account_number": "1234567890", "period": "April 2026"},
    )
    request("POST", "/api/v1/customer/report", {"account_number": "1234567890"})


# Exercise all mock banking endpoints against a running uvicorn server.
def run_with_live_server(base_url: str) -> None:
    base = base_url.rstrip("/")
    print(f"Mode: live HTTP -> {base}\n")

    # POST JSON to live server and print status + response body.
    def post(path: str, payload: dict) -> None:
        response = httpx.post(f"{base}{path}", json=payload, timeout=10.0)
        print(f"\nPOST {path} -> {response.status_code}")
        print(json.dumps(response.json(), indent=2))
        response.raise_for_status()

    health = httpx.get(f"{base}/health", timeout=5.0)
    health.raise_for_status()
    print("Health:", health.json())

    post("/api/v1/validate/account", {"account_number": "1234567890"})
    post("/api/v1/validate/card", {"card_number": "999999999"})
    post("/api/v1/account/balance", {"account_number": "1234567890"})
    post(
        "/api/v1/card/transactions",
        {"card_number": "4567XXXX8901", "limit": 3},
    )
    post(
        "/api/v1/account/statement",
        {"account_number": "1234567890", "period": "April 2026"},
    )
    post("/api/v1/customer/report", {"account_number": "1234567890"})


# Entry point: test APIs in-process or via --live HTTP mode (Step 4).
def main() -> None:
    parser = argparse.ArgumentParser(description="Test mock banking APIs")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Use running uvicorn server (http://127.0.0.1:8000)",
    )
    args = parser.parse_args()

    settings = load_settings()
    base_url = settings["apis"]["base_url"]

    try:
        if args.live:
            run_with_live_server(base_url)
        else:
            # Default: try live first; if server down, use TestClient
            try:
                httpx.get(f"{base_url.rstrip('/')}/health", timeout=2.0).raise_for_status()
                run_with_live_server(base_url)
            except httpx.HTTPError:
                print(
                    "Note: uvicorn is not running on port 8000 — using in-process TestClient.\n"
                    "To test live server instead: uvicorn apis.mock_banking:app --reload --port 8000\n"
                    "                         python check_api.py --live\n"
                )
                run_with_test_client()
    except Exception as exc:
        print("\nERROR:", exc)
        print("\nFix checklist:")
        print("  1. docker compose up -d postgres")
        print("  2. .env DATABASE_URL uses port 5433:")
        print("     postgresql://banking_user:banking_pass@127.0.0.1:5433/banking_db")
        print("  3. python check_database.py  (should pass first)")
        sys.exit(1)

    print("\nStep 4 API check OK")


if __name__ == "__main__":
    main()
