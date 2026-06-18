from __future__ import annotations

from typing import Protocol

from .domain.models import Order, Product


class CatalogRepository(Protocol):
    async def get_product(self, product_id: str) -> Product | None: ...

    async def search_products(
        self, query: str, limit: int, offset: int
    ) -> tuple[list[Product], int]:
        """Return (page_of_products, total_match_count)."""
        ...


class OrderRepository(Protocol):
    async def get_order(self, order_id: str) -> Order | None: ...
