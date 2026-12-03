# 免费 Analyst API Key 申领指南（交给主线程填写）

> ⚠️ 需要邮箱验证，所以这一步由主线程（老大）操作，不要让子代理代填。

## 官方申领入口

- 官方页：https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
- 申领表：官方页上的 **"access form"** 链接（tally.so 表单）
- **截止：2026-12-12 23:59 UTC**（北京时间 12-13 07:59）
- Key 有效期至 **2026-12-31**；权益：Analyst 计划（500k calls、500 RPM），
  解锁 onchain megafilter、top_holders 等专属端点

## 填写内容（按表单实际字段为准）

| 字段 | 填什么 |
|---|---|
| 姓名 | Yang Zihan（杨子寒） |
| 邮箱 | y371744503@gmail.com |
| 项目名 | LongTail DD — Token Due-Diligence Agent |
| 赛道 | AI Agents |
| GitHub 仓库 | https://github.com/Healer-18/longtail-dd（推送后确认链接有效） |
| 用途简述 | 用 CoinGecko API + Solana 做代币尽调 Agent：价格历史、流动性、持币集中度、安全标识、同类对比，输出可溯源备忘录 |

## 拿到 key 之后

1. 邮箱会收到 key（发件方 CoinGecko），有效期至 12-31。
2. 本地验证：
   ```bash
   cd ~/workspace/contests/other/coingecko-longtail
   cp .env.example .env   # 把 key 填进 COINGECKO_API_KEY
   python -m dd_agent BONK --out examples/memo-BONK-key.md --html
   ```
3. 有 key 的版本 memo 里应出现：Top DEX pools 表、Top-10 holders 百分比、
   GT security score；Notes 里不再有 401 报错。
4. 把有 key 的 memo 截图替换 README 里的截图（`python3 tools/make_screenshots.py`），
   再录演示视频。

## 备选（不用等表单）

- 免费 Demo key：https://www.coingecko.com/en/api 注册即得，
  也能解锁大部分 onchain 端点（top_holders 需要 Analyst+，Demo 可能没有）。
- 没有 key 也能参赛：public 端点 + Solana RPC 的 memo 已跑通，
  只是 onchain 章节会标注 unavailable。
