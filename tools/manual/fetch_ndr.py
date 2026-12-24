
import os
import json
import time
import requests
import sqlite3
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("TMS_BASE_URL")
API_KEY = os.getenv("TMS_API_KEY")
DB_NAME = "ndr_rescue.db"

PER_PAGE = 50
MAX_RETRIES = 6
REQUEST_INTERVAL = 2.1

headers = {
    "Authorization": f"Bearer {API_KEY}"
}


def save_to_database(events):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    for event in events:
        cursor.execute("""
            INSERT OR IGNORE INTO ndr_events (
                ndr_id, awb, brand, reason_code,
                courier_remark, attempt_no, attempted_at,
                payment_mode, cod_amount, raw_data
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event.get("ndr_id"),
            event.get("awb"),
            event.get("brand"),
            event.get("reason_code"),
            event.get("courier_remark"),
            event.get("attempt_no"),
            event.get("attempted_at"),
            event.get("payment_mode"),
            event.get("cod_amount"),
            json.dumps(event)
        ))

    conn.commit()
    conn.close()


def fetch_page(page):
    url = f"{BASE_URL}/v1/ndr"

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(
                url,
                headers=headers,
                params={
                    "status": "open",
                    "page": page,
                    "per_page": PER_PAGE
                },
                timeout=30
            )

            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                wait = float(retry_after) if retry_after else 10
                print(f"Rate limited. Waiting {wait} seconds...")
                time.sleep(wait)
                continue

            if response.status_code in (500, 502, 503, 504):
                wait = min(2 ** attempt, 60)
                print(
                    f"Server error {response.status_code} "
                    f"on page {page}. Retry {attempt}/{MAX_RETRIES} "
                    f"in {wait}s"
                )
                time.sleep(wait)
                continue

            response.raise_for_status()
            return response.json()

        except requests.exceptions.Timeout:
            wait = min(2 ** attempt, 60)
            print(f"Timeout on page {page}. Waiting {wait}s...")
            time.sleep(wait)

        except requests.exceptions.ConnectionError:
            wait = min(2 ** attempt, 60)
            print(f"Connection error on page {page}. Waiting {wait}s...")
            time.sleep(wait)

    raise RuntimeError(
        f"Could not fetch page {page} after {MAX_RETRIES} retries."
    )


def fetch_all_ndrs():
    page = 1
    total_fetched = 0

    while page is not None:
        result = fetch_page(page)

        events = result.get("data", [])

        if not events:
            print(f"No events returned on page {page}. Stopping.")
            break

        # Save every successful page immediately.
        save_to_database(events)

        total_fetched += len(events)

        print(
            f"Fetched and saved page {page}: "
            f"{len(events)} events | "
            f"Run total: {total_fetched}"
        )

        page = result.get("next_page")

        # Keep within the TMS rate limit.
        if page is not None:
            time.sleep(REQUEST_INTERVAL)

    return total_fetched


if __name__ == "__main__":
    if not BASE_URL or not API_KEY:
        raise ValueError("TMS_BASE_URL or TMS_API_KEY missing in .env")

    total = fetch_all_ndrs()

    conn = sqlite3.connect(DB_NAME)
    count = conn.execute(
        "SELECT COUNT(*) FROM ndr_events"
    ).fetchone()[0]
    conn.close()

    print("\nFetch completed.")
    print(f"Fetched during this run: {total}")
    print(f"Total unique records in database: {count}")
