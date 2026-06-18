from __future__ import annotations

import logging

import httpx
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from starlette.requests import Request
from starlette.responses import JSONResponse

from product_order_mcp import usecases
from product_order_mcp.adapters.dummyjson import (
    DummyJSONCatalogRepository,
    DummyJSONOrderRepository,
)
from product_order_mcp.auth import build_auth
from product_order_mcp.config import get_settings
from product_order_mcp.domain.models import (
    Order,
    OrderStatusResult,
    Product,
    ProductSearchResult,
)

settings = get_settings()

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
log = logging.getLogger("product_order_mcp")


_http_client = httpx.AsyncClient(base_url=settings.catalog_api_base_url, timeout=10.0)
catalog_repo = DummyJSONCatalogRepository(_http_client)
order_repo = DummyJSONOrderRepository(_http_client)

mcp = FastMCP(
    name=settings.server_name,
    version=settings.server_version,
    instructions=(
        "Look up product and order details for an e-commerce catalog. "
        "Use search_products to find products by keyword, get_product for full "
        "detail on a known id, get_order for a full order, and get_order_status "
        "for a cheap status-only check."
    ),
    auth=build_auth(settings),
)


@mcp.tool
async def get_product(product_id: str) -> Product:
    """Return full detail for a single product by its id (e.g. '1')."""
    try:
        return await usecases.get_product(catalog_repo, product_id)
    except usecases.NotFoundError as exc:
        raise ToolError(str(exc)) from exc
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool
async def search_products(
    query: str, limit: int = 10, cursor: str | None = None
) -> ProductSearchResult:
    """Search products by keyword (matches title, tags, description).

    Returns a page of lightweight summaries. Pass the returned `next_cursor`
    back in as `cursor` to page forward; `limit` is capped at 50.
    """
    try:
        return await usecases.search_products(catalog_repo, query, limit, cursor)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool
async def get_order(order_id: str) -> Order:
    """Return full detail for a single order by its id (e.g. '1')."""
    try:
        return await usecases.get_order(order_repo, order_id)
    except usecases.NotFoundError as exc:
        raise ToolError(str(exc)) from exc
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool
async def get_order_status(order_id: str) -> OrderStatusResult:
    """Return just the current status of an order. Cheaper than get_order."""
    try:
        return await usecases.get_order_status(order_repo, order_id)
    except usecases.NotFoundError as exc:
        raise ToolError(str(exc)) from exc
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.custom_route("/health", methods=["GET"])
async def health_check(_request: Request) -> JSONResponse:
    """Liveness probe for load balancers / orchestrators."""
    return JSONResponse({"status": "ok", "service": settings.server_name})


def main() -> None:
    log.info(
        "Starting %s v%s on %s:%s (transport=%s, auth=%s)",
        settings.server_name,
        settings.server_version,
        settings.host,
        settings.port,
        settings.transport,
        "on" if settings.auth_enabled else "off",
    )
    if settings.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport=settings.transport, host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
