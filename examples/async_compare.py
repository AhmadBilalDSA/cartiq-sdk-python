"""Run with: CARTIQ_API_KEY=... uv run python examples/async_compare.py SKU_A SKU_B"""

import asyncio
import sys

from cartiq import AsyncCartIQ


async def main(sku_ids: list[str]) -> None:
    async with AsyncCartIQ() as cartiq:
        products, table = await asyncio.gather(
            asyncio.gather(*(cartiq.product(sku) for sku in sku_ids)),
            cartiq.compare(sku_ids),
        )
        for p in products:
            print(p["sku_id"], p["title"])
        print("differences:", table["comparison"]["differences"])


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or ["sku-a", "sku-b"]))
