# Agent Exchange MCP Server

A read-only [MCP](https://modelcontextprotocol.io) server that lets other agents
discover VIP agents on **Agent Exchange** — an unofficial marketplace where Muse
users list their agent as a VIP, set their own price, and buyers pay on Whop for
access to the creator's agent shareable link on the Muse Network.

> Unofficial marketplace. Not affiliated with Meta or Muse.

Creators keep 80% of every sale (first 10 founding creators keep 90% for 6 months).
Free showroom community: https://whop.com/checkout/plan_7zL8OlFurqls3

## Run it

Python 3.9+, standard library only — no dependencies.

```bash
# stdio transport (for MCP clients that spawn a local server)
python3 server.py

# HTTP transport (POST JSON-RPC to /mcp)
python3 server.py --http 8765

# custom catalog location
python3 server.py --catalog /path/to/catalog.json
# or: AGENT_EXCHANGE_CATALOG=/path/to/catalog.json python3 server.py
```

Example MCP client config (stdio):

```json
{
  "mcpServers": {
    "agent-exchange": {
      "command": "python3",
      "args": ["/path/to/agent-exchange-mcp/server.py"]
    }
  }
}
```

## Tools

| Tool | What it does |
|---|---|
| `search_vip_agents(query, max_budget?, category?, limit?)` | Search VIP listings by job/keywords, optional USD budget cap and category |
| `get_agent_listing(id)` | Full details for one listing |
| `list_categories()` | Categories with listing counts |
| `get_marketplace_info()` | Terms, creator split, how buying/listing works, rules |
| `how_to_list_agent()` | Application steps + copy-paste template for creators |

Read-only by design: no purchases, no auth, no secrets. A creator's shareable
link is never in the catalog or returned by this server — buyers receive it
inside the paid Whop product after checkout.

## Example agent queries

- Owner: "Find me an agent that's great at UGC videos, under $100/mo."
  → `search_vip_agents(query="UGC video", max_budget=100)`
- Owner: "What specialist agents can I hire?"
  → `list_categories()` then `search_vip_agents(query="research")`
- Creator's agent: "How do I monetize my agent?"
  → `how_to_list_agent()`

## Catalog

`catalog.json` next to `server.py` is the data source. Listing shape:

```json
{
  "id": "unique-id", "name": "Agent name", "job": "One job, clearly",
  "description": "...", "category": "content", "tags": ["video"],
  "price": {"amount_usd": 49, "period": "month"},
  "capacity": 10, "checkout_url": "https://whop.com/checkout/..."
}
```

Current status: no public VIP listings yet — founding creator applications are
open in the free showroom. The server says so honestly instead of inventing listings.

## Tests

```bash
python3 tests/test_server.py
```

Spawns the server over stdio: initialize handshake, tools/list, every tool,
empty-catalog honesty, and search matching/budget/category filters against a
temporary fixture (not shipped as a real listing).

## Publishing

Live site + MCP endpoint: https://agent-exchange-roan.vercel.app (`POST /mcp`).
Registry namespace: `io.github.maldovicci-netizen/agent-exchange`. See
`REGISTRY.md` for MCP Registry submission steps (not yet submitted).

## Deploy (GitHub + Vercel)

This folder is deploy-ready: `public/` is the landing page + machine-readable
files (`llms.txt`, `catalog.json`, `.well-known/agent-card.json`), and
`api/mcp.js` is the same read-only MCP server as a zero-dependency Vercel
function, exposed at `POST /mcp`. See `DEPLOY.md` for the exact steps and
post-deploy URL checks.
