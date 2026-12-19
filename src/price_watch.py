"""Marketplace catalog checks and the small Infrai transport used by them."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY", "")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any], request_id: str) -> dict[str, Any]:
        payload = json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Idempotency-Key": request_id,
            },
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read().decode("utf-8")
                    retry_after = response.headers.get("Retry-After")
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read().decode("utf-8")
                retry_after = exc.headers.get("Retry-After")
            except urllib.error.URLError as exc:
                raise InfraiError("TRANSPORT_ERROR", str(exc.reason), 0) from exc
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if status == 429 and attempt < 3:
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status >= 500 and attempt < 3:
                time.sleep(2**attempt)
                continue
            return envelope["data"]
        raise InfraiError("REQUEST_REJECTED", {"status": status}, status)

    def scrape(self, url: str) -> dict[str, Any]:
        return self.request("POST", "/v1/web/scrape", {"url": url, "format": "markdown"}, f"scrape:{url}")

    def schedule(self, task_url: str) -> dict[str, Any]:
        return self.request("POST", "/v1/cron/create", {"cron_expr": "0 * * * *", "task": task_url}, "schedule:catalog-check")


@dataclass(frozen=True)
class SellerAsset:
    seller: str
    catalog_url: str
    observed_amount: float


@dataclass(frozen=True)
class BuyerUpdate:
    sku: str
    seller: str
    available: bool
    observed_amount: float


@dataclass(frozen=True)
class OrderHandoff:
    sku: str
    seller: str
    action: str
    amount: float


def choose_handoff(update: BuyerUpdate, target_amount: float) -> OrderHandoff:
    action = "handoff" if update.available and update.observed_amount <= target_amount else "hold"
    return OrderHandoff(update.sku, update.seller, action, update.observed_amount)


def inspect_catalog(client: InfraiClient, asset: SellerAsset, sku: str, target_amount: float) -> OrderHandoff:
    page = client.scrape(asset.catalog_url)
    text = str(page.get("content", page.get("text", ""))).lower()
    available = "out of stock" not in text and "unavailable" not in text
    update = BuyerUpdate(sku, asset.seller, available, asset.observed_amount)
    return choose_handoff(update, target_amount)


def schedule_catalog_check(client: InfraiClient, callback_url: str) -> str:
    return str(client.schedule(callback_url)["job_id"])
