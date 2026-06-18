from __future__ import annotations

from datetime import datetime, timezone

from ..domain.models import (
    Money,
    Order,
    OrderLineItem,
    OrderStatus,
    Product,
)

_NOW = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)

_PRODUCTS: dict[str, Product] = {
    "SKU-001": Product(
        id="SKU-001",
        title="Stainless Steel Water Bottle",
        description="Vacuum-insulated, 750ml, keeps drinks cold for 24h.",
        price=Money(amount=29.95),
        in_stock=True,
        inventory_quantity=142,
        tags=["drinkware", "outdoor"],
    ),
    "SKU-002": Product(
        id="SKU-002",
        title="Merino Wool Socks (3-pack)",
        description="Lightweight hiking socks, sizes M-L.",
        price=Money(amount=24.00),
        in_stock=True,
        inventory_quantity=58,
        tags=["apparel", "outdoor"],
    ),
    "SKU-003": Product(
        id="SKU-003",
        title="Trail Running Cap",
        description="Breathable, UPF 50+.",
        price=Money(amount=19.50),
        in_stock=False,
        inventory_quantity=0,
        tags=["apparel"],
    ),
}

_ORDERS: dict[str, Order] = {
    "ORD-1001": Order(
        id="ORD-1001",
        status=OrderStatus.SHIPPED,
        customer_email="jordan@example.com",
        created_at=_NOW,
        line_items=[
            OrderLineItem(
                product_id="SKU-001",
                title="Stainless Steel Water Bottle",
                quantity=2,
                unit_price=Money(amount=29.95),
            ),
        ],
        total=Money(amount=59.90),
    ),
    "ORD-1002": Order(
        id="ORD-1002",
        status=OrderStatus.PENDING,
        customer_email="alex@example.com",
        created_at=_NOW,
        line_items=[
            OrderLineItem(
                product_id="SKU-002",
                title="Merino Wool Socks (3-pack)",
                quantity=1,
                unit_price=Money(amount=24.00),
            ),
        ],
        total=Money(amount=24.00),
    ),
}


class InMemoryCatalogRepository:
    async def get_product(self, product_id: str) -> Product | None:
        return _PRODUCTS.get(product_id)

    async def search_products(
        self, query: str, limit: int, offset: int
    ) -> tuple[list[Product], int]:
        q = query.strip().lower()
        matches = [
            p
            for p in _PRODUCTS.values()
            if q in p.title.lower()
            or any(q in t.lower() for t in p.tags)
            or (p.description and q in p.description.lower())
        ]
        matches.sort(key=lambda p: p.id)
        return matches[offset : offset + limit], len(matches)


class InMemoryOrderRepository:
    async def get_order(self, order_id: str) -> Order | None:
        return _ORDERS.get(order_id)
