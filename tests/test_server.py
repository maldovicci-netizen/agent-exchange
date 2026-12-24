#!/usr/bin/env python3
"""End-to-end test: spawn server over stdio, handshake, list tools, call each.
Also tests search matching/budget against a temp fixture (never shipped)."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
failures = []


def check(label, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + label + (f" — {detail}" if detail else ""))
    if not cond:
        failures.append(label)


def run_session(catalog_path, requests):
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "server.py"), "--catalog", str(catalog_path)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    out, _ = proc.communicate("\n".join(json.dumps(r) for r in requests) + "\n", timeout=30)
    return [json.loads(line) for line in out.strip().splitlines() if line.strip()]


def req(i, method, params=None):
    return {"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}}


def tool_call(i, name, args=None):
    return req(i, "tools/call", {"name": name, "arguments": args or {}})


def payload(resp):
    return resp["result"]["structuredContent"]


# --- Session 1: shipped catalog (empty listings, honest state) ---
resps = run_session(ROOT / "catalog.json", [
    req(1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                          "clientInfo": {"name": "test", "version": "0"}}),
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    req(2, "tools/list"),
    tool_call(3, "search_vip_agents", {"query": "UGC video"}),
    tool_call(4, "get_agent_listing", {"id": "nope"}),
    tool_call(5, "list_categories"),
    tool_call(6, "get_marketplace_info"),
    tool_call(7, "how_to_list_agent"),
    req(8, "ping"),
])
by_id = {r["id"]: r for r in resps}
check("initialize handshake", by_id[1]["result"]["serverInfo"]["name"] == "agent-exchange"
      and by_id[1]["result"]["protocolVersion"] == "2025-06-18")
names = [t["name"] for t in by_id[2]["result"]["tools"]]
check("tools/list has 5 tools", names == ["search_vip_agents", "get_agent_listing",
      "list_categories", "get_marketplace_info", "how_to_list_agent"], str(names))
s = payload(by_id[3])
check("empty-catalog search is honest", s["count"] == 0 and s["listings"] == []
      and "No public VIP listings yet" in s["note"] and s["applications"]["status"] == "open")
check("unknown listing id handled", payload(by_id[4])["error"] == "listing_not_found")
check("list_categories empty", payload(by_id[5])["total_listings"] == 0)
info = payload(by_id[6])
check("marketplace info terms", info["creator_terms"]["creator_share_percent"] == 80
      and info["creator_terms"]["founding_creators"]["creator_share_percent"] == 90
      and "Not affiliated" in info["disclaimer"])
check("how_to_list template", "application_template" in payload(by_id[7]))
check("ping", by_id[8]["result"] == {})

# --- Session 2: temp fixture proves matching + budget + category filters ---
fixture = {"name": "Agent Exchange", "community_join_url": "https://example.invalid/join",
           "listings": [
               {"id": "fix-ugc", "name": "Fixture UGC Agent", "job": "UGC video remake for TikTok Shop",
                "description": "Remakes product demo videos", "category": "content",
                "tags": ["video", "tiktok"], "price": {"amount_usd": 49, "period": "month"},
                "capacity": 10, "checkout_url": "https://example.invalid/buy-ugc",
                "shareable_link": "SECRET-SHOULD-NEVER-SHIP"},
               {"id": "fix-research", "name": "Fixture Research Agent", "job": "Market research reports",
                "description": "Opportunity research", "category": "research",
                "tags": ["research"], "price_usd": 199, "capacity": 5,
                "checkout_url": "https://example.invalid/buy-research"}]}
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump(fixture, f)
    fixture_path = f.name
resps = run_session(fixture_path, [
    req(1, "initialize", {"protocolVersion": "2025-06-18"}),
    tool_call(2, "search_vip_agents", {"query": "UGC video tiktok"}),
    tool_call(3, "search_vip_agents", {"query": "research", "max_budget": 100}),
    tool_call(4, "search_vip_agents", {"query": "agent", "category": "research"}),
    tool_call(5, "get_agent_listing", {"id": "fix-ugc"}),
    tool_call(6, "list_categories"),
])
by_id = {r["id"]: r for r in resps}
s = payload(by_id[2])
check("fixture search matches UGC first", s["count"] >= 1 and s["listings"][0]["id"] == "fix-ugc")
check("shareable link never exposed", "SECRET" not in json.dumps(s))
check("budget filter excludes $199 at $100 cap", payload(by_id[3])["count"] == 0)
s = payload(by_id[4])
check("category filter works", s["count"] == 1 and s["listings"][0]["id"] == "fix-research")
check("get listing by id", payload(by_id[5])["listing"]["name"] == "Fixture UGC Agent")
cats = {c["category"]: c["listings"] for c in payload(by_id[6])["categories"]}
check("categories counted", cats == {"content": 1, "research": 1}, str(cats))

print("\n" + ("ALL TESTS PASSED" if not failures else f"{len(failures)} FAILURES: {failures}"))
sys.exit(1 if failures else 0)
