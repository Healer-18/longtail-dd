"""Render README screenshots from REAL agent output (no mock text).

1. Runs the agent live on BONK (no key) and captures terminal output.
2. Renders the captured output as a terminal-style PNG.
3. Renders the memo's verdict + pillar table as a second PNG.
4. Draws a score-bar graphic from the real analysis JSON.
Run: python3 tools/make_screenshots.py
"""

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "screenshots"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def term_png(lines, path, width=1100):
    font = ImageFont.truetype(MONO, 15)
    lh = 21
    pad = 18
    height = pad * 2 + lh * len(lines)
    img = Image.new("RGB", (width, height), (13, 17, 23))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 34], fill=(30, 41, 59))
    d.text((14, 8), "● ● ●  longtail-dd — terminal", font=ImageFont.truetype(SANS, 13), fill=(148, 163, 184))
    y = 34 + pad
    for line in lines:
        d.text((pad, y), line[:130], font=font, fill=(226, 232, 240))
        y += lh
    img.save(path)
    print("wrote", path)


def score_png(analysis, path):
    W, H = 900, 420
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    title = ImageFont.truetype(SANS_B, 26)
    lab = ImageFont.truetype(SANS, 17)
    num = ImageFont.truetype(SANS_B, 20)
    d.text((36, 24), f"LongTail DD — BONK verdict: {analysis['verdict']}  {analysis['total']}/100",
           font=title, fill=(22, 101, 52))
    y = 96
    colors = {"liquidity": (22, 163, 74), "concentration": (245, 158, 11),
              "security": (22, 163, 74), "momentum": (37, 99, 235)}
    for key, p in analysis["pillars"].items():
        d.text((36, y), key.capitalize(), font=lab, fill=(30, 41, 59))
        d.rectangle([220, y + 4, 220 + 480, y + 22], outline=(203, 213, 225))
        w = int(480 * p["points"] / 25)
        d.rectangle([220, y + 4, 220 + w, y + 22], fill=colors[key])
        d.text((716, y), f"{p['points']}/25", font=num, fill=(30, 41, 59))
        d.text((36, y + 28), p["why"][:95], font=ImageFont.truetype(SANS, 13), fill=(100, 116, 139))
        y += 72
    d.text((36, H - 36), "Every figure is cited to its CoinGecko / Solana source in the memo.",
           font=ImageFont.truetype(SANS, 13), fill=(100, 116, 139))
    img.save(path)
    print("wrote", path)


def main():
    SHOTS.mkdir(exist_ok=True)
    # 1. Live terminal run.
    run = subprocess.run([sys.executable, "-m", "dd_agent", "BONK"],
                         cwd=ROOT, capture_output=True, text=True, timeout=300)
    out_lines = (run.stdout or "").splitlines()
    term_png(["$ python -m dd_agent BONK", ""] + out_lines[:38],
             SHOTS / "01-cli-run.png")
    # 2. Memo text (first 45 lines of the real memo file).
    memo = (ROOT / "examples" / "memo-BONK.md").read_text(encoding="utf-8").splitlines()
    term_png(memo[:42], SHOTS / "02-memo.png")
    # 3. Score graphic from the real analysis.
    js = subprocess.run([sys.executable, "-m", "dd_agent", "BONK", "--json"],
                        cwd=ROOT, capture_output=True, text=True, timeout=300)
    analysis = json.loads(js.stdout)["analysis"]
    score_png(analysis, SHOTS / "03-scores.png")


if __name__ == "__main__":
    main()
