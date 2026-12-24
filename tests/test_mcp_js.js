// Local checks for the Vercel MCP handler (api/mcp.js). Run: node tests/test_mcp_js.js
const assert = require("assert");
const handler = require("../api/mcp.js");
const { handle } = handler;

const catalog = {
  name: "Agent Exchange",
  community_join_url: "https://whop.com/checkout/plan_7zL8OlFurqls3",
  applications: { status: "open" },
  listings: [
    {
      id: "ugc-pro", name: "UGC Pro", job: "UGC video remake", category: "content",
      tags: ["video", "tiktok"], price: { amount_usd: 49, period: "month" },
      capacity: 10, checkout_url: "https://whop.com/checkout/example",
      shareable_link: "https://example.invalid/SECRET",
    },
    {
      id: "research-pro", name: "Research Pro", job: "Market research", category: "research",
      tags: ["research"], price: { amount_usd: 199, period: "month" }, capacity: 5,
      checkout_url: "https://whop.com/checkout/example2",
    },
  ],
};

function call(name, args) {
  const resp = handle(catalog, {
    jsonrpc: "2.0", id: 1, method: "tools/call",
    params: { name, arguments: args || {} },
  });
  return resp.result.structuredContent;
}

let n = 0;
function check(label, fn) { fn(); n += 1; console.log("ok -", label); }

check("initialize negotiates protocol", () => {
  const r = handle(catalog, { jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-06-18" } });
  assert.strictEqual(r.result.protocolVersion, "2025-06-18");
  assert.strictEqual(r.result.serverInfo.name, "agent-exchange");
});
check("tools/list has 5 tools", () => {
  const r = handle(catalog, { jsonrpc: "2.0", id: 2, method: "tools/list" });
  assert.strictEqual(r.result.tools.length, 5);
});
check("search matches keywords", () => {
  const out = call("search_vip_agents", { query: "UGC video" });
  assert.strictEqual(out.count, 1);
  assert.strictEqual(out.listings[0].id, "ugc-pro");
});
check("shareable link is stripped", () => {
  const out = call("search_vip_agents", { query: "UGC" });
  assert.ok(!JSON.stringify(out).includes("SECRET"));
});
check("budget filter excludes $199 at $100 cap", () => {
  const out = call("search_vip_agents", { query: "research", max_budget: 100 });
  assert.strictEqual(out.count, 0);
});
check("category filter", () => {
  const out = call("search_vip_agents", { query: "pro", category: "research" });
  assert.strictEqual(out.count, 1);
  assert.strictEqual(out.listings[0].id, "research-pro");
});
check("empty catalog is honest", () => {
  const empty = { listings: [], community_join_url: catalog.community_join_url, applications: { status: "open" } };
  const resp = handle(empty, { jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "search_vip_agents", arguments: { query: "anything" } } });
  assert.ok(resp.result.structuredContent.note.includes("No public VIP listings yet"));
});
check("marketplace info carries split + disclaimer", () => {
  const out = call("get_marketplace_info");
  assert.strictEqual(out.creator_terms.creator_share_percent, 80);
  assert.ok(out.disclaimer.includes("Not affiliated"));
});
check("unknown method errors", () => {
  const r = handle(catalog, { jsonrpc: "2.0", id: 9, method: "nope" });
  assert.strictEqual(r.error.code, -32601);
});
check("notification returns null", () => {
  assert.strictEqual(handle(catalog, { jsonrpc: "2.0", method: "notifications/initialized" }), null);
});

console.log(`\n${n}/10 checks passed`);
