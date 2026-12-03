# LongTail DD — Token Due-Diligence Agent

> **CoinGecko Long Tail hackathon · AI Agents track** · Built 3 Dec 2026 (new project, built during the hackathon)

Give it a ticker or a Solana mint address. It pulls live price history,
liquidity, holder concentration and security signals from the
**CoinGecko API**, verifies the mint on **Solana mainnet** itself, and
writes a short due-diligence memo in which **every number links to the
data behind it** — nothing is invented, and missing data is labelled
unavailable instead of guessed.

Example verdict for BONK (live run, 3 Dec 2026): **PASS 71/100** — see
[`examples/memo-BONK.md`](examples/memo-BONK.md).

## Demo video (≤ 3 min)

🎬 [Demo video — YouTube link to be added after recording](https://www.youtube.com/) ·
Script & shot list: [`demo/DEMO_SCRIPT.md`](demo/DEMO_SCRIPT.md)

## Quick start

```bash
git clone https://github.com/Healer-18/longtail-dd.git
cd longtail-dd
pip install -r requirements.txt

# Works immediately with public endpoints + Solana RPC (no key):
python -m dd_agent BONK --out memo-BONK.md --html

# A Solana mint address works too (long-tail tokens):
python -m dd_agent DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 --out memo.md

# Offline demo (bundled fixtures, watermarked SAMPLE DATA):
python -m dd_agent --sample --out sample-memo.md --html
```

Optional — unlock the full onchain sections with a free key:

```bash
cp .env.example .env   # then put your key in COINGECKO_API_KEY
export COINGECKO_API_KEY=your_key_here
python -m dd_agent BONK --out memo-BONK.md --html
```

How to get the key: the hackathon's free Analyst key — fill the access
form linked on the [official listing](https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/)
before **12 Dec 2026, 23:59 UTC** (see [`demo/API_KEY_CLAIM.md`](demo/API_KEY_CLAIM.md)).
A plain free Demo key from <https://www.coingecko.com/en/api> also works.

## What it does

```
ticker / mint address
      │  resolve (CoinGecko /search, or onchain search by address)
      ▼
┌─ CoinGecko API ─────────────────────────────┐
│ /coins/markets   price, mcap, FDV, volume   │
│ /coins/{id}/market_chart   30-day history   │
│ /onchain/.../tokens/{addr}   pools, liquidity│  (needs key)
│ /onchain/.../tokens/{addr}/info   GT score, │
│   holder distribution, mint/freeze flags    │  (needs key)
│ /onchain/.../top_holders   top-10 share    │  (needs Analyst key)
│ /onchain/.../ohlcv   candles for unlisted  │  (needs key)
└─────────────────────────────────────────────┘
      │  + Solana mainnet RPC (no key)
      ▼  getAccountInfo → mint/freeze authority, supply
         getTokenLargestAccounts → holder concentration fallback
      ▼
 deterministic scoring (4 pillars × 25) → Markdown + HTML memo
```

### Scoring (reproducible, plain thresholds)

| Pillar | What it measures |
|---|---|
| Liquidity (25) | Total DEX liquidity, or 24h volume / market cap |
| Concentration (25) | Top-10 holder share of supply (lower = better) |
| Security (25) | Mint authority renounced, freeze authority renounced, CoinGecko GT security score |
| Momentum (25) | 30d / 7d change, drawdown from ATH |

**Verdict:** ≥ 70 PASS · 45–69 CAUTION · < 45 AVOID. Any critical red flag
(live mint authority, live freeze authority, top-10 > 50%) caps the verdict
at AVOID. Missing data scores neutral and is flagged — never invented.

## How CoinGecko API is used

CoinGecko data is the core of the product — every figure in the memo comes
from it, with a source link per figure:

- **Discovery:** `/search` resolves a ticker to a coin id; `/onchain/search/pools`
  resolves a mint address to its pools.
- **Market data:** `/coins/markets` (price, market cap, FDV, 24h volume, ATH)
  and `/coins/{id}/market_chart` (30-day price history) — these work without
  a key, so the agent is useful out of the box.
- **Onchain data (the long tail):** token data + top pools, Token Info
  (GT security score, holder distribution, mint/freeze authority),
  top holders, and OHLCV — these need the free Demo/Analyst key and are
  what make the agent work for unlisted Solana tokens, not just listed coins.
- **Comparables:** same-category median market cap from `/coins/markets?category=…`,
  so the memo says whether the token is big or small *for its category*.
- Attribution follows the [CoinGecko attribution guide](https://brand.coingecko.com):
  "Data: CoinGecko API" appears in every memo and in the HTML footer.

## How Solana is used

Solana is not a label — the agent verifies facts on-chain, independent of
any market-data provider:

- **`getAccountInfo` (jsonParsed)** on the mint: confirms the token exists,
  reads mint authority, freeze authority, decimals, supply and token program
  (SPL Token vs Token-2022). A live mint/freeze authority is a critical flag.
- **`getTokenSupply`**: cross-checks total supply.
- **`getTokenLargestAccounts`**: fallback holder-concentration source when
  the CoinGecko top-holders endpoint is unavailable (public RPC rate-limits
  this call; the agent retries briefly and degrades gracefully).
- The memo links every mint to [Solscan](https://solscan.io) for verification.

## Screenshots

![CLI run](screenshots/01-cli-run.png)
_Live run: `python -m dd_agent BONK`_

![Memo](screenshots/02-memo.png)
_The Markdown memo — every figure has a source link_

![Scores](screenshots/03-scores.png)
_Pillar scores from the live BONK run_

## Project layout

```
dd_agent/
  cli.py          orchestration: resolve → fetch → score → memo
  coingecko.py    CoinGecko client (classic + onchain, key-aware, 429 retries)
  solana_rpc.py   Solana JSON-RPC client (no key, no extra deps)
  resolve.py      ticker / mint → coin id + mint address
  analyze.py      deterministic 4-pillar scoring + flags
  memo.py         Markdown + HTML memo renderer (every figure cited)
  fixtures.py     sample data for --sample offline demo
examples/memo-BONK.md   live memo from 3 Dec 2026 (no API key)
demo/DEMO_SCRIPT.md     3-minute demo video script
tools/make_screenshots.py  regenerates screenshots from live runs
```

## Limits (stated honestly)

- Onchain endpoints (pools, Token Info, top holders) return HTTP 401 without
  an API key — the memo says so and still delivers the market + Solana-RPC
  sections. Claim the free key to unlock them.
- The public Solana RPC rate-limits `getTokenLargestAccounts`; set
  `SOLANA_RPC_URL` to a free Helius/QuickNode endpoint for higher limits.
- This memo is research, not investment advice.

## License

MIT — see [LICENSE](LICENSE).
