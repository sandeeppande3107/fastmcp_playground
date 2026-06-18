# Product & Order MCP

A small, standalone [MCP](https://modelcontextprotocol.io/) server (Python +
[FastMCP](https://gofastmcp.com) v3) exposing read-only product and order lookup
tools. Built with ports-and-adapters boundaries so the in-memory data layer
swaps for a real backend without touching tool logic.

## Tools

| Tool | Purpose |
| --- | --- |
| `get_product(product_id)` | Full detail for one product. |
| `search_products(query, limit=10, cursor=None)` | Keyword search, cursor-paginated summaries. |
| `get_order(order_id)` | Full detail for one order. |
| `get_order_status(order_id)` | Status-only projection (cheap). |

Deliberately a short list — a lean toolset keeps an LLM's tool selection accurate.

## Quickstart

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
cp .env.example .env

# Run over HTTP (Streamable HTTP) — endpoint at http://127.0.0.1:8000/mcp
python -m product_order_mcp.server

# Or via the FastMCP CLI:
fastmcp run src/product_order_mcp/server.py --transport http --port 8000
```

### Inspect interactively

```bash
fastmcp dev inspector src/product_order_mcp/server.py --with-editable .
```

Open the MCP Inspector, connect to the HTTP URL, and call the tools to watch the
raw JSON-RPC. This is the fastest feedback loop while developing.

> FastMCP v3 restructured the CLI: `dev` is now a command group, so the Inspector
> is launched via `fastmcp dev inspector` (the older `fastmcp dev <file>` form is
> gone). `--with-editable .` installs this package in the Inspector's environment
> so its relative imports resolve.


## Connecting a real backend

The in-memory adapter is a stand-in. To use a real data source:

1. Add `adapters/<your_backend>.py` implementing the `CatalogRepository` and/or
   `OrderRepository` Protocols from `ports.py`.
2. Swap the two assignments in the composition root at the top of `server.py`.

Nothing in `usecases.py`, `domain/`, or the tools changes.

## Auth

`src/product_order_mcp/auth.py` is wired but disabled by default
(`MCP_AUTH_ENABLED=false`) so it runs locally out of the box. Before exposing the
server on a network, set `MCP_AUTH_ENABLED=true` and implement the provider per
the **current** docs at <https://gofastmcp.com/servers/auth> (MCP uses OAuth 2.1).
With auth enabled but unimplemented, startup fails closed by design.

## Deployment

Run the server as a long-lived process on any host with Python 3.12+ (systemd, a
process manager, or a platform like Railway / Render / Fly):

```bash
python -m product_order_mcp.server   # honours MCP_* env vars / .env; /health probe at :8000/health
```

Notes for production:

- Put it behind a TLS-terminating reverse proxy / load balancer. Disable response
  buffering and raise read timeouts (≥300s) so streaming and long tools survive.
- FastMCP's HTTP sessions are in-memory per instance. For multiple replicas,
  run stateless or use a shared event store — sticky sessions are not reliable.
- Set `MCP_CORS_ALLOW_ORIGINS` to exact origins only (never `*`) if browser
  clients connect.
- Add observability (OpenTelemetry traces/metrics on tool calls) before you call
  it production-grade.

## Layout

```
src/product_order_mcp/
  server.py        # only file importing FastMCP: tools, /health, run()
  usecases.py      # application layer (validation, pagination)
  ports.py         # repository Protocols
  domain/models.py # Pydantic entities = structured tool outputs
  adapters/memory.py  # in-memory backend (the swap point)
  config.py        # env-driven settings
  auth.py          # OAuth 2.1 provider builder (fails closed)
tests/test_tools.py
CLAUDE.md          # constraints for coding agents
```
