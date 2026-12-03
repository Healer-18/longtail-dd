# GitHub 推送步骤（交给主线程执行）

> 仓库用已有账号 **Healer-18**（邮箱 y371744503@gmail.com），不要新建账号。
> 以下步骤假设主线程的浏览器/终端已登录该 GitHub 账号。
> 如推送需要密码/Token，用 Secure Vault 里已保存的登录，不要把密码写进文件。

## 1. 在 GitHub 上新建公开仓库

- 打开 https://github.com/new
- Repository name: `longtail-dd`
- Description: `LongTail DD — Token due-diligence agent: CoinGecko API + Solana. Every number traceable. (CoinGecko Long Tail hackathon, AI Agents track)`
- Public
- **不要**勾选 Add README / .gitignore / license（本地已有）
- Create repository

## 2. 本地推送

```bash
cd ~/workspace/contests/other/coingecko-longtail
git init
git add -A
git commit -m "LongTail DD: token due-diligence agent (CoinGecko API + Solana)

- CLI agent: ticker or Solana mint -> cited due-diligence memo
- CoinGecko classic + onchain endpoints, key-aware graceful degradation
- Solana RPC verification: mint/freeze authority, supply, largest accounts
- Deterministic 4-pillar scoring, Markdown + HTML memo output
- Live-verified: BONK memo 2026-12-03 (no API key)"
git branch -M main
git remote add origin https://github.com/Healer-18/longtail-dd.git
git push -u origin main
```

## 3. 检查清单（推送后）

- [ ] 仓库是 Public，README 正常渲染，3 张截图可见
- [ ] 没有泄露任何 API key（`.env` 不在仓库里；`.gitignore` 已排除）
- [ ] `examples/memo-BONK.md` 在仓库里
- [ ] 演示视频链接已填进 README（录完后）
- [ ] 把仓库链接填进 Superteam 投稿表单（截止 12-15 23:59 UTC）

## 4. 投稿表单（Superteam Earn）

- 投稿页：https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
- 提交内容：仓库链接 + 演示视频链接（≤3 分钟，公开可看）+ README
- 截止：**2026-12-15 23:59 UTC**（北京时间 12-16 07:59）
- 公布：2026-12-22
- 注意：获奖须过 Superteam KYC，报名时再确认中国领奖资格。
