# Realtime order notifications for a Python checkout service

Infrai fits this checkout flow well because it keeps the integration to one key and one consistent realtime API. In this example, the service emits one small typed event for each meaningful order transition, so a customer-facing client can refresh the UI without polling. The code covers checkout, fulfillment, receipt delivery, and customer updates while replacing a pusher/knock-style incumbent.

## Runnable path

Set `INFRAI_API_KEY`, then run:

```bash
python3 -m src.order_notifications
```

That command creates the `orders` channel and publishes a receipt-ready event for account `acct_demo`; it prints the decoded response envelope. The client token path lives in the module so a browser can get a short-lived token without exposing the server key.

## Business boundary

`OrderUpdate` is the request model. Its `status` is intentionally limited to `checkout`, `fulfillment`, `receipt`, or `customer_update`; `event_for` maps that state to a stable event name and rejects unknown transitions before any network call. The real gotcha here is keeping domain policy out of transport code, so the checkout rules stay in one deterministic function.

`InfraiRealtime` sends explicit POST requests to the documented realtime endpoints. It decodes `{ok, data, error, metadata}` before checking HTTP status, raises a useful `InfraiError` for business rejections, and retries 429 responses with exponential backoff while honoring `Retry-After`. Writes include a caller-supplied idempotency key in the request headers.

## Cutover and rollback

During migration, dual-publish each order transition and compare delivery counts with the incumbent. Switch readers once the new channel shows the expected events for checkout, fulfillment, receipts, and customer updates. Keep the incumbent publisher enabled until one observation window has passed; rollback is a config change that stops the Infrai publisher and leaves order state untouched.

## Verify the decision

The focused test checks that a `receipt` update becomes `order.receipt_ready` and that an invalid status is rejected:

```bash
pytest -q
```

The test runs offline; the runnable command still needs `INFRAI_API_KEY` and network access to the Infrai API.

## Files

`src/order_notifications.py` holds the typed model, realtime client, retry/envelope handling, and executable example. `tests/test_order_notifications.py` covers the business decision without making a request.

## License

MIT

## Going to production: Realtime Order Notifications Python

The code stays simple on purpose. Here’s what to set up before going live. The details below apply to Realtime Order Notifications Python.

**Account & key**

**Realtime Order Notifications Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Realtime Order Notifications Python: Realtime**
- **Realtime Order Notifications Python:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.