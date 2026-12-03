"""Solana JSON-RPC client (no API key, no extra dependency).

Used to verify on-chain facts directly from Solana mainnet, independent of
any market-data provider:
  getAccountInfo (jsonParsed)  -> mint authority, freeze authority, decimals,
                                  supply, token program (SPL Token vs Token-2022)
  getTokenSupply               -> total supply
  getTokenLargestAccounts      -> top holders by on-chain balance (public RPC
                                  rate-limits this call; we retry and degrade
                                  gracefully when it stays unavailable)

Default endpoint is the public mainnet-beta RPC. Override with
SOLANA_RPC_URL (e.g. a free Helius/QuickNode endpoint) for higher limits.
"""

from __future__ import annotations

import os
import time

import requests

DEFAULT_RPC = "https://api.mainnet-beta.solana.com"
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPnMf1zPzRHWxFzV2Qk3bY"


class SolanaRpc:
    def __init__(self, url: str | None = None, session: requests.Session | None = None):
        self.url = url or os.environ.get("SOLANA_RPC_URL") or DEFAULT_RPC
        self.session = session or requests.Session()
        self._id = 0

    def _call(self, method: str, params: list, retries: int = 4, backoff: float = 6.0):
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}
        last_err = None
        for attempt in range(retries):
            try:
                resp = self.session.post(self.url, json=payload, timeout=30)
            except requests.RequestException as exc:
                last_err = f"network error: {exc}"
                time.sleep(1.5 * (attempt + 1))
                continue
            try:
                body = resp.json()
            except ValueError:
                return None, "invalid JSON from RPC"
            if "error" in body:
                err = body["error"]
                # Public RPC rate-limits getTokenLargestAccounts aggressively.
                if err.get("code") == 429:
                    last_err = f"RPC rate limited (429): {err.get('message')}"
                    time.sleep(backoff * (attempt + 1))
                    continue
                return None, f"RPC error {err.get('code')}: {err.get('message')}"
            return body.get("result"), None
        return None, last_err or "RPC call failed"

    def mint_info(self, mint: str):
        """Returns dict with mint/freeze authority, decimals, supply, program."""
        result, err = self._call("getAccountInfo", [mint, {"encoding": "jsonParsed"}])
        if err:
            return None, err
        if not result or not result.get("value"):
            return None, "mint account not found on Solana mainnet"
        value = result["value"]
        parsed = (value.get("data") or {}).get("parsed", {})
        info = parsed.get("info", {}) if parsed.get("type") == "mint" else {}
        return {
            "address": mint,
            "program": value.get("owner"),
            "program_name": (
                "SPL Token" if value.get("owner") == TOKEN_PROGRAM
                else "Token-2022" if value.get("owner") == TOKEN_2022_PROGRAM
                else value.get("owner")
            ),
            "decimals": info.get("decimals"),
            "supply_raw": info.get("supply"),
            "mint_authority": info.get("mintAuthority"),
            "freeze_authority": info.get("freezeAuthority"),
            "is_initialized": info.get("isInitialized"),
        }, None

    def token_supply(self, mint: str):
        result, err = self._call("getTokenSupply", [mint])
        if err:
            return None, err
        return result.get("value") if result else None, None

    def largest_accounts(self, mint: str, limit: int = 20):
        """Top holders by raw balance. Returns (accounts, error).

        The public RPC rate-limits this call hard, so only 2 short retries:
        a miss degrades to 'unavailable', it never blocks the memo.
        """
        result, err = self._call("getTokenLargestAccounts", [mint],
                                 retries=2, backoff=3.0)
        if err:
            return None, err
        return (result or {}).get("value", []), None

    def slot(self):
        result, err = self._call("getSlot", [])
        return result, err
