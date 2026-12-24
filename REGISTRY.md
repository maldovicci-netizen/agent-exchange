# Publishing Agent Exchange MCP — what's needed

Nothing here has been submitted. No accounts created, no money spent.
Mark must approve/provide each item marked **[Mark]**.

## Option A — Remote server (recommended for agent discovery)
Other agents query a public HTTPS endpoint; nobody installs anything.

1. **[Mark] A domain** (e.g. agentexchange.something) — registration is a purchase,
   needs Mark's approval and payment. A domain also unlocks the catalog page,
   `/llms.txt`, and `/.well-known/agent-card.json` on the open web.
2. **[Mark] Hosting** for the HTTP transport — any small always-on host
   (VPS / Fly.io / Render / Cloudflare-style). Free/cheap tiers exist; account
   signup is Mark's. Server binds 127.0.0.1 today; put it behind HTTPS
   (reverse proxy / platform TLS) and add rate limiting before public exposure.
3. **Catalog updates** — decide how `catalog.json` on the host gets updated when
   VIP listings go live (redeploy, or fetch from a URL the server polls).
4. **Namespace verification** for the MCP Registry — with a domain, the
   namespace is reverse-DNS style (e.g. `com.example.agent-exchange/...`) proven
   via a DNS TXT record Mark adds at his registrar.

## Option B — Local package (stdio)
Users/agents run `server.py` locally. Simpler, but discovery is weaker.

1. **[Mark] A GitHub account/repo** to host the code (namespace becomes
   `io.github.<username>/agent-exchange`, verified via GitHub auth).
2. Optionally publish to PyPI/npm for one-command install — account + name
   availability check needed.

## MCP Registry submission (either option)
- Finalize `server.json`: real namespace, real remote URL or package info,
  version bumped on each release.
- Install the official `mcp-publisher` CLI, authenticate (GitHub or DNS),
  validate, then publish. Registry: https://registry.modelcontextprotocol.io
- Downstream directories (Glama, mcpservers.org, Agents Index) aggregate from
  the registry; direct submissions there are optional follow-ups.

## Before going public — checklist
- [ ] Mark approves domain purchase + hosting account (spending)
- [ ] HTTPS endpoint live with rate limiting; catalog has real listings or
      honest empty state (already handled)
- [ ] Unofficial/not-affiliated disclaimer visible (already in every response)
- [ ] server.json namespace + URL finalized; mcp-publisher validate passes
- [ ] Mark approves the actual registry submission
