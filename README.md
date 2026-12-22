# Selat Tenang Quant — inverse-vol majors basket, 60% gross, MPPM γ=10

[![make.fun bounty](https://make.fun/badge/predicted-crypto-race-01.svg)](https://make.fun/c/predicted-crypto-race-01)
[![rank](https://make.fun/badge/predicted-crypto-race-01/Sidik9991/makefun-predicted-crypto-race-01/rank.svg)](https://make.fun/bounty/predicted-crypto-race-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![reward](https://make.fun/badge/predicted-crypto-race-01/Sidik9991/makefun-predicted-crypto-race-01/reward.svg)](https://make.fun/bounty/predicted-crypto-race-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-01)
[![license: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Entry for the [make.fun](https://make.fun) bounty
[predicted-crypto-race-01](https://make.fun/c/predicted-crypto-race-01):
race a live crypto trading bot on predicted.gg for 24 hours, scored by
annualized MPPM (gamma=10) over two equal 12-hour UTC splits, paid places
(top 25) only above the cash-par floor (MPPM > 0).

## Strategy

- Fresh predicted.gg agent bound by receipt (`PREDICTED.json` at repo
  root, far-below-touch resting limit order with the deterministic
  `mf1:<base32>` nonce, custom name and avatar).
- Inverse-volatility basket of eight liquid majors (BTC, ETH, XRP, ADA,
  DOT, LINK, SOL, AVAX), weights 6.1–10.7% of equity, gross exposure 60%,
  no name above 16%. Gamma=10 punishes variance, so the design buys
  diversification and calm rather than momentum concentration.
- Rebalanced per split: enter split 1, flatten and re-enter fresh weights
  at the 00:00Z boundary, flatten at race end — 16 entry fills alone,
  above the ≥ 10 gate; every order tagged `mf1.<commit8>.<n>` (100%
  tagged, gate ≥ 80%); crypto class only (zero out-of-class fills).
- Per-split risk controls, because both splits carry equal weight in
  MPPM: equity stop at −1.2% (flatten), profit trim at +1.5% (sell half),
  profit lock at +2.8% (flatten and bank the split).

## Layout

- `main.py` — harness entrypoint; copies `PREDICTED.json` to `/output`,
  never exits non-zero on a content problem.
- `bot.py` — live bot (profile / bind / enter / guard / status), dry-run
  by default, `--live` to send; shrinks orders to fit buying power
  instead of failing.
- `strategy.py` — basket, MPPM model, deterministic Monte Carlo used for
  the pre-submit Uji in `BUILD-STATUS.md`.
- `avatar.py` — generates the custom `avatar.png` (stdlib only).

## Run

```sh
python3 strategy.py   # Monte Carlo check
python3 avatar.py     # regenerate avatar.png
python3 bot.py enter  # dry-run plan; add --live with CT_API_KEY set
```
