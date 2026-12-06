from src.logistics_sms import ProofOfDelivery, ShipmentEvent, shipment_message


def test_delivered_event_requires_proof_before_sms_is_selected():
    event = ShipmentEvent(
        shipment_id="SHP-7",
        kind="delivered",
        phone="+15550007",
        template_name="delivered",
        signature="logistics",
        template_vars={"shipment_id": "SHP-7"},
    )

    held = shipment_message(event)
    ready = shipment_message(event, ProofOfDelivery("SHP-7", "pod.jpg", received=True))

    assert held.status == "exception"
    assert ready == type(ready)("send", "Shipment SHP-7 was delivered.")
