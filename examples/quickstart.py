"""Run with: CARTIQ_API_KEY=... uv run python examples/quickstart.py"""

from cartiq import CartIQ, CartIQError


def main() -> int:
    with CartIQ() as cartiq:  # reads CARTIQ_API_KEY, CARTIQ_MARKET (default "sg")
        try:
            grammar = cartiq.describe()
            print("hard facets:", ", ".join(grammar["hard_facets"]))

            result = cartiq.search("usb-c charger 65w", limit=5)
            for hit in result["hits"]:
                print(hit["sku_id"], hit["title"], hit.get("price_minor"))
            print("ordering is a true sort:", result["exhaustive"])

            if result["hits"]:
                offers = cartiq.offers(result["hits"][0]["sku_id"])
                print("cheapest:", offers.get("cheapest"), offers["price_currency"])
        except CartIQError as e:
            print(f"{e.code} ({e.status}, retry: {e.retry}) request {e.request_id}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
