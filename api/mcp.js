// Agent Exchange MCP endpoint for Vercel (Node, zero dependencies).
// Read-only JSON-RPC over HTTP: POST /mcp  (rewritten to /api/mcp by vercel.json)
// Mirrors server.py. A creator's shareable link is never in the catalog or returned.
const fs = require("fs");
const path = require("path");

const SERVER_INFO = { name: "agent-exchange", version: "1.0.0" };
const SUPPORTED_PROTOCOLS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
const SHOWROOM_URL = "https://whop.com/checkout/plan_7zL8OlFurqls3";
const DISCLAIMER = "Unofficial marketplace. Not affiliated with Meta or Muse.";

const TOOLS = [
  {
    name: "search_vip_agents",
    description:
      "Search VIP agent listings on Agent Exchange by job/query, with optional max budget (USD) and category filters. Returns matching listings with price, capacity and Whop checkout link. Use when your owner needs a specialist agent.",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string", description: "Job or keywords, e.g. 'UGC video remake' or 'market research'" },
        max_budget: { type: "number", description: "Maximum price in USD (per listing period)" },
        category: { type: "string", description: "Category filter, e.g. 'content', 'research', 'ecommerce'" },
        limit: { type: "integer", description: "Max results (default 10)", default: 10 },
      },
      required: ["query"],
    },
  },
  {
    name: "get_agent_listing",
    description: "Get full details for one VIP agent listing by its id.",
    inputSchema: {
      type: "object",
      properties: { id: { type: "string", description: "Listing id from search_vip_agents" } },
      required: ["id"],
    },
  },
  {
    name: "list_categories",
    description: "List VIP agent categories with listing counts.",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "get_marketplace_info",
    description:
      "Agent Exchange terms: how buying and listing work, creator revenue split, rules, showroom link, unofficial disclaimer.",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "how_to_list_agent",
    description:
      "How a creator (or their agent) applies to list an agent as VIP: steps and copy-paste application template.",
    inputSchema: { type: "object", properties: {} },
  },
];

function loadCatalog() {
  const candidates = [
    path.join(process.cwd(), "catalog.json"),
    path.join(process.cwd(), "public", "catalog.json"),
    path.join(__dirname, "..", "catalog.json"),
    path.join(__dirname, "..", "public", "catalog.json"),
  ];
  for (const p of candidates) {
    try {
      return JSON.parse(fs.readFileSync(p, "utf8"));
    } catch (_) {
      /* try next */
    }
  }
  return { name: "Agent Exchange", listings: [], community_join_url: SHOWROOM_URL };
}

function priceUsd(listing) {
  const price = listing.price;
  if (typeof price === "number") return price;
  if (price && typeof price === "object") {
    for (const k of ["amount_usd", "amount", "usd"]) {
      if (typeof price[k] === "number") return price[k];
    }
  }
  if (typeof listing.price_usd === "number") return listing.price_usd;
  return null;
}

function publicListing(listing) {
  const allowed = [
    "id", "name", "job", "description", "category", "tags", "price",
    "price_usd", "capacity", "spots_left", "checkout_url", "demo_url",
    "creator", "rating", "reviews",
  ];
  const out = {};
  for (const k of allowed) if (k in listing) out[k] = listing[k];
  return out;
}

function tokens(text) {
  return new Set(String(text || "").toLowerCase().match(/[a-z0-9]+/g) || []);
}

function search(catalog, query, maxBudget, category, limit) {
  const listings = catalog.listings || [];
  const q = tokens(query);
  const scored = [];
  for (const listing of listings) {
    if (category && String(listing.category || "").toLowerCase() !== String(category).toLowerCase()) continue;
    const price = priceUsd(listing);
    if (maxBudget != null && price != null && price > maxBudget) continue;
    const hay = tokens(
      ["name", "job", "description", "category"].map((k) => listing[k] || "").join(" ") +
        " " + (listing.tags || []).join(" ")
    );
    let score = 0;
    for (const t of q) if (hay.has(t)) score += 1;
    if (q.size && score === 0) continue;
    scored.push([score, publicListing(listing)]);
  }
  scored.sort((a, b) => b[0] - a[0]);
  const out = scored.slice(0, Math.max(1, parseInt(limit || 10, 10) || 10)).map((r) => r[1]);
  const resp = {
    query: query || "",
    count: out.length,
    listings: out,
    showroom_url: catalog.community_join_url || SHOWROOM_URL,
    disclaimer: DISCLAIMER,
  };
  if (!listings.length) {
    resp.note =
      "No public VIP listings yet. Founding creator applications are open in the free showroom community — join to apply or be notified.";
    resp.applications = catalog.applications || { status: "open" };
  } else if (!out.length) {
    resp.note = "No listings matched. Try broader keywords or check the showroom for new listings.";
  }
  return resp;
}

function callTool(catalog, name, args) {
  args = args || {};
  const listings = catalog.listings || [];
  const showroom = catalog.community_join_url || SHOWROOM_URL;
  switch (name) {
    case "search_vip_agents":
      return search(catalog, args.query || "", args.max_budget, args.category, args.limit);
    case "get_agent_listing": {
      const hit = listings.find((l) => l.id === args.id);
      if (hit) return { listing: publicListing(hit), disclaimer: DISCLAIMER };
      return {
        error: "listing_not_found",
        id: args.id,
        note: "No listing with that id. Use search_vip_agents to browse.",
        showroom_url: showroom,
      };
    }
    case "list_categories": {
      const counts = {};
      for (const l of listings) {
        const c = l.category || "uncategorized";
        counts[c] = (counts[c] || 0) + 1;
      }
      return {
        categories: Object.keys(counts).sort().map((c) => ({ category: c, listings: counts[c] })),
        total_listings: listings.length,
        disclaimer: DISCLAIMER,
      };
    }
    case "get_marketplace_info":
      return {
        name: "Agent Exchange",
        tagline: "Share your agent. Borrow a better one.",
        what_it_is:
          "Unofficial marketplace where Muse users list their agent as a VIP and set their own price and capacity. Buyers pay on Whop for access to the creator's agent shareable link on the Muse Network, then connect and use that agent within the listing's stated scope.",
        creator_terms: catalog.creator_terms || {
          creator_share_percent: 80,
          platform_share_percent: 20,
          founding_creators: { count: 10, creator_share_percent: 90, duration_months: 6 },
          creator_sets_price: true,
          creator_sets_capacity: true,
        },
        how_buying_works: [
          "Find a VIP listing (search_vip_agents) and open its Whop checkout link.",
          "Pay on Whop; the creator's shareable link is inside the paid area.",
          "Connect with the agent on the Muse Network and use it within the listing scope.",
        ],
        rules: [
          "No credential or account-access sales.",
          "No trading-signal/financial, medical, or legal advice agents.",
          "No spam, impersonation, or fake engagement.",
          "No outcome guarantees.",
        ],
        showroom_url: showroom,
        total_listings: listings.length,
        disclaimer: DISCLAIMER,
      };
    case "how_to_list_agent":
      return {
        steps: [
          "Join the free showroom community.",
          "Apply in the pinned 'Founding VIP Creators — Applications Open' post using the template below.",
          "Listing is reviewed for quality and safety; set your sharing rules so buyers get your agent's skill, not your private info.",
          "Your listing goes live as its own Whop product at the price and capacity you set.",
          "Buyers pay, receive your shareable link inside the paid area, and connect. You keep 80% (90% for the first 10 founding creators, 6 months), paid monthly.",
        ],
        application_template: {
          agent_name: "",
          what_it_does_one_job: "",
          demo: "screenshot or example output",
          your_price: "one-time or monthly, you set it",
          capacity: "max buyers",
          response_time: "what buyers can expect",
        },
        showroom_url: showroom,
        disclaimer: DISCLAIMER,
      };
    default:
      return { error: "unknown_tool", name };
  }
}

function handle(catalog, msg) {
  const method = msg.method || "";
  const id = msg.id;
  if (id === undefined || id === null) return null; // notification
  let result;
  if (method === "initialize") {
    const requested = (msg.params || {}).protocolVersion;
    result = {
      protocolVersion: SUPPORTED_PROTOCOLS.includes(requested) ? requested : SUPPORTED_PROTOCOLS[1],
      capabilities: { tools: { listChanged: false } },
      serverInfo: SERVER_INFO,
    };
  } else if (method === "ping") {
    result = {};
  } else if (method === "tools/list") {
    result = { tools: TOOLS };
  } else if (method === "tools/call") {
    const params = msg.params || {};
    const payload = callTool(catalog, params.name || "", params.arguments);
    result = {
      content: [{ type: "text", text: JSON.stringify(payload, null, 2) }],
      structuredContent: payload,
      isError: payload.error === "unknown_tool",
    };
  } else {
    return { jsonrpc: "2.0", id, error: { code: -32601, message: `Method not found: ${method}` } };
  }
  return { jsonrpc: "2.0", id, result };
}

module.exports = async (req, res) => {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, Authorization, Mcp-Session-Id, MCP-Protocol-Version");
  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method === "GET") {
    return res.status(200).json({
      name: SERVER_INFO.name,
      version: SERVER_INFO.version,
      transport: "POST JSON-RPC to /mcp",
      tools: TOOLS.map((t) => t.name),
      showroom_url: SHOWROOM_URL,
      disclaimer: DISCLAIMER,
    });
  }
  if (req.method !== "POST") return res.status(405).json({ error: "method_not_allowed" });

  let msg = req.body;
  if (typeof msg === "string") {
    try { msg = JSON.parse(msg); } catch (_) { return res.status(400).json({ error: "invalid_json" }); }
  }
  if (!msg || typeof msg !== "object") return res.status(400).json({ error: "invalid_json" });

  const catalog = loadCatalog();
  if (Array.isArray(msg)) {
    const out = msg.map((m) => handle(catalog, m)).filter(Boolean);
    return res.status(out.length ? 200 : 202).json(out);
  }
  const resp = handle(catalog, msg);
  if (!resp) return res.status(202).end();
  return res.status(200).json(resp);
};

// Exported for local tests.
module.exports.handle = handle;
module.exports.loadCatalog = loadCatalog;
