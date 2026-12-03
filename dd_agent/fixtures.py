"""Bundled sample data for `--sample` mode.

These fixtures let anyone run the full pipeline (scoring + memo + HTML)
with no API key and no network. They are shaped like real CoinGecko /
Solana responses but the values are illustrative. Any memo built from
them is watermarked SAMPLE DATA in its header.
"""

SAMPLE = {
    "input": "SAMPLE",
    "coin_id": "sample-coin",
    "name": "Sample Token",
    "symbol": "SMPL",
    "mint": "Smpl1111111111111111111111111111111111111111",
    "category": "Solana Meme",
    "price_usd": 0.00001234,
    "change_24h_pct": -3.2,
    "change_7d_pct": 12.4,
    "change_30d_pct": -18.6,
    "market_cap_usd": 12_400_000,
    "fdv_usd": 12_400_000,
    "volume_24h_usd": 1_850_000,
    "ath_usd": 0.00004567,
    "drawdown_from_ath_pct": 73.0,
    "total_liquidity_usd": 640_000,
    "pool_count": 3,
    "top10_share_pct": 34.2,
    "mint_verified": True,
    "program_name": "SPL Token",
    "decimals": 6,
    "supply_ui": "1,000,000,000",
    "mint_authority": None,
    "freeze_authority": None,
    "gt_score": 72,
    "pools": [
        {"dex": "Raydium", "liquidity": 410_000, "volume_24h": 1_100_000,
         "price": 0.00001234,
         "url": "https://www.geckoterminal.com/solana/pools/58oQChx4yWmvKdwLLZzBiB6iD5pBvHxJgj9vZxHhZvY"},
        {"dex": "Orca", "liquidity": 180_000, "volume_24h": 520_000,
         "price": 0.00001231,
         "url": "https://www.geckoterminal.com/solana/pools/7YttLkKzY8n6ly8rsv7o8vZGHFK8x6Jk3m3uFzC3T9E"},
        {"dex": "Meteora", "liquidity": 50_000, "volume_24h": 230_000,
         "price": 0.00001229,
         "url": "https://www.geckoterminal.com/solana/pools/9xQeWvG816bUx9EPjHmaT23yvSVY8sG8K5gLkZ9mN2Qp"},
    ],
    "notes": ["Sample run: values are illustrative fixtures, not live data."],
    "comparables": {"category": "Solana Meme", "median_mcap_usd": 8_200_000, "n": 50},
}

SAMPLE_SOURCES = {
    "price": "https://docs.coingecko.com/reference/simple-price",
    "market": "https://docs.coingecko.com/reference/coins-markets",
    "chart": "https://docs.coingecko.com/reference/coins-id-market-chart",
    "pools": "https://docs.coingecko.com/reference/token-data-by-token-address",
    "holders": "https://docs.coingecko.com/reference/top-token-holders-token-address",
}
