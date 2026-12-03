"""Render the due-diligence memo as Markdown (and a styled HTML twin).

Rule: every number in the memo carries a source link — a CoinGecko API
endpoint, a GeckoTerminal page, or a Solana explorer link. Numbers without
a source are labelled "unavailable", never invented.
"""

from __future__ import annotations

import html
from datetime import datetime, timezone

GT = "https://www.geckoterminal.com/solana/pools/"


def _fmt_usd(v):
    if v is None:
        return "n/a"
    if v >= 1_000_000_000:
        return f"${v / 1e9:.2f}B"
    if v >= 1_000_000:
        return f"${v / 1e6:.2f}M"
    if v >= 1_000:
        return f"${v / 1e3:.1f}K"
    if v >= 1:
        return f"${v:,.2f}"
    if v >= 0.0001:
        return f"${v:.6f}".rstrip("0").rstrip(".")
    if v > 0:
        return f"${v:.8f}".rstrip("0").rstrip(".")
    return "$0"


def _fmt_pct(v):
    return f"{v:+.1f}%" if v is not None else "n/a"


def _src(label, url):
    return f"[{label}]({url})" if url else label


def render_markdown(d: dict, analysis: dict, sources: dict, sample: bool = False) -> str:
    name = d.get("name") or d.get("symbol") or d.get("input")
    sym = d.get("symbol") or ""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = []
    lines.append(f"# Due-Diligence Memo — {name} ({sym})")
    lines.append("")
    if sample:
        lines.append("> ⚠️ **SAMPLE DATA** — this memo was generated from bundled fixtures, "
                     "not live API data. Run without `--sample` for a live memo.")
        lines.append("")
    lines.append(f"_Generated {now} by LongTail DD · "
                 "Data: [CoinGecko API](https://docs.coingecko.com) + Solana mainnet RPC_")
    lines.append("")
    v = analysis["verdict"]
    emoji = {"PASS": "✅", "CAUTION": "⚠️", "AVOID": "🛑"}[v]
    lines.append(f"## Verdict: {emoji} {v} ({analysis['verdict_cn']}) — "
                 f"{analysis['total']}/100")
    lines.append("")
    lines.append("| Pillar | Score | Basis |")
    lines.append("|---|---|---|")
    for key, p in analysis["pillars"].items():
        lines.append(f"| {key.capitalize()} | {p['points']}/25 | {p['why']} |")
    lines.append("")
    if analysis["flags"]:
        lines.append("### 🚩 Flags")
        lines.append("")
        for f in analysis["flags"]:
            icon = "🔴" if f["level"] == "critical" else "🟡"
            lines.append(f"- {icon} {f['text']}")
        lines.append("")
    lines.append("## Key figures")
    lines.append("")
    lines.append(f"- **Price:** {_fmt_usd(d.get('price_usd'))} "
                 f"(24h {_fmt_pct(d.get('change_24h_pct'))}) — "
                 f"{_src('CoinGecko', sources.get('price'))}")
    lines.append(f"- **Market cap:** {_fmt_usd(d.get('market_cap_usd'))} · "
                 f"**FDV:** {_fmt_usd(d.get('fdv_usd'))} — "
                 f"{_src('CoinGecko', sources.get('market'))}")
    lines.append(f"- **24h volume:** {_fmt_usd(d.get('volume_24h_usd'))} — "
                 f"{_src('CoinGecko', sources.get('market'))}")
    if d.get("total_liquidity_usd") is not None:
        lines.append(f"- **Total DEX liquidity:** {_fmt_usd(d.get('total_liquidity_usd'))} "
                     f"across {d.get('pool_count', '?')} pools — "
                     f"{_src('CoinGecko onchain', sources.get('pools'))}")
    lines.append(f"- **30d change:** {_fmt_pct(d.get('change_30d_pct'))} · "
                 f"**7d change:** {_fmt_pct(d.get('change_7d_pct'))} — "
                 f"{_src('CoinGecko market chart', sources.get('chart'))}")
    if d.get("drawdown_from_ath_pct") is not None:
        lines.append(f"- **Drawdown from ATH:** {d['drawdown_from_ath_pct']:.0f}% "
                     f"(ATH {_fmt_usd(d.get('ath_usd'))}) — "
                     f"{_src('CoinGecko', sources.get('market'))}")
    if d.get("top10_share_pct") is not None:
        lines.append(f"- **Top-10 holders:** {d['top10_share_pct']:.1f}% of supply — "
                     f"{_src('CoinGecko top holders', sources.get('holders'))}")
    elif d.get("largest_accounts"):
        accs = d["largest_accounts"]
        top10 = sum(a.get("share_pct", 0) for a in accs[:10])
        lines.append(f"- **Top-10 holders (Solana RPC):** {top10:.1f}% of supply — "
                     f"[Solana RPC getTokenLargestAccounts](https://docs.solana.com/api/http#gettokenlargestaccounts)")
    else:
        lines.append("- **Top-10 holders:** unavailable (needs CoinGecko Analyst key or an uncrowded RPC) — "
                     "scored neutral, not assumed.")
    lines.append("")
    lines.append("## Solana on-chain verification")
    lines.append("")
    if d.get("mint_verified"):
        lines.append(f"- Mint: `{d.get('mint')}` — "
                     f"[Solscan](https://solscan.io/token/{d.get('mint')})")
        lines.append(f"- Token program: {d.get('program_name')} · Decimals: {d.get('decimals')} · "
                     f"Supply: {d.get('supply_ui', 'n/a')}")
        lines.append(f"- Mint authority: **{'LIVE ⚠️' if d.get('mint_authority') else 'renounced ✅'}** · "
                     f"Freeze authority: **{'LIVE ⚠️' if d.get('freeze_authority') else 'renounced ✅'}**")
        lines.append("- Source: Solana mainnet RPC `getAccountInfo` (jsonParsed)")
    else:
        lines.append(f"- On-chain mint check unavailable: {d.get('mint_error') or 'no mint address resolved'}")
    lines.append("")
    if d.get("pools"):
        lines.append("## Top DEX pools (Solana)")
        lines.append("")
        lines.append("| Pool (DEX) | Liquidity | 24h volume | Price |")
        lines.append("|---|---|---|---|")
        for p in d["pools"][:5]:
            lines.append(f"| [{p['dex']}]({p['url']}) | {_fmt_usd(p['liquidity'])} | "
                         f"{_fmt_usd(p['volume_24h'])} | {_fmt_usd(p['price'])} |")
        lines.append("")
    if analysis.get("comparables_note"):
        lines.append("## Comparables")
        lines.append("")
        lines.append(analysis["comparables_note"])
        lines.append("")
    if d.get("notes"):
        lines.append("## Notes")
        lines.append("")
        for n in d["notes"]:
            lines.append(f"- {n}")
        lines.append("")
    lines.append("## Methodology & limits")
    lines.append("")
    lines.append("- Scores are deterministic thresholds over cited figures (see README). "
                 "Missing data scores neutral and is flagged, never filled in.")
    lines.append("- Onchain endpoints (pools, Token Info, top holders) need a free "
                 "CoinGecko Demo/Analyst API key; without one the memo uses the public "
                 "market endpoints + Solana RPC and says which sections are missing.")
    lines.append("- This memo is research, not investment advice.")
    lines.append("")
    lines.append("---")
    lines.append("_Data: CoinGecko API ([attribution](https://brand.coingecko.com)) · "
                 "Solana mainnet RPC · Generated by LongTail DD_")
    return "\n".join(lines)


def render_html(md_text: str, title: str) -> str:
    """Minimal Markdown-to-HTML for the memo (no external dependency)."""
    out = ["<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">",
           f"<title>{html.escape(title)}</title><style>",
           "body{font-family:-apple-system,'Segoe UI',Roboto,sans-serif;max-width:760px;"
           "margin:32px auto;padding:0 20px;color:#1a1a2e;line-height:1.6}",
           "h1{font-size:24px;border-bottom:2px solid #16a34a;padding-bottom:8px}",
           "h2{font-size:18px;margin-top:28px}table{border-collapse:collapse;width:100%}",
           "th,td{border:1px solid #ddd;padding:8px 10px;text-align:left;font-size:14px}",
           "th{background:#f0fdf4}code{background:#f3f4f6;padding:2px 5px;border-radius:4px}",
           "blockquote{border-left:4px solid #f59e0b;background:#fffbeb;padding:10px 14px}",
           "a{color:#15803d}.muted{color:#666;font-size:13px}</style></head><body>"]
    in_table = False
    for line in md_text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if set(cells) <= {"---", ""} or all(set(c) <= {"-", " "} for c in cells):
                continue
            if not in_table:
                out.append("<table>")
                in_table = True
            tag = "th" if line.startswith("| ") and "---" in md_text else "td"
            row = "".join(f"<{tag}>{_md_inline(c)}</{tag}>" for c in cells)
            out.append(f"<tr>{row}</tr>")
            continue
        if in_table:
            out.append("</table>")
            in_table = False
        if s.startswith("# "):
            out.append(f"<h1>{_md_inline(s[2:])}</h1>")
        elif s.startswith("## "):
            out.append(f"<h2>{_md_inline(s[3:])}</h2>")
        elif s.startswith("### "):
            out.append(f"<h3>{_md_inline(s[4:])}</h3>")
        elif s.startswith("> "):
            out.append(f"<blockquote>{_md_inline(s[2:])}</blockquote>")
        elif s.startswith("- "):
            out.append(f"<ul><li>{_md_inline(s[2:])}</li></ul>")
        elif s.startswith("---"):
            out.append("<hr>")
        elif s:
            out.append(f"<p>{_md_inline(s)}</p>")
    if in_table:
        out.append("</table>")
    out.append("</body></html>")
    return "\n".join(out)


def _md_inline(text: str) -> str:
    import re
    text = html.escape(text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"_([^_]+)_", r"<em>\1</em>", text)
    return text
