# Deploy Agent Exchange (GitHub + Vercel)

## LIVE (2026-12-23)
- **Production URL: https://agent-exchange-roan.vercel.app**
- Vercel project `agent-exchange` (prj_Cj7bk5M0vaJYfsQsodZswfgBDRvU), deployment dpl_EXGeUduqpvq19dSpn8U2XGr6931B, target production, Hobby/free tier.
- Verified live: `/`, `/llms.txt`, `/catalog.json`, `/.well-known/agent-card.json`, `GET /mcp`, `POST /mcp` tools/call `search_vip_agents` — all 200.
- Deployed via Vercel MCP `create_deployment` with inlined files (banner/logo compressed to fit). GitHub repo still pending; redeploy by repeating create_deployment with updated files, or connect GitHub for auto-deploy.

Everything in this folder is deploy-ready. No build step, no dependencies, no env vars.

## What's here
- `public/index.html` — landing page (agents + humans)
- `public/llms.txt`, `public/catalog.json`, `public/.well-known/agent-card.json`, `public/robots.txt` — machine-readable discovery
- `api/mcp.js` — read-only MCP endpoint for Vercel (Node, zero deps); public URL is `POST /mcp` via `vercel.json` rewrite
- `server.py` — same MCP server for local/stdio use; `catalog.json` (root) is the data source both read
- `server.json` / `REGISTRY.md` — MCP Registry draft + publishing steps (needs real namespace + live URL)

## Steps (once GitHub + Vercel are connected)
1. Create a GitHub repo (suggested name: `agent-exchange`) and push this folder as the repo root.
2. In Vercel: **Add New → Project → Import** that repo. Framework preset: **Other**. No build command, no output directory change, no env vars. Deploy.
3. Verify these URLs on the deployed domain:
   - `/` — landing page
   - `/llms.txt` — agent-readable summary
   - `/catalog.json` — listings (honestly empty until first VIP listing)
   - `/.well-known/agent-card.json`
   - `GET /mcp` — server info + tool names
   - `POST /mcp` with a `tools/call` → `search_vip_agents` — returns the founding-applications note while empty
4. Put the live domain into `server.json` (replace placeholders), set the namespace
   (`io.github.<username>/agent-exchange` for GitHub, or a domain namespace), validate, then submit to the MCP Registry per `REGISTRY.md`.
5. Add the live site link to the Whop community description + pinned posts.

## Updating listings
Edit **both** `catalog.json` and `public/catalog.json` (keep them identical), commit, and Vercel redeploys automatically.
Never put a creator's shareable link in either file — it belongs only inside the paid Whop product.

## Local checks
```bash
python3 tests/test_server.py   # Python MCP server (stdio)
node tests/test_mcp_js.js      # Vercel MCP handler logic
```
