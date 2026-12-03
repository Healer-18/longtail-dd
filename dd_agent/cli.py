"""LongTail DD — Token Due-Diligence Agent (CoinGecko Long Tail hackathon,
AI Agents track).

Usage:
    python -m dd_agent BONK                  # ticker (listed coin)
    python -m dd_agent <solana-mint>         # long-tail token by address
    python -m dd_agent BONK --out memo.md    # write Markdown memo
    python -m dd_agent BONK --html           # also write an HTML memo
    python -m dd_agent --sample              # offline demo with fixtures
    python -m dd_agent BONK --json           # print the raw data as JSON

Environment:
    COINGECKO_API_KEY   free Demo key (or Pro) — unlocks onchain endpoints
    COINGECKO_API_TIER  demo | pro (default demo)
    SOLANA_RPC_URL      Solana RPC endpoint (default public mainnet-beta)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

from . import analyze, fixtures, memo as memo_mod, resolve as resolve_mod
from .coingecko import CLASSIC_BASE, CoinGeckoClient
from .solana_rpc import SolanaRpc


def _collect_live(cg: CoinGeckoClient, rpc: SolanaRpc, query: str):
    target, notes = resolve_mod.resolve(cg, rpc, query)
    d = dict(target)
    d["notes"] = notes
    sources: dict[str, str] = {}

    # --- classic market data (works without a key) ----------------------
    if target.get("coin_id"):
        cid = target["coin_id"]
        markets, url, err = cg.coin_markets(ids=[cid])
        sources["market"] = url
        if markets:
            m = markets[0]
            d["price_usd"] = m.get("current_price")
            d["market_cap_usd"] = m.get("market_cap")
            d["fdv_usd"] = m.get("fully_diluted_valuation")
            d["volume_24h_usd"] = m.get("total_volume")
            d["change_24h_pct"] = m.get("price_change_percentage_24h")
            d["change_7d_pct"] = m.get("price_change_percentage_7d_in_currency")
            d["change_30d_pct"] = m.get("price_change_percentage_30d_in_currency")
            d["ath_usd"] = m.get("ath")
            if m.get("ath") and m.get("current_price"):
                d["drawdown_from_ath_pct"] = (1 - m["current_price"] / m["ath"]) * 100
        else:
            notes.append(f"Market data unavailable: {err}")
        chart, curl, cerr = cg.market_chart(cid, days=30)
        sources["chart"] = curl
        if chart and chart.get("prices"):
            prices = [p[1] for p in chart["prices"]]
            if len(prices) >= 2 and d.get("change_30d_pct") is None:
                d["change_30d_pct"] = (prices[-1] / prices[0] - 1) * 100
        # Comparables: same-category median market cap.
        if target.get("category"):
            peers, purl, perr = cg.coin_markets(category=target["category"], per_page=50)
            if peers:
                mcaps = [p["market_cap"] for p in peers if p.get("market_cap")]
                if mcaps:
                    import statistics
                    d["comparables"] = {
                        "category": target["category"],
                        "median_mcap_usd": statistics.median(mcaps),
                        "n": len(mcaps),
                    }
        sources["price"] = f"{CLASSIC_BASE}/simple/price?ids={cid}&vs_currencies=usd"

    # --- onchain data (needs API key) -----------------------------------
    mint = target.get("mint")
    if mint:
        tok, url, err = cg.token_data(mint)
        sources["pools"] = url
        if tok:
            attrs = (tok.get("data") or {}).get("attributes", {})
            d.setdefault("price_usd", _to_float(attrs.get("price_usd")))
            d.setdefault("market_cap_usd", _to_float(attrs.get("market_cap_usd")))
            d.setdefault("fdv_usd", _to_float(attrs.get("fdv_usd")))
            d.setdefault("volume_24h_usd", _to_float(attrs.get("volume_usd", {}).get("h24")))
            d["total_liquidity_usd"] = _to_float(attrs.get("total_reserve_in_usd"))
            d["name"] = d.get("name") or attrs.get("name")
            d["symbol"] = d.get("symbol") or attrs.get("symbol")
            pools = (tok.get("data") or {}).get("relationships", {}).get("top_pools", {}).get("data", [])
            d["pool_count"] = len(pools)
        else:
            notes.append(f"Onchain token data unavailable: {err}")
        info, iurl, ierr = cg.token_info(mint)
        if info:
            attrs = (info.get("data") or {}).get("attributes", {})
            gt = attrs.get("gt_score")
            if gt is not None:
                d["gt_score"] = float(gt)
            holders = attrs.get("holders") or {}
            dist = holders.get("distribution") or {}
            if dist.get("top_10_percentage") is not None:
                d["top10_share_pct"] = float(dist["top_10_percentage"])
            sec = attrs.get("security") or {}
            if sec.get("mint_authority") is not None:
                d["mint_authority_cg"] = sec.get("mint_authority")
            if sec.get("freeze_authority") is not None:
                d["freeze_authority_cg"] = sec.get("freeze_authority")
        else:
            notes.append(f"Token Info unavailable: {ierr}")
        holders, hurl, herr = cg.token_top_holders(mint, holders=10)
        sources["holders"] = hurl
        if holders:
            hs = (holders.get("data") or {}).get("attributes", {}).get("holders", [])
            if hs:
                d["top10_share_pct"] = sum(float(h.get("percentage", 0)) for h in hs)
                d["top_holders"] = hs
        else:
            notes.append(f"Top holders unavailable: {herr}")
        pools, purl, perr = cg.token_pools(mint)
        if pools:
            rows = []
            for p in (pools.get("data") or [])[:5]:
                a = p.get("attributes", {})
                rel = (p.get("relationships") or {}).get("dex", {}).get("data", {})
                rows.append({
                    "dex": rel.get("id", "unknown"),
                    "liquidity": _to_float(a.get("reserve_in_usd")),
                    "volume_24h": _to_float((a.get("volume_usd") or {}).get("h24")),
                    "price": _to_float(a.get("base_token_price_usd")),
                    "url": f"https://www.geckoterminal.com/solana/pools/{a.get('address')}",
                })
            if rows:
                d["pools"] = rows
                if d.get("total_liquidity_usd") is None:
                    d["total_liquidity_usd"] = sum(r["liquidity"] or 0 for r in rows)
        # OHLCV for price history when the coin is not listed.
        if d.get("change_30d_pct") is None:
            ohlcv, ourl, oerr = cg.token_ohlcv(mint, "day", 30)
            if ohlcv:
                bars = (ohlcv.get("data") or {}).get("attributes", {}).get("ohlcv_list", [])
                if len(bars) >= 2:
                    d["change_30d_pct"] = (bars[-1][4] / bars[0][1] - 1) * 100
            else:
                notes.append(f"Onchain OHLCV unavailable: {oerr}")

    # --- Solana on-chain verification (always attempted) -----------------
    if mint:
        minfo, merr = rpc.mint_info(mint)
        if minfo:
            d["mint_verified"] = True
            d["program_name"] = minfo["program_name"]
            d["decimals"] = minfo["decimals"]
            d["mint_authority"] = minfo["mint_authority"]
            d["freeze_authority"] = minfo["freeze_authority"]
            supply = rpc.token_supply(mint)[0]
            if supply:
                raw = float(supply.get("amount", 0))
                dec = minfo["decimals"] or 0
                d["supply_ui"] = f"{raw / (10 ** dec):,.0f}"
            if d.get("top10_share_pct") is None:
                largest, lerr = rpc.largest_accounts(mint)
                if largest:
                    total = raw if supply else None
                    accs = []
                    for a in largest[:20]:
                        amt = float(a.get("amount", 0))
                        accs.append({"address": a.get("address"),
                                     "share_pct": (amt / total * 100) if total else None})
                    d["largest_accounts"] = accs
                    d["top10_share_pct"] = sum(x["share_pct"] or 0 for x in accs[:10])
                else:
                    notes.append(f"Solana largest-accounts lookup failed: {lerr}")
        else:
            d["mint_error"] = merr
            notes.append(f"Solana mint verification failed: {merr}")

    if not cg.api_key:
        notes.append("No CoinGecko API key set — onchain sections (pools, Token Info, "
                     "top holders) are unavailable. Claim the free hackathon Analyst key "
                     "and set COINGECKO_API_KEY to unlock them.")
    return d, sources


def _to_float(v):
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="LongTail DD — token due-diligence agent")
    ap.add_argument("query", nargs="?", help="ticker, CoinGecko id, or Solana mint address")
    ap.add_argument("--out", help="write Markdown memo to this file")
    ap.add_argument("--html", action="store_true", help="also write an HTML memo next to --out (or stdout name)")
    ap.add_argument("--json", action="store_true", help="print raw collected data as JSON")
    ap.add_argument("--sample", action="store_true", help="offline demo with bundled fixtures")
    args = ap.parse_args(argv)

    if args.sample:
        d = dict(fixtures.SAMPLE)
        sources = dict(fixtures.SAMPLE_SOURCES)
        sample = True
    else:
        if not args.query:
            ap.error("provide a ticker or mint address, or use --sample")
        cg = CoinGeckoClient()
        rpc = SolanaRpc()
        d, sources = _collect_live(cg, rpc, args.query)
        sample = False
        if not d.get("coin_id") and not d.get("mint_verified"):
            print(f"Could not resolve '{args.query}': no CoinGecko coin and no "
                  f"Solana mint found. Check the ticker spelling, or pass the "
                  f"exact Solana mint address.", file=sys.stderr)
            for n in d.get("notes", []):
                print(f"  - {n}", file=sys.stderr)
            return 2

    result = analyze.analyze(d)
    md = memo_mod.render_markdown(d, result, sources, sample=sample)

    if args.json:
        print(json.dumps({"data": d, "analysis": result}, indent=2, default=str))
        return 0
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"Memo written to {args.out}")
        if args.html:
            html_path = os.path.splitext(args.out)[0] + ".html"
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(memo_mod.render_html(
                    md, f"DD Memo — {d.get('name') or d.get('symbol') or d.get('input')}"))
            print(f"HTML memo written to {html_path}")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
