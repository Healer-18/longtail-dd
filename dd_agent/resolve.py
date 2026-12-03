"""Resolve user input (ticker, CoinGecko id, or Solana mint address) into a
research target: a CoinGecko coin id and/or a Solana mint address.

Priority:
  1. Base58-looking string of 32-44 chars -> treat as Solana mint address,
     verify it exists on-chain, then look up its pools to find the ticker.
  2. Otherwise treat as ticker / name -> CoinGecko /search, prefer an exact
     symbol match, then look up the coin's Solana platform address
     (platforms.solana in coin detail) so the on-chain checks can run too.
"""

from __future__ import annotations

import re

_BASE58 = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def looks_like_address(text: str) -> bool:
    return bool(_BASE58.match(text.strip()))


def resolve(cg, rpc, query: str):
    """Returns (target_dict, notes list). target has keys: input, coin_id,
    name, symbol, mint, category, platform_address."""
    query = query.strip()
    notes: list[str] = []
    target = {"input": query, "coin_id": None, "name": None,
              "symbol": None, "mint": None, "category": None}

    if looks_like_address(query):
        target["mint"] = query
        mint, err = rpc.mint_info(query)
        if err:
            notes.append(f"Solana on-chain check failed for {query}: {err}")
        else:
            notes.append(
                f"Mint verified on Solana mainnet "
                f"({mint['program_name']}, {mint['decimals']} decimals)")
        pools, url, err = cg.search_pools(query)
        if pools and pools.get("data"):
            first = pools["data"][0]
            attrs = first.get("attributes", {})
            base = attrs.get("base_token_price_usd") is not None
            target["symbol"] = attrs.get("base_token_symbol") or attrs.get("name", "").split("/")[0]
            target["name"] = attrs.get("name")
        # Try to match a listed coin by the same mint via search on the symbol.
        if target.get("symbol"):
            coins, _, _ = cg.search(target["symbol"])
            if coins:
                for c in coins.get("coins", []):
                    if c.get("symbol", "").upper() == target["symbol"].upper():
                        target["coin_id"] = c["id"]
                        target["name"] = c["name"]
                        break
        return target, notes

    # Ticker / name path.
    coins, url, err = cg.search(query)
    if err or not coins or not coins.get("coins"):
        notes.append(f"CoinGecko search for '{query}' failed: {err or 'no matches'}")
        return target, notes
    q = query.upper()
    exact = [c for c in coins["coins"] if c.get("symbol", "").upper() == q]
    ranked = [c for c in coins["coins"] if c.get("api_symbol", "").lower() == query.lower()]
    pick = (exact or ranked or coins["coins"])[0]
    target["coin_id"] = pick["id"]
    target["name"] = pick["name"]
    target["symbol"] = pick["symbol"].upper()
    if len(exact) > 1:
        notes.append(f"Multiple coins share ticker {q}; picked {pick['name']} "
                     f"(rank #{pick.get('market_cap_rank')}). Use the mint address for an exact match.")
    detail, _, derr = cg.coin_detail(pick["id"])
    if detail:
        target["category"] = (detail.get("categories") or [None])[0]
        platforms = detail.get("platforms") or {}
        if platforms.get("solana"):
            target["mint"] = platforms["solana"]
            notes.append(f"Solana mint from CoinGecko coin detail: {target['mint']}")
    else:
        notes.append(f"Coin detail lookup failed: {derr}")
    return target, notes
