from __future__ import annotations

import base64

from .domain.models import (
    Order,
    OrderStatusResult,
    Product,
    ProductSearchResult,
    ProductSummary,
)
from .ports import CatalogRepository, OrderRepository

MAX_SEARCH_LIMIT = 50


class NotFoundError(Exception):
    """Raised when a requested entity does not exist."""


def _encode_cursor(offset: int) -> str:
    return base64.urlsafe_b64encode(str(offset).encode()).decode()


def _decode_cursor(cursor: str | None) -> int:
    if not cursor:
        return 0
    try:
        return max(0, int(base64.urlsafe_b64decode(cursor.encode()).decode()))
    except (ValueError, TypeError) as exc:
        raise ValueError("Invalid cursor.") from exc


async def get_product(repo: CatalogRepository, product_id: str) -> Product:
    product_id = product_id.strip()
    if not product_id:
        raise ValueError("product_id must not be empty.")
    product = await repo.get_product(product_id)
    if product is None:
        raise NotFoundError(f"No product with id {product_id!r}.")
    return product


async def search_products(
    repo: CatalogRepository, query: str, limit: int = 10, cursor: str | None = None
) -> ProductSearchResult:
    query = query.strip()
    if not query:
        raise ValueError("query must not be empty.")
    limit = max(1, min(limit, MAX_SEARCH_LIMIT))
    offset = _decode_cursor(cursor)

    products, total = await repo.search_products(query, limit, offset)
    next_offset = offset + len(products)
    return ProductSearchResult(
        items=[
            ProductSummary(id=p.id, title=p.title, price=p.price, in_stock=p.in_stock)
            for p in products
        ],
        total=total,
        next_cursor=_encode_cursor(next_offset) if next_offset < total else None,
    )


async def get_order(repo: OrderRepository, order_id: str) -> Order:
    order_id = order_id.strip()
    if not order_id:
        raise ValueError("order_id must not be empty.")
    order = await repo.get_order(order_id)
    if order is None:
        raise NotFoundError(f"No order with id {order_id!r}.")
    return order


async def get_order_status(repo: OrderRepository, order_id: str) -> OrderStatusResult:
    order = await get_order(repo, order_id)
    return OrderStatusResult(id=order.id, status=order.status, updated_at=order.created_at)
