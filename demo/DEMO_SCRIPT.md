# Demo video script — LongTail DD (≤ 3:00)

Record in one take with the terminal + memo on screen. Target: show a real
run, a real memo, and the two things judges care about (grounded numbers,
Solana verification). Total budget 2:45.

| Time | On screen | Say / do |
|---|---|---|
| 0:00–0:15 | README title | "This is LongTail DD — a token due-diligence agent for the CoinGecko Long Tail hackathon. Give it a ticker or a Solana mint, it writes a memo where every number links to its source." |
| 0:15–0:45 | Terminal | `python -m dd_agent BONK --out memo-BONK.md --html` — run it live. Point out it works with no API key. |
| 0:45–1:20 | Memo (Markdown) | Scroll the verdict + scores: "PASS 71 out of 100. Four pillars: liquidity, concentration, security, momentum — all plain thresholds, reproducible." |
| 1:20–1:50 | Memo key figures | "Price, market cap, 30-day change — each one has a link to the exact CoinGecko endpoint. Nothing invented: top-10 holders says unavailable here, because that endpoint needs the Analyst key — it scores neutral instead of guessing." |
| 1:50–2:20 | Solana section | "Then it verifies the mint on Solana itself: mint authority renounced, freeze authority renounced, straight from mainnet RPC — not from a data vendor." |
| 2:20–2:40 | Long-tail: mint address | `python -m dd_agent <paste a pump mint>` — "Same flow for an unlisted long-tail token, by address. With the free Analyst key this unlocks pools, Token Info and top holders." |
| 2:40–2:45 | README + repo link | "Repo link and setup are in the README. Data: CoinGecko API. Thanks!" |

## Recording checklist

- [ ] Terminal font ≥ 16pt, dark background, window 1280×720
- [ ] Run the BONK command live (do not pre-record the output)
- [ ] Open `examples/memo-BONK.html` in the browser for the memo shots
- [ ] Keep it under 3:00 — trim pauses, not content
- [ ] Upload to YouTube / Loom (public link), paste the link into README.md
  (replace the placeholder) and into the Superteam submission form
- [ ] Say "Data: CoinGecko API" on screen at least once (attribution)
