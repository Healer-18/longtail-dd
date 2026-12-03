"""CoinGecko API client for the LongTail DD agent.

Endpoints used (all documented at https://docs.coingecko.com):
  Classic (work without a key, low rate limit):
    GET /search                                  resolve ticker -> coin id
    GET /coins/{id}                              coin detail + categories
    GET /coins/markets                           market data + comparables
    GET /coins/{id}/market_chart                 price history (7d / 30d)
    GET /simple/price                            spot price
  Onchain (require a Demo or Pro API key; Demo key is free):
    GET /onchain/search/pools                    find pools by ticker/address
    GET /onchain/networks/solana/tokens/{addr}   token data + top pools
    GET /onchain/networks/solana/tokens/{addr}/info
                                                 Token Info: GT score, holder
                                                 distribution, mint/freeze
                                                 authority (Analyst+ for some fields)
    GET /onchain/networks/solana/tokens/{addr}/top_holders
                                                 top holders (Analyst plan+)
    GET /onchain/networks/solana/tokens/{addr}/ohlcv/{tf}
                                                 OHLCV candles

Every method returns (data, source_url) so the memo can cite the exact
endpoint behind every figure. A method that the current key tier cannot
use returns (None, reason) instead of raising, so the agent degrades
gracefully and says so in the memo.
"""

from __future__ import annotations

import os
import time

import requests

CLASSIC_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"

NETWORK = "solana"


class CoinGeckoClient:
    def __init__(self, api_key: str | None = None, tier: str = "demo",
                 session: requests.Session | None = None):
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY") or None
        self.tier = (tier or os.environ.get("COINGECKO_API_TIER", "demo")).lower()
        if self.api_key and self.tier == "pro":
            self.base = PRO_BASE
            self.key_header = "x-cg-pro-api-key"
        else:
            self.base = CLASSIC_BASE
            self.key_header = "x-cg-demo-api-key"
        self.session = session or requests.Session()
        self.session.headers.update({"Accept": "application/json"})
        if self.api_key:
            self.session.headers[self.key_header] = self.api_key
        # Tracks which endpoint families are actually usable with this key.
        self.onchain_available: bool | None = None
        self.key_tier_label = (
            "Pro API key" if (self.api_key and self.tier == "pro")
            else "Demo API key" if self.api_key
            else "no API key (public endpoints only)"
        )

    # -- low-level ------------------------------------------------------
    def _get(self, path: str, params: dict | None = None, retries: int = 3):
        """GET path. Returns (json_or_None, source_url, error_or_None)."""
        url = f"{self.base}{path}"
        last_err = None
        for attempt in range(retries):
            try:
                resp = self.session.get(url, params=params or {}, timeout=30)
            except requests.RequestException as exc:  # network error: retry
                last_err = f"network error: {exc}"
                time.sleep(1.5 * (attempt + 1))
                continue
            if resp.status_code == 429:
                last_err = "rate limited (HTTP 429)"
                time.sleep(5 * (attempt + 1))
                continue
            if resp.status_code in (401, 403):
                return None, url, f"HTTP {resp.status_code}: this endpoint needs an API key / higher plan"
            if resp.status_code != 200:
                return None, url, f"HTTP {resp.status_code}: {resp.text[:200]}"
            try:
                return resp.json(), url, None
            except ValueError:
                return None, url, "invalid JSON response"
        return None, url, last_err or "request failed"

    # -- classic endpoints (no key needed) ------------------------------
    def search(self, query: str):
        return self._get("/search", {"query": query})

    def coin_detail(self, coin_id: str):
        return self._get(f"/coins/{coin_id}", {
            "localization": "false", "tickers": "false",
            "market_data": "true", "community_data": "false",
            "developer_data": "false", "sparkline": "false",
        })

    def coin_markets(self, ids: list[str] | None = None, category: str | None = None,
                     per_page: int = 50):
        params = {"vs_currency": "usd", "order": "market_cap_desc",
                  "per_page": per_page, "page": 1,
                  "price_change_percentage": "24h,7d,30d"}
        if ids:
            params["ids"] = ",".join(ids)
        if category:
            params["category"] = category
        return self._get("/coins/markets", params)

    def market_chart(self, coin_id: str, days: int = 30):
        return self._get(f"/coins/{coin_id}/market_chart",
                         {"vs_currency": "usd", "days": days, "interval": "daily"})

    def simple_price(self, coin_id: str):
        return self._get("/simple/price", {
            "ids": coin_id, "vs_currencies": "usd",
            "include_market_cap": "true", "include_24h_vol": "true",
            "include_24h_change": "true",
        })

    # -- onchain endpoints (need Demo/Pro key) --------------------------
    def search_pools(self, query: str):
        data, url, err = self._get("/onchain/search/pools", {"query": query})
        self._note_onchain(err)
        return data, url, err

    def token_data(self, address: str):
        data, url, err = self._get(
            f"/onchain/networks/{NETWORK}/tokens/{address}",
            {"include": "top_pools"})
        self._note_onchain(err)
        return data, url, err

    def token_info(self, address: str):
        data, url, err = self._get(
            f"/onchain/networks/{NETWORK}/tokens/{address}/info")
        self._note_onchain(err)
        return data, url, err

    def token_top_holders(self, address: str, holders: int = 10):
        data, url, err = self._get(
            f"/onchain/networks/{NETWORK}/tokens/{address}/top_holders",
            {"holders": holders})
        self._note_onchain(err)
        return data, url, err

    def token_ohlcv(self, address: str, timeframe: str = "day", limit: int = 30):
        data, url, err = self._get(
            f"/onchain/networks/{NETWORK}/tokens/{address}/ohlcv/{timeframe}",
            {"aggregate": "1", "limit": limit})
        self._note_onchain(err)
        return data, url, err

    def token_pools(self, address: str):
        data, url, err = self._get(
            f"/onchain/networks/{NETWORK}/tokens/{address}/pools")
        self._note_onchain(err)
        return data, url, err

    def _note_onchain(self, err: str | None):
        if self.onchain_available is None:
            self.onchain_available = err is None or "needs an API key" not in (err or "")
