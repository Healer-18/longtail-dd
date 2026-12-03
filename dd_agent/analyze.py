"""Deterministic scoring for the due-diligence memo.

Four pillars, 25 points each (100 total). Every rule is a plain threshold
so a judge can reproduce the score from the cited figures. Missing data
scores neutral (12-13) and is flagged as UNKNOWN, never invented.

Verdict:  >= 70 PASS  |  45-69 CAUTION  |  < 45 AVOID
A critical red flag caps the verdict at AVOID whatever the points say.
"""

from __future__ import annotations

import statistics

PASS = 70
CAUTION = 45


def _band(value, bands):
    """bands: list of (threshold, points) checked high-to-low."""
    for threshold, points in bands:
        if value is not None and value >= threshold:
            return points
    return bands[-1][1]


def score_liquidity(d):
    """Liquidity + trading activity. Prefers onchain total liquidity,
    falls back to 24h volume / market cap for listed coins."""
    liq = d.get("total_liquidity_usd")
    vol = d.get("volume_24h_usd")
    mcap = d.get("market_cap_usd")
    if liq is not None:
        pts = _band(liq, [(1_000_000, 25), (250_000, 20), (50_000, 15),
                          (10_000, 10), (0, 5)])
        return pts, f"total DEX liquidity ${liq:,.0f}"
    if vol is not None and mcap:
        ratio = vol / mcap
        pts = _band(ratio, [(0.20, 25), (0.10, 20), (0.05, 15), (0.02, 10), (0, 5)])
        return pts, f"24h volume / market cap = {ratio:.1%}"
    return 12, "liquidity data unavailable"


def score_concentration(d):
    """Top-10 holder share. Lower is better."""
    top10 = d.get("top10_share_pct")
    if top10 is None:
        return 12, "top-10 holder share unavailable"
    pts = 25 if top10 <= 10 else 20 if top10 <= 20 else 15 if top10 <= 30 \
        else 10 if top10 <= 45 else 5
    return pts, f"top-10 holders own {top10:.1f}% of supply"


def score_security(d):
    """Mint/freeze authority + CoinGecko GT security score when available."""
    pts = 0
    parts = []
    mint_auth = d.get("mint_authority")
    freeze_auth = d.get("freeze_authority")
    if mint_auth is None and d.get("mint_verified"):
        pts += 10
        parts.append("mint authority renounced (cannot mint more)")
    elif mint_auth:
        parts.append("mint authority still live (supply can be inflated)")
    if freeze_auth is None and d.get("mint_verified"):
        pts += 10
        parts.append("freeze authority renounced (cannot freeze holders)")
    elif freeze_auth:
        parts.append("freeze authority still live (holders can be frozen)")
    gt = d.get("gt_score")
    if gt is not None:
        pts += 5 if gt >= 80 else 3 if gt >= 60 else 0
        parts.append(f"CoinGecko GT security score {gt:.0f}/100")
    if not d.get("mint_verified") and gt is None:
        return 12, "security data unavailable"
    if not parts:
        parts.append("no security signals available")
    return min(pts, 25), "; ".join(parts)


def score_momentum(d):
    """Price trend + drawdown. Rewards stability, penalises extremes."""
    chg_30d = d.get("change_30d_pct")
    chg_7d = d.get("change_7d_pct")
    ath_dd = d.get("drawdown_from_ath_pct")
    if chg_30d is None and ath_dd is None:
        return 12, "price history unavailable"
    pts = 13
    parts = []
    if chg_30d is not None:
        parts.append(f"30d change {chg_30d:+.1f}%")
        if -30 <= chg_30d <= 100:
            pts += 6
        elif chg_30d < -60 or chg_30d > 300:
            pts -= 4
    if chg_7d is not None:
        parts.append(f"7d change {chg_7d:+.1f}%")
        if abs(chg_7d) <= 30:
            pts += 3
    if ath_dd is not None:
        parts.append(f"{ath_dd:.0f}% below all-time high")
        pts += 3 if ath_dd <= 50 else -3 if ath_dd >= 90 else 0
    return max(0, min(pts, 25)), "; ".join(parts)


def analyze(d: dict) -> dict:
    pillars = {}
    for key, fn in [("liquidity", score_liquidity),
                    ("concentration", score_concentration),
                    ("security", score_security),
                    ("momentum", score_momentum)]:
        pts, why = fn(d)
        pillars[key] = {"points": pts, "max": 25, "why": why}
    total = sum(p["points"] for p in pillars.values())

    flags: list[dict] = []
    if d.get("mint_authority"):
        flags.append({"level": "critical",
                      "text": "Mint authority is still live — the creator can mint new tokens and dilute holders."})
    if d.get("freeze_authority"):
        flags.append({"level": "critical",
                      "text": "Freeze authority is still live — the creator can freeze any holder's tokens."})
    top10 = d.get("top10_share_pct")
    if top10 is not None and top10 > 50:
        flags.append({"level": "critical",
                      "text": f"Top-10 holders control {top10:.1f}% of supply — a single coordinated sell can crash the price."})
    elif top10 is not None and top10 > 30:
        flags.append({"level": "warning",
                      "text": f"Top-10 holders control {top10:.1f}% of supply — concentrated ownership."})
    liq = d.get("total_liquidity_usd")
    if liq is not None and liq < 50_000:
        flags.append({"level": "warning",
                      "text": f"Total DEX liquidity is only ${liq:,.0f} — thin liquidity means high slippage."})
    if d.get("gt_score") is not None and d["gt_score"] < 50:
        flags.append({"level": "warning",
                      "text": f"CoinGecko GT security score is low ({d['gt_score']:.0f}/100)."})
    if d.get("change_30d_pct") is not None and d["change_30d_pct"] < -60:
        flags.append({"level": "warning",
                      "text": f"Down {abs(d['change_30d_pct']):.0f}% in 30 days — strong downtrend."})

    critical = any(f["level"] == "critical" for f in flags)
    if critical or total < CAUTION:
        verdict, verdict_cn = "AVOID", "不建议"
    elif total < PASS:
        verdict, verdict_cn = "CAUTION", "谨慎"
    else:
        verdict, verdict_cn = "PASS", "通过"

    comp = d.get("comparables") or {}
    comp_note = None
    if comp.get("median_mcap_usd") and d.get("market_cap_usd"):
        ratio = d["market_cap_usd"] / comp["median_mcap_usd"]
        comp_note = (f"{d.get('name') or 'This token'} market cap "
                     f"(${d['market_cap_usd']:,.0f}) is {ratio:.1f}x the "
                     f"{comp.get('category', 'category')} median "
                     f"(${comp['median_mcap_usd']:,.0f}, n={comp.get('n')}).")

    return {"pillars": pillars, "total": total, "verdict": verdict,
            "verdict_cn": verdict_cn, "flags": flags,
            "comparables_note": comp_note}
