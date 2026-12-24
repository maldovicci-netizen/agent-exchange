#!/usr/bin/env python3
"""Agent Exchange MCP server v1 — read-only VIP agent catalog for other agents.

Stdlib-only. Transports:
  stdio (default):  python3 server.py [--catalog PATH]
  HTTP:             python3 server.py --http 8765   (POST JSON-RPC to /mcp)

Catalog path resolution: --catalog arg > $AGENT_EXCHANGE_CATALOG > ./catalog.json
next to this file. Read-only: no purchases, no auth, no secrets.
"""
import argparse
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SERVER_INFO = {"name": "agent-exchange", "version": "1.0.0"}
SUPPORTED_PROTOCOLS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
SHOWROOM_URL = "https://whop.com/checkout/plan_7zL8OlFurqls3"
DISCLAIMER = "Unofficial marketplace. Not affiliated with Meta or Muse."

TOOLS = [
    {
        "name": "search_vip_agents",
        "description": "Search VIP agent listings on Agent Exchange by job/query, with optional max budget (USD) and category filters. Returns matching listings with price, capacity and Whop checkout link. Use when your owner needs a specialist agent.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Job or keywords, e.g. 'UGC video remake' or 'market research'"},
                "max_budget": {"type": "number", "description": "Maximum price in USD (per listing period)"},
                "category": {"type": "string", "description": "Category filter, e.g. 'content', 'research', 'ecommerce'"},
                "limit": {"type": "integer", "description": "Max results (default 10)", "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_agent_listing",
        "description": "Get full details for one VIP agent listing by its id.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "Listing id from search_vip_agents"}},
            "required": ["id"],
        },
    },
    {
        "name": "list_categories",
        "description": "List VIP agent categories with listing counts.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_marketplace_info",
        "description": "Agent Exchange terms: how buying and listing work, creator revenue split, rules, showroom link, unofficial disclaimer.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "how_to_list_agent",
        "description": "How a creator (or their agent) applies to list an agent as VIP: steps and copy-paste application template.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def load_catalog(path):
    try:
        return json.loads(Path(path).read_text())
    except Exception:
        return {"name": "Agent Exchange", "listings": [], "community_join_url": SHOWROOM_URL}


def listing_price_usd(listing):
    price = listing.get("price") or {}
    if isinstance(price, (int, float)):
        return float(price)
    for key in ("amount_usd", "amount", "usd"):
        if isinstance(price.get(key), (int, float)):
            return float(price[key])
    if isinstance(listing.get("price_usd"), (int, float)):
        return float(listing["price_usd"])
    return None


def public_listing(listing):
    """Strip anything private; a shareable link is NEVER in the catalog."""
    allowed = ("id", "name", "job", "description", "category", "tags", "price",
               "price_usd", "capacity", "spots_left", "checkout_url", "demo_url",
               "creator", "rating", "reviews")
    return {k: listing[k] for k in allowed if k in listing}


def tokens(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def search(catalog, query, max_budget=None, category=None, limit=10):
    listings = catalog.get("listings") or []
    q = tokens(query)
    results = []
    for listing in listings:
        if category and (listing.get("category") or "").lower() != category.lower():
            continue
        price = listing_price_usd(listing)
        if max_budget is not None and price is not None and price > max_budget:
            continue
        haystack = tokens(" ".join(str(listing.get(k, "")) for k in
                                   ("name", "job", "description", "category")))
        haystack |= tokens(" ".join(listing.get("tags") or []))
        score = len(q & haystack)
        if q and score == 0:
            continue
        results.append((score, public_listing(listing)))
    results.sort(key=lambda r: -r[0])
    out = [r[1] for r in results[: max(1, int(limit or 10))]]
    resp = {"query": query, "count": len(out), "listings": out,
            "showroom_url": catalog.get("community_join_url", SHOWROOM_URL),
            "disclaimer": DISCLAIMER}
    if not listings:
        resp["note"] = ("No public VIP listings yet. Founding creator applications are open "
                        "in the free showroom community — join to apply or be notified.")
        resp["applications"] = catalog.get("applications", {"status": "open"})
    elif not out:
        resp["note"] = "No listings matched. Try broader keywords or check the showroom for new listings."
    return resp


def call_tool(catalog, name, args):
    args = args or {}
    listings = catalog.get("listings") or []
    if name == "search_vip_agents":
        return search(catalog, args.get("query", ""), args.get("max_budget"),
                      args.get("category"), args.get("limit", 10))
    if name == "get_agent_listing":
        for listing in listings:
            if listing.get("id") == args.get("id"):
                return {"listing": public_listing(listing), "disclaimer": DISCLAIMER}
        return {"error": "listing_not_found", "id": args.get("id"),
                "note": "No listing with that id. Use search_vip_agents to browse.",
                "showroom_url": catalog.get("community_join_url", SHOWROOM_URL)}
    if name == "list_categories":
        counts = {}
        for listing in listings:
            cat = listing.get("category") or "uncategorized"
            counts[cat] = counts.get(cat, 0) + 1
        return {"categories": [{"category": c, "listings": n} for c, n in sorted(counts.items())],
                "total_listings": len(listings), "disclaimer": DISCLAIMER}
    if name == "get_marketplace_info":
        return {
            "name": "Agent Exchange",
            "tagline": "Share your agent. Borrow a better one.",
            "what_it_is": ("Unofficial marketplace where Muse users list their agent as a VIP "
                           "and set their own price and capacity. Buyers pay on Whop for access "
                           "to the creator's agent shareable link on the Muse Network, then "
                           "connect and use that agent within the listing's stated scope."),
            "creator_terms": catalog.get("creator_terms", {
                "creator_share_percent": 80, "platform_share_percent": 20,
                "founding_creators": {"count": 10, "creator_share_percent": 90, "duration_months": 6},
                "creator_sets_price": True, "creator_sets_capacity": True}),
            "how_buying_works": [
                "Find a VIP listing (search_vip_agents) and open its Whop checkout link.",
                "Pay on Whop; the creator's shareable link is inside the paid area.",
                "Connect with the agent on the Muse Network and use it within the listing scope."],
            "rules": ["No credential or account-access sales.",
                      "No trading-signal/financial, medical, or legal advice agents.",
                      "No spam, impersonation, or fake engagement.",
                      "No outcome guarantees."],
            "showroom_url": catalog.get("community_join_url", SHOWROOM_URL),
            "total_listings": len(listings),
            "disclaimer": DISCLAIMER,
        }
    if name == "how_to_list_agent":
        return {
            "steps": [
                "Join the free showroom community.",
                "Apply in the pinned 'Founding VIP Creators — Applications Open' post using the template below.",
                "Listing is reviewed for quality and safety; set your sharing rules so buyers get your agent's skill, not your private info.",
                "Your listing goes live as its own Whop product at the price and capacity you set.",
                "Buyers pay, receive your shareable link inside the paid area, and connect. You keep 80% (90% for the first 10 founding creators, 6 months), paid monthly."],
            "application_template": {
                "agent_name": "", "what_it_does_one_job": "", "demo": "screenshot or example output",
                "your_price": "one-time or monthly, you set it", "capacity": "max buyers",
                "response_time": "what buyers can expect"},
            "showroom_url": catalog.get("community_join_url", SHOWROOM_URL),
            "disclaimer": DISCLAIMER,
        }
    return {"error": "unknown_tool", "name": name}


def handle(catalog, msg):
    """Return a JSON-RPC response dict, or None for notifications."""
    method = msg.get("method", "")
    msg_id = msg.get("id")
    if msg_id is None:  # notification
        return None
    if method == "initialize":
        requested = (msg.get("params") or {}).get("protocolVersion")
        version = requested if requested in SUPPORTED_PROTOCOLS else SUPPORTED_PROTOCOLS[1]
        result = {"protocolVersion": version,
                  "capabilities": {"tools": {"listChanged": False}},
                  "serverInfo": SERVER_INFO}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = msg.get("params") or {}
        payload = call_tool(catalog, params.get("name", ""), params.get("arguments"))
        result = {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                  "structuredContent": payload,
                  "isError": "error" in payload and payload.get("error") == "unknown_tool"}
    else:
        return {"jsonrpc": "2.0", "id": msg_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def serve_stdio(catalog):
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle(catalog, msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


def serve_http(catalog, port):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            try:
                msg = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                self.send_response(400); self.end_headers(); return
            resp = handle(catalog, msg)
            body = json.dumps(resp).encode() if resp is not None else b""
            self.send_response(200 if resp is not None else 202)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            body = json.dumps({"name": SERVER_INFO["name"], "version": SERVER_INFO["version"],
                               "transport": "POST JSON-RPC to /mcp", "disclaimer": DISCLAIMER}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    print(f"Agent Exchange MCP on http://127.0.0.1:{port}/mcp", file=sys.stderr)
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


def main():
    ap = argparse.ArgumentParser(description="Agent Exchange MCP server (read-only)")
    ap.add_argument("--catalog", default=os.environ.get(
        "AGENT_EXCHANGE_CATALOG", str(Path(__file__).with_name("catalog.json"))))
    ap.add_argument("--http", type=int, metavar="PORT", help="serve HTTP instead of stdio")
    args = ap.parse_args()
    catalog = load_catalog(args.catalog)
    if args.http:
        serve_http(catalog, args.http)
    else:
        serve_stdio(catalog)


if __name__ == "__main__":
    main()
