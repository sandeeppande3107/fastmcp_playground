# DummyJSON backend adapter — design

**Date:** 2026-06-18
**Project:** `product-order-mcp/` (FastMCP v3; the project governed by the root `CLAUDE.md`)
**Goal:** Replace the in-memory fake backend with a real adapter that fetches products
and orders from the public [DummyJSON](https://dummyjson.com) API, following the repo's
documented "connect a real backend" path.

## Scope

In scope:
- New outbound adapter `adapters/dummyjson.py` implementing the existing
  `CatalogRepository` and `OrderRepository` ports.
- Swap the two composition-root assignments in `server.py`.
- Add a configurable base URL to `config.py` + `.env.example`.
- Add `httpx` as an explicit dependency.
- Tests for the adapter using `httpx.MockTransport` (no live network).

Out of scope:
- The low-level MCP-SDK twin in `mcp/` (stays on its in-memory backend).
- Any new tools, model changes, or tool-signature changes.
- Auth changes.

## Architecture fit

This is the path `CLAUDE.md` already prescribes: implement the ports in a new
`adapters/<name>.py`, then change the two assignments in `server.py`'s composition
root. The domain models, ports, use cases, and tool wrappers are unchanged. The
adapter is the only place that knows about DummyJSON or HTTP.

```
server.py (composition root)
  catalog_repo = DummyJSONCatalogRepository(client)   # was InMemoryCatalogRepository()
  order_repo   = DummyJSONOrderRepository(client)      # was InMemoryOrderRepository()
        │ depends on (Protocol)
        ▼
ports.CatalogRepository / ports.OrderRepository
        ▲ implemented by
adapters/dummyjson.py  ──httpx──▶  https://dummyjson.com
```

The `httpx.AsyncClient` is constructed once in the composition root (with `base_url`
and a timeout) and injected into both repositories. Injection lets tests substitute
an `httpx.MockTransport`, so the suite needs no live network and no new test dependency.

## Endpoint → model mapping

Verified against live DummyJSON responses on 2026-06-18.

### Product — `GET /products/{id}` and `GET /products/search`

| Domain field (`Product`) | DummyJSON source | Notes |
|---|---|---|
| `id` | `str(id)` | API ids are integers |
| `title` | `title` | direct |
| `description` | `description` | direct |
| `price` | `Money(amount=price, currency="USD")` | currency synthesized; API is unit-less |
| `in_stock` | `stock > 0` | |
| `inventory_quantity` | `stock` | |
| `tags` | `tags` | direct (list) |

Search: `GET /products/search?q={query}&limit={limit}&skip={offset}` returns
`{products, total, skip, limit}`. Map `products` → `list[Product]`, pass `total`
straight through to the use case so its existing cursor logic paginates correctly.

### Order — `GET /carts/{id}`

DummyJSON carts carry full line-item detail but have **no** `status`,
`customer_email`, or `created_at`. The `Order` model requires all three, so the
adapter synthesizes them **deterministically from the cart id** (reproducible in tests):

| Domain field (`Order`) | Source | Notes |
|---|---|---|
| `id` | `str(cart.id)` | |
| `status` | `OrderStatus` selected by `cart.id % len(statuses)` | deterministic, varied for demo |
| `customer_email` | `f"user{userId}@example.com"` | synthetic — avoids exposing real PII |
| `created_at` | fixed base datetime − `cart.id` days | deterministic |
| `line_items[]` | `cart.products[]` → `OrderLineItem(product_id=str(id), title, quantity, unit_price=Money(amount=price))` | |
| `total` | `Money(amount=cart.total)` | |

`get_order_status` is unchanged — it derives from `get_order` in the use case layer.

## Error handling

- **404** (unknown product/order id) → adapter returns `None`. The use case then
  raises `NotFoundError`, which the tool wrapper converts to a `ToolError`. (Existing
  behaviour; no change needed.)
- **Network / 5xx / timeout** → adapter catches `httpx.HTTPError`, logs a safe
  warning (no URL secrets, no PII), and raises
  `ValueError("Catalog service temporarily unavailable.")` /
  `"Order service temporarily unavailable."`. The existing tool wrappers already
  `except ValueError` → `ToolError`, so **`server.py` needs no handler changes** —
  only the two composition-root assignments change. No stack traces or internals leak.

## Config

Add to `config.Settings`:

```python
catalog_api_base_url: str = "https://dummyjson.com"
```

(env `MCP_CATALOG_API_BASE_URL`). Add the corresponding commented line to
`.env.example`. Nothing hardcoded in the adapter.

## Dependencies

Add `httpx` to `pyproject.toml` `[project].dependencies`. It is currently only a
transitive dependency of fastmcp; the adapter imports it directly, so it must be declared.

## Testing

New `tests/test_dummyjson_adapter.py` (the FastMCP copy currently has no `tests/`):
- `httpx.MockTransport` returns canned product / search / cart JSON.
- Assert field mapping (price→Money, stock→in_stock, cart→Order line items).
- Assert search pagination passes `total` through.
- Assert 404 → `None`.
- Assert an upstream 500 → `ValueError`.

`ruff check` and `mypy src` must stay clean per the repo workflow.

## Demonstration ("can you run")

After implementation, prove it works end to end:
1. `pytest` green.
2. Run the adapter against the **live** DummyJSON API (a short async snippet or the
   FastMCP Inspector) to show real products and a real order flowing through the
   use cases.
```
