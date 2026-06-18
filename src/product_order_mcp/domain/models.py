from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class Money(BaseModel):
    amount: float = Field(description="Decimal amount in the given currency.")
    currency: str = Field(default="USD", description="ISO 4217 currency code.")


class Product(BaseModel):
    id: str = Field(description="Stable product identifier (SKU or internal id).")
    title: str
    description: str | None = None
    price: Money
    in_stock: bool = Field(description="Whether the product is currently purchasable.")
    inventory_quantity: int = Field(default=0, ge=0)
    tags: list[str] = Field(default_factory=list)


class ProductSummary(BaseModel):
    """Lightweight projection for search results (keeps responses token-cheap)."""

    id: str
    title: str
    price: Money
    in_stock: bool


class ProductSearchResult(BaseModel):
    items: list[ProductSummary]
    total: int = Field(description="Total matches across all pages.")
    next_cursor: str | None = Field(
        default=None,
        description="Opaque cursor for the next page; null when there are no more results.",
    )


class OrderStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    FULFILLED = "fulfilled"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class OrderLineItem(BaseModel):
    product_id: str
    title: str
    quantity: int = Field(ge=1)
    unit_price: Money


class Order(BaseModel):
    id: str
    status: OrderStatus
    customer_email: str = Field(description="Customer email. Treat as PII; do not log.")
    created_at: datetime
    line_items: list[OrderLineItem]
    total: Money


class OrderStatusResult(BaseModel):
    """Minimal status projection for cheap, frequent status checks."""

    id: str
    status: OrderStatus
    updated_at: datetime
