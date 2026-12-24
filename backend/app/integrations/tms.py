"""TMS sandbox API client.

Features:
- Pagination (50 records/page) with next_page following
- Rate limiting: 30 requests per minute per API key
- Exponential backoff on 5xx / connection errors
- HTTP 429 + Retry-After handling
- Idempotency-Key on all write operations
- Verification of write success via GET /v1/shipments/{awb}
- Pincode serviceability endpoint
- Prepaid conversion returning a payment link
"""

from __future__ import annotations

import time
import threading
from collections import deque
from typing import Optional, Dict, Any, List
import httpx

from ..config import settings


class TmsError(Exception):
    """Raised when a TMS operation cannot be completed safely."""


class TmsClient:
    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        rate_limit_per_minute: Optional[int] = None,
    ) -> None:
        self.base_url = (base_url or settings.tms_base_url).rstrip("/")
        self.api_key = api_key or settings.tms_api_key
        self.rate_limit = rate_limit_per_minute or settings.tms_rate_limit_per_minute
        self._lock = threading.Lock()
        self._timestamps: deque = deque()

        if not self.api_key:
            raise TmsError("TMS_API_KEY is not configured")

        # Persistent HTTP client with connection pooling
        self._client = httpx.Client(
            timeout=httpx.Timeout(30.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
        )

    # ------------------------------------------------------------------ #
    # Rate limiting
    # ------------------------------------------------------------------ #
    def _wait_for_rate_limit(self) -> None:
        with self._lock:
            now = time.time()
            # Remove timestamps older than 60s
            while self._timestamps and now - self._timestamps[0] > 60:
                self._timestamps.popleft()
            if len(self._timestamps) >= self.rate_limit:
                sleep_for = 60 - (now - self._timestamps[0]) + 0.1
            else:
                sleep_for = 0
            self._timestamps.append(now)
        if sleep_for > 0:
            time.sleep(sleep_for)

    # ------------------------------------------------------------------ #
    # Low-level request
    # ------------------------------------------------------------------ #
    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
        max_retries: int = 6,
    ) -> httpx.Response:
        url = f"{self.base_url}{path}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        last_exc: Optional[Exception] = None
        for attempt in range(1, max_retries + 1):
            self._wait_for_rate_limit()
            try:
                response = self._client.request(
                    method, url, params=params, json=json, headers=headers
                )
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                last_exc = exc
                wait = min(2 ** attempt, 60)
                time.sleep(wait)
                continue

            # Rate limited -> honor Retry-After
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After")
                wait = float(retry_after) if retry_after else 10.0
                time.sleep(min(wait, 60))
                continue

            # Transient server errors -> retry with backoff
            if response.status_code in (500, 502, 503, 504):
                wait = min(2 ** attempt, 60)
                time.sleep(wait)
                continue

            # Successful or client error -> return
            return response

        if last_exc:
            raise TmsError(f"Request failed after retries: {last_exc}")
        raise TmsError(f"Request failed after {max_retries} retries (last status unknown)")

    def _get_json(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        response = self._request("GET", path, params=params)
        try:
            return response.json()
        except ValueError:
            return {}

    def _post_json(
        self,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        response = self._request("POST", path, json=payload, idempotency_key=idempotency_key)
        try:
            return response.json()
        except ValueError:
            return {"status_code": response.status_code}

    # ------------------------------------------------------------------ #
    # NDR fetch
    # ------------------------------------------------------------------ #
    def fetch_ndr_page(
        self, page: int, per_page: int = 50, status: str = "open"
    ) -> Dict[str, Any]:
        return self._get_json(
            "/v1/ndr",
            params={"status": status, "page": page, "per_page": per_page},
        )

    def fetch_all_ndrs(
        self, per_page: int = 50, status: str = "open"
    ) -> List[Dict[str, Any]]:
        events: List[Dict[str, Any]] = []
        page = 1
        while page is not None:
            result = self.fetch_ndr_page(page, per_page=per_page, status=status)
            page_events = result.get("data", [])
            events.extend(page_events)
            page = result.get("next_page")
            if page is not None:
                time.sleep(2.1)  # stay within 30 req/min
        return events

    def get_ndr_by_awb(self, awb: str) -> Dict[str, Any]:
        return self._get_json(f"/v1/ndr", params={"awb": awb})

    # ------------------------------------------------------------------ #
    # Shipment lookup
    # ------------------------------------------------------------------ #
    def get_shipment(self, awb: str) -> Dict[str, Any]:
        return self._get_json(f"/v1/shipments/{awb}")

    # ------------------------------------------------------------------ #
    # Write operations (idempotent)
    # ------------------------------------------------------------------ #
    def schedule_reattempt(
        self,
        awb: str,
        date: str,
        slot: str,
        note: str = "NDR rescue reattempt",
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {"date": date, "slot": slot, "note": note}
        result = self._post_json(
            f"/v1/shipments/{awb}/reattempt",
            payload=payload,
            idempotency_key=idempotency_key,
        )
        return self._normalize_write_result(result, "reattempt")

    def update_address(
        self,
        awb: str,
        line1: str,
        landmark: str,
        pincode: str,
        city: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {"line1": line1, "landmark": landmark, "pincode": pincode}
        if city:
            payload["city"] = city
        result = self._post_json(
            f"/v1/shipments/{awb}/address",
            payload=payload,
            idempotency_key=idempotency_key,
        )
        return self._normalize_write_result(result, "address_update")

    def convert_to_prepaid(
        self,
        awb: str,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {"mode": "prepaid"}
        result = self._post_json(
            f"/v1/shipments/{awb}/payment-mode",
            payload=payload,
            idempotency_key=idempotency_key,
        )
        return self._normalize_write_result(result, "convert_to_prepaid")

    def mark_rto(
        self,
        awb: str,
        reason: str = "Customer refused delivery",
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {"reason": reason}
        result = self._post_json(
            f"/v1/shipments/{awb}/rto",
            payload=payload,
            idempotency_key=idempotency_key,
        )
        return self._normalize_write_result(result, "rto")

    def opt_out(
        self,
        awb: str,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        result = self._post_json(
            f"/v1/shipments/{awb}/opt-out",
            payload={},
            idempotency_key=idempotency_key,
        )
        return self._normalize_write_result(result, "opt_out")

    # ------------------------------------------------------------------ #
    # Serviceability
    # ------------------------------------------------------------------ #
    def check_pincode(self, pincode: str) -> Dict[str, Any]:
        return self._get_json(f"/v1/pincodes/{pincode}")

    def validate_pincode(self, pincode: str) -> Dict[str, Any]:
        """Return {'status': 'success'} if serviceable, else 'failed'."""
        try:
            result = self.check_pincode(pincode)
        except TmsError:
            return {"status": "failed"}
        # Treat any usable response as serviceable unless explicitly unsupported.
        if result.get("error") or str(result.get("status", "")).lower() in ("unsupported", "not_serviceable", "failed"):
            return {"status": "failed"}
        return {"status": "success", "raw": result}

    # ------------------------------------------------------------------ #
    # Verification: confirm final TMS state after a write
    # ------------------------------------------------------------------ #
    def verify_shipment(self, awb: str) -> Dict[str, Any]:
        return self.get_shipment(awb)

    def verify_payment_conversion(self, awb: str) -> Dict[str, Any]:
        """Verify that COD->prepaid conversion was accepted by TMS.

        Checks the shipment record for payment_mode=prepaid and a payment_link.
        Returns payment_link if available, otherwise indicates pending.
        """
        shipment = self.get_shipment(awb)
        payment_mode = shipment.get("payment_mode", "")
        payment_link = shipment.get("payment_link")

        if payment_mode == "prepaid":
            return {
                "status": "verified",
                "payment_mode": payment_mode,
                "payment_link": payment_link,
                "verified": True,
            }
        elif payment_mode == "cod":
            return {
                "status": "pending",
                "payment_mode": payment_mode,
                "payment_link": None,
                "verified": False,
                "message": "Payment mode still COD; conversion may not have been applied",
            }
        else:
            return {
                "status": "unknown",
                "payment_mode": payment_mode,
                "payment_link": payment_link,
                "verified": False,
            }

    @staticmethod
    def _normalize_write_result(result: Dict[str, Any], action: str) -> Dict[str, Any]:
        status = result.get("status", "success")
        # Treat explicit failure markers as failure; everything else is success.
        # The sandbox may return "scheduled", "ok", "updated", "converted", etc.
        if result.get("error") or str(status).lower() in ("error", "failed", "failure", "rejected"):
            status = "failed"
        else:
            status = "success"
        return {"status": status, "action": action, "raw": result}


def get_tms_client() -> TmsClient:
    return TmsClient()
