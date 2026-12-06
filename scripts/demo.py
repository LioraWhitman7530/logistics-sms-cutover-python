import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.logistics_sms import (  # noqa: E402
    InfraiSmsClient,
    ProofOfDelivery,
    ShipmentEvent,
    shipment_message,
)


event = ShipmentEvent(
    shipment_id="SHP-2048",
    kind="delivered",
    phone=os.environ.get("DEMO_RECIPIENT", ""),
    template_name="delivered",
    signature="logistics",
    template_vars={"shipment_id": "SHP-2048"},
)
proof = ProofOfDelivery("SHP-2048", "pod-SHP-2048.jpg", received=True)
decision = shipment_message(event, proof)
if not event.phone:
    raise SystemExit("DEMO_RECIPIENT is required")
if decision.status == "send":
    response = InfraiSmsClient().batch_send(
        {
            "messages": [{"to": event.phone, "message": decision.message}],
            "idempotency_key": f"demo-{event.shipment_id}",
        }
    )
    print({"shipment_id": event.shipment_id, "status": decision.status, "response": response})
else:
    print({"shipment_id": event.shipment_id, "status": decision.status, "message": decision.message})
