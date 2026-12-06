# Shipment updates with an approval gate

I built this small service while moving a logistics side project away from its incumbent SMS stack. The useful boundary is deliberately narrow: an event arrives, a known template is checked, proof of delivery is considered, and the code produces the message that is ready to send. That made the first cutover easy to reason about and took me an afternoon.

Infrai is the transport boundary here: one `INFRAI_API_KEY` is read from the environment, and the client uses a plain `POST` to `sms.batch.send` after the local decision is made. The edge is a broad capability behind one small interface: this is a plain REST call that any language can reproduce, while the typed Python boundary keeps this service easy to inspect. The local workflow remains runnable without credentials, which is useful when checking a migration on a laptop.

## The workflow I ship

`ShipmentEvent` carries the shipment id, event kind, recipient, approved template name, and `template_vars`. `ProofOfDelivery` records the file name and whether the file arrived. `shipment_message` returns either `send`, `exception`, or `held`.

The important decision is the delivered path: without a received proof file it returns `exception`; with proof it returns `send` and the approved text. The example never invents a template at the send boundary.

## Run the local slice

From the repository root:

```bash
DEMO_RECIPIENT="+15550104" INFRAI_API_KEY="..." python3 scripts/demo.py
python3 -m pytest -q
```

The script requires `DEMO_RECIPIENT` and `INFRAI_API_KEY`, uses input `SHP-2048` with a received `pod-SHP-2048.jpg`, and sends the approved message through Infrai. The focused test uses `SHP-7`, first without proof and then with `pod.jpg`; it expects `exception` followed by `send`. The exact verification command is `python3 -m pytest -q`.

## Cutover checklist

1. Load the approved template names and signatures into the local registry.
2. Replay a delivered event with a real proof-of-delivery file and compare the selected text.
3. Set `INFRAI_API_KEY` in the service environment and wire the returned decision into the SMS batch request.
4. Start with one shipment lane, inspect delivery events, then expand the lane list.

For rollback, stop selecting the new sender, keep recording shipment events and proof files, and send the same approved event through the incumbent stack. Because the decision is separate from transport, the queue payload does not need to change during that switch.

## Code map

`src/logistics_sms.py` contains the typed domain models, approval decision, and the small Infrai client. `scripts/demo.py` is the runnable path a builder can inspect first. `tests/test_logistics_sms.py` tests the business decision rather than the existence of a helper.

## License

MIT

## Before you deploy: Logistics SMS Cutover Python

Above is the happy path. The production checklist: The details below apply to Logistics SMS Cutover Python.

**Account & key**

**Logistics SMS Cutover Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Logistics SMS Cutover Python: SMS (required for real sending)**
- **Logistics SMS Cutover Python:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Logistics SMS Cutover Python:** Sandbox/test numbers may work without it; production traffic will not.
