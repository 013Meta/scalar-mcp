# Scalar MCP — Hyperliquid & HIP-3 Market Data

Agent-agnostic **Streamable-HTTP MCP server** (plus optional zero-dependency Python stdio bridge) for **HyperCore** and **HIP-3** (`xyz:BRENTOIL`, `xyz:CL`, `xyz:NATGAS`, `xyz:SILVER`, `xyz:XYZ100`, etc.) market data — built by [Operand](https://www.operand.agency).

- **Portal & Free API Key:** [operand.agency/scalar](https://www.operand.agency/scalar)
- **API & Parquet Reference Docs:** [operand.agency/scalar/docs](https://www.operand.agency/scalar/docs)
- **Hosted MCP Endpoint:** `https://www.operand.agency/scalar/mcp`
- **Public R2 Archive Catalog (no key):** [operand.agency/scalar/v1/l2/coverage](https://www.operand.agency/scalar/v1/l2/coverage)

## Quick Start (Hosted Streamable-HTTP MCP)

No local install required. Mint a free Scout key (10 req/min · 100k req/mo · 7d history) at [operand.agency/scalar](https://www.operand.agency/scalar) or via `curl`:

```bash
curl -X POST https://www.operand.agency/scalar/v1/billing/free \
  -H "Content-Type: application/json" \
  -d '{"email":"you@domain.com"}'
```

Add to any MCP-compatible client or custom agent harness:

```json
{
  "mcpServers": {
    "scalar": {
      "url": "https://www.operand.agency/scalar/mcp",
      "headers": {
        "Authorization": "Bearer <SCALAR_API_KEY>"
      }
    }
  }
}
```

Or call directly over JSON-RPC 2.0 (no SDK required):

```bash
curl -X POST https://www.operand.agency/scalar/mcp \
  -H "Authorization: Bearer $SCALAR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "scalar_microstructure",
      "arguments": { "coin": "xyz:BRENTOIL", "include_ladder": true }
    }
  }'
```

## Optional Local Stdio Bridge

For harnesses that only support `stdio` MCP servers (zero third-party dependencies, Python 3.10+ stdlib only):

```bash
SCALAR_API_KEY=sc_live_... python3 scalar_mcp_stdio.py
```

```json
{
  "mcpServers": {
    "scalar": {
      "command": "python3",
      "args": ["/path/to/scalar-mcp/scalar_mcp_stdio.py"],
      "env": {
        "SCALAR_API_KEY": "sc_live_..."
      }
    }
  }
}
```

## Available Tools (17)

| Tool | Description |
|------|-------------|
| `scalar_microstructure` | Live HyperCore & HIP-3 L2 telemetry: mid, spread, top-5 imbalance, 60s OFI, Stoikov microprice skew, mark-oracle basis, and all-in exit-sweep ladder |
| `scalar_footprint` | Rolling 12h volume footprint clusters (`Bid x Ask`, Point of Control, delta, imbalances) across `1m`–`1d` intervals |
| `scalar_l2_coverage` | Live Cloudflare R2 `l2_v2` cold Zstd Parquet archive manifest by coin, stream (`bbo`, `l2_book`, `l2_book_20`, `trades`, `asset_ctx`), and date range |
| `scalar_l2_quality` | Verifiable daily compaction manifest (`_quality.json`): uptime %, p50/p95/max gap ms, duplicates removed, disconnect windows, and Parquet SHA-256 |
| `scalar_l2_export` | Time-bounded presigned R2 GET URLs for daily deduplicated `l2_v2` Parquet slices (`bbo` @ 200ms, `l2_book` 5-lvl @ 500ms, `l2_book_20` 20-lvl depth, `trades`, `asset_ctx`; $0 egress; Desk tier) |
| `scalar_wallet_xray` | Hyperliquid wallet fill statistics (empirical CVaR, PSR/DSR, MinTRL, Fractional Kelly, VWAP drift) |
| `scalar_candles` | Normalized epoch-ms Hyperliquid perpetual candles (cursor-paged) |
| `scalar_regime` | Saved universe regime snapshots (`velocity_score`, `vol_expansion`, `mom_z`, `volume_surge`) |
| `scalar_fills` | Canonical user execution history (bounded 31d window) |
| `scalar_context_brief` | Precomputed account snapshot and standing workspace notes |
| `scalar_memory_list` / `put` / `delete` | Read/write persistent workspace rules and trading notes |
| `scalar_signal_inspect` | Inspect exact saved scanner snapshots by cutoff or UUID |
| `scalar_indicator_reports` / `inspect` | List and inspect saved indicator publications |
| `scalar_order_book_datasets` | List published historical L2 order-book replay datasets |

## Direct R2 Parquet with DuckDB ($0 Egress)

```bash
# 1. Fetch presigned Parquet URLs (Desk tier)
URL=$(curl -s -H "X-Api-Key: $SCALAR_API_KEY" \
  "https://www.operand.agency/scalar/v1/l2/export?coin=xyz%3ABRENTOIL&stream=l2_book&start_date=2026-12-19&end_date=2026-12-19" \
  | jq -r '.files[0].download_url')

# 2. Query straight from R2 with DuckDB
duckdb -c "SELECT count(*) AS ticks, avg(spread_bps) AS avg_spread_bp, avg(bid_depth_5_usd) AS avg_bid5_usd FROM read_parquet('$URL');"
```

## License

MIT
