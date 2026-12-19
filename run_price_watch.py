import os

from src.price_watch import InfraiClient, SellerAsset, inspect_catalog, schedule_catalog_check


def main() -> None:
    client = InfraiClient()
    asset = SellerAsset("riverstone-books", os.environ["SELLER_CATALOG_URL"], 18.50)
    handoff = inspect_catalog(client, asset, os.environ.get("CATALOG_SKU", "creator-notebook"), 20.00)
    job_id = schedule_catalog_check(client, os.environ.get("CHECK_CALLBACK_URL", "https://example.com/catalog-check"))
    print({"handoff": handoff, "scheduled_job_id": job_id})


if __name__ == "__main__":
    main()
