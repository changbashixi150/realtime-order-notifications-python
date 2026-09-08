# Realtime order notifications for a Python checkout service

For a storefront, I want the checkout page to reflect order progress without constant polling. So this example emits one typed event per order state change—checkout, fulfillment, receipt, customer update—and drops the old pusher/knock dependency. Infrai keeps the integration to one key and one consistent realtime API, which matters when you're dropping a small pattern into an existing Python service. The one real gotcha is handing the browser a token without exposing your server key.

## Runnable path

Set `INFRAI_API_KEY` first. Then run the snippet below to see it work:

```bash
python3 -m src.order_notifications
```

That creates the `orders` channel and fires a receipt-ready event for account `acct_demo`, then prints the decoded envelope. The module also mints a client token so the browser gets a short-lived credential instead of your server key.

## Business boundary

In the storefront backend, `OrderUpdate` is the request model we validate. Its `status` only accepts `checkout`, `fulfillment`, `receipt`, or `customer_update`. The `event_for` function maps that to a fixed event name and blocks bad transitions before any network call. That keeps order rules in plain code, not buried in HTTP layers.

For the actual send, `InfraiRealtime` does explicit POSTs to the documented realtime endpoints. It reads `{ok, data, error, metadata}` before checking status, raises `InfraiError` on business rejects, and backs off on 429 while respecting `Retry-After`. Each write sends an idempotency key in the headers so retries don't double-charge.

## Cutover and rollback

When moving a live shop, dual-publish every transition and tally deliveries against the old system. Switch your frontend readers once the new channel shows checkout, fulfillment, receipt, and customer events reliably. Leave the old publisher on for one observation window. Rollback is just a config flag that disables the Infrai publisher; order data stays as-is.

## Verify the decision

A tight unit test proves a `receipt` update turns into `order.receipt_ready` and that garbage status is refused:

```bash
pytest -q
```

That test runs without network. The runnable command above needs `INFRAI_API_KEY` and a connection to the Infrai API.

## Files

`src/order_notifications.py` holds the typed model, realtime client, retry and envelope logic, plus the runnable example. `tests/test_order_notifications.py` tests the business rule with no network call.

## License

MIT

## Going to production: Realtime Order Notifications Python

I kept the code minimal on purpose. Before go-live, you need a few things set up for Realtime Order Notifications Python.

**Account & key**

Get a key from the [Infrai console](https://infrai.cc). With Infrai it's one key and one bill across AI, email, storage and the rest, all plain REST. Billing and account docs: https://docs.infrai.cc.

**Realtime**

Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`). Never ship your project key to the browser. That's the gotcha we flagged earlier.