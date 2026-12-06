"""Approved logistics SMS workflow with a small Infrai transport boundary."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, error: Any, status: int):
        super().__init__(str(error))
        self.error = error
        self.status = status


@dataclass(frozen=True)
class ShipmentEvent:
    shipment_id: str
    kind: str
    phone: str
    template_name: str
    signature: str
    template_vars: dict[str, str]


@dataclass(frozen=True)
class ProofOfDelivery:
    shipment_id: str
    file_name: str
    received: bool


@dataclass(frozen=True)
class DeliveryDecision:
    status: str
    message: str


APPROVED_TEMPLATES = {
    "out_for_delivery": "Your shipment {shipment_id} is out for delivery.",
    "delivered": "Shipment {shipment_id} was delivered.",
    "exception": "Shipment {shipment_id} needs attention: {reason}.",
}
APPROVED_SIGNATURES = {"logistics": "Logistics team"}


def decide_delivery(event: ShipmentEvent, proof: ProofOfDelivery | None) -> DeliveryDecision:
    """Choose the approved message and the next visible shipment state."""
    if event.template_name not in APPROVED_TEMPLATES or event.signature not in APPROVED_SIGNATURES:
        return DeliveryDecision("held", "template approval required")
    if event.kind == "delivered" and (proof is None or not proof.received):
        return DeliveryDecision("exception", "proof of delivery is missing")
    message = APPROVED_TEMPLATES[event.template_name].format(**event.template_vars)
    return DeliveryDecision("send", message)


class InfraiSmsClient:
    def __init__(self, api_key: str | None = None, opener: Any = urllib.request.urlopen):
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY")
        self.opener = opener

    def batch_send(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        body = json.dumps(payload).encode("utf-8")
        for attempt in range(3):
            request = urllib.request.Request(
                "https://api.infrai.cc/v1/sms/batch/send",
                data=body,
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
                    if not envelope.get("ok"):
                        raise InfraiError(envelope.get("error"), status)
                    return envelope.get("data", {})
            except urllib.error.HTTPError as error:
                envelope = json.loads(error.read().decode("utf-8"))
                if not envelope.get("ok"):
                    if error.code == 429 and attempt < 2:
                        retry_after = error.headers.get("Retry-After")
                        time.sleep(float(retry_after) if retry_after else 2**attempt)
                        continue
                    raise InfraiError(envelope.get("error"), error.code) from error
                raise
        raise RuntimeError("request attempts exhausted")


def shipment_message(event: ShipmentEvent, proof: ProofOfDelivery | None = None) -> DeliveryDecision:
    return decide_delivery(event, proof)
