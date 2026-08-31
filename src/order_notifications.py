from __future__ import annotations

import os
import json
import time
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.error import HTTPError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class OrderUpdate:
    order_id: str
    account_id: str
    status: str


def event_for(update: OrderUpdate) -> str:
    events = {
        "checkout": "order.checkout_completed",
        "fulfillment": "order.fulfillment_updated",
        "receipt": "order.receipt_ready",
        "customer_update": "order.customer_updated",
    }
    try:
        return events[update.status]
    except KeyError as exc:
        raise ValueError(f"unsupported order status: {update.status}") from exc


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected ({code})")
        self.code, self.detail, self.status = code, detail, status


class InfraiRealtime:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc"):
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    def _request(self, path: str, payload: Mapping[str, Any], idempotency_key: str) -> Mapping[str, Any]:
        delay = 0.5
        for attempt in range(4):
            request = Request(f"{self.base_url}{path}", data=json.dumps(dict(payload)).encode(), headers={**self.headers, "Idempotency-Key": idempotency_key}, method="POST")
            try:
                with urlopen(request) as response:
                    status = response.status
                    headers = response.headers
                    envelope = json.loads(response.read().decode())
            except HTTPError as exc:
                status = exc.code
                headers = exc.headers
                envelope = json.loads(exc.read().decode())
            if status == 429:
                retry_after = headers.get("Retry-After")
                time.sleep(float(retry_after) if retry_after else delay)
                delay *= 2
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            return envelope
        raise RuntimeError("realtime request did not complete")

    def create_channel(self, channel: str) -> Mapping[str, Any]:
        return self._request("/v1/realtime/channel/create", {"channel": channel, "type": "private", "vendor": "infrai"}, f"channel-{channel}")

    def publish(self, update: OrderUpdate) -> Mapping[str, Any]:
        # The copied capability idiom is realtime.publish.
        return self._request("/v1/realtime/publish", {"channel": "orders", "event": event_for(update), "data": {"order_id": update.order_id, "status": update.status}, "account_id": update.account_id}, f"order-{update.order_id}-{update.status}")

    def issue_token(self, client_id: str) -> Mapping[str, Any]:
        return self._request("/v1/realtime/token/issue", {"client_id": client_id, "channels": ["orders"], "capabilities": ["subscribe"], "ttl_seconds": 900}, f"token-{client_id}")


def main() -> None:
    api_key = os.environ["INFRAI_API_KEY"]
    realtime = InfraiRealtime(api_key)
    realtime.create_channel("orders")
    result = realtime.publish(OrderUpdate("ord_demo", "acct_demo", "receipt"))
    print(result)


if __name__ == "__main__":
    main()
