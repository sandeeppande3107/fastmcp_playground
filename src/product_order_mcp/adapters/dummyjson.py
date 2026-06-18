from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, cast

import httpx

from ..domain.models import (
    Money,
    Order,
    OrderLineItem,
    OrderStatus,
    Product,
)

log = logging.getLogger("product_order_mcp")

_ORDER_STATUS_CYCLE = (
    OrderStatus.PENDING,
    OrderStatus.PAID,
    OrderStatus.FULFILLED,
    OrderStatus.SHIPPED,
    OrderStatus.DELIVERED,
)
_ORDER_EPOCH = datetime(2026, 6, 1, 18, 0, tzinfo=timezone.utc)


async def _fetch(
    client: httpx.AsyncClient,
    path: str,
    label: str,
    *,
    params: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    try:
        resp = await client.get(path, params=params)
    except httpx.HTTPError as exc:
        log.warning("%s upstream request failed: %s", label, type(exc).__name__)
        raise ValueError(f"{label} service temporarily unavailable.") from exc
    if resp.status_code == 404:
        return None
    if resp.is_error:
        log.warning("%s upstream returned status %s", label, resp.status_code)
        raise ValueError(f"{label} service temporarily unavailable.")
    return cast("dict[str, Any]", resp.json())


def _to_product(data: dict[str, Any]) -> Product:
    stock = int(data.get("stock", 0))
    return Product(
        id=str(data["id"]),
        title=data["title"],
        description=data.get("description"),
        price=Money(amount=float(data["price"])),
        in_stock=stock > 0,
        inventory_quantity=stock,
        tags=list(data.get("tags", [])),
    )


def _to_order(data: dict[str, Any]) -> Order:
    cart_id = int(data["id"])
    user_id = data.get("userId", 0)
    line_items = [
        OrderLineItem(
            product_id=str(item["id"]),
            title=item["title"],
            quantity=int(item["quantity"]),
            unit_price=Money(amount=float(item["price"])),
        )
        for item in data.get("products", [])
    ]
    return Order(
        id=str(cart_id),
        status=_ORDER_STATUS_CYCLE[cart_id % len(_ORDER_STATUS_CYCLE)],
        customer_email=f"user{user_id}@example.com",
        created_at=_ORDER_EPOCH - timedelta(days=cart_id),
        line_items=line_items,
        total=Money(amount=float(data["total"])),
    )


class DummyJSONCatalogRepository:
    """CatalogRepository backed by DummyJSON's /products endpoints."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def get_product(self, product_id: str) -> Product | None:
        data = await _fetch(self._client, f"/products/{product_id}", "Catalog")
        return _to_product(data) if data is not None else None

    async def search_products(
        self, query: str, limit: int, offset: int
    ) -> tuple[list[Product], int]:
        data = await _fetch(
            self._client,
            "/products/search",
            "Catalog",
            params={"q": query, "limit": limit, "skip": offset},
        )
        if data is None:
            return [], 0
        products = [_to_product(item) for item in data.get("products", [])]
        return products, int(data.get("total", len(products)))


class DummyJSONOrderRepository:
    """OrderRepository backed by DummyJSON's /carts endpoint (carts ~= orders)."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def get_order(self, order_id: str) -> Order | None:
        data = await _fetch(self._client, f"/carts/{order_id}", "Order")
        return _to_order(data) if data is not None else None
