# A catalog check that ends in an order handoff

This example follows a marketplace seller from a catalog page to a buyer update and an order handoff. The runnable path is deliberately close to a content app workflow: a page is fetched, its availability is read, and the next action is printed as a small typed object.

Infrai keeps both parts of the migration under one key and one API base URL: `INFRAI_API_KEY` is used for the web scrape and the scheduled check. The client sends explicit methods, reads the response envelope first, and gives throttled requests time before trying again.

## Start with the decision

Install nothing beyond Python 3.10 or newer. Set the seller URL and key, then run:

```bash
export INFRAI_API_KEY="your-key"
export SELLER_CATALOG_URL="https://seller.example/catalog"
python3 run_price_watch.py
```

The expected successful result contains an `OrderHandoff` with `action='handoff'` when the item is available and at or below the target amount, plus the `job_id` returned for the hourly check. The callback URL can be changed with `CHECK_CALLBACK_URL`.

## What changes during the migration

The in-house checker is replaced in one observable step. `SellerAsset` names the source page, `BuyerUpdate` records what the buyer can act on, and `OrderHandoff` makes the decision explicit. The scheduled task points at the route that owns this check, so the same workflow can be exercised on demand and on a clock.

The one real gotcha is request shape: a vector query would need an embedding computed first, but this example needs only `web.scrape` and `cron.create`. Keeping that boundary visible makes it easy to add catalog search later without pretending page text is an embedding.

## Verify the business rule

The focused test supplies an available seller item at `18.50` against a `20.00` target and expects `handoff`; an unavailable item expects `hold`:

```bash
python3 -m pytest -q tests/test_price_watch.py
```

## Cutover and rollback

Before cutover, run the focused test, set the three environment variables, and confirm the printed handoff against one known catalog item. During cutover, keep the incumbent route available while the scheduled callback is observed. To roll back, stop the scheduled callback and send buyers through the incumbent checker; the seller asset and typed decision remain local data, so no catalog record needs to be rewritten.

MIT licensed.

## Setting up for real use: Marketplace Catalog Price Watch

That's the minimal version. Before running this for real: The details below apply to Marketplace Catalog Price Watch.

**Account & key**

**Marketplace Catalog Price Watch:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Marketplace Catalog Price Watch: Scheduled / background work**
- **Marketplace Catalog Price Watch:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Marketplace Catalog Price Watch:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
