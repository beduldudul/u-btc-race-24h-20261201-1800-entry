# Honest Mirror 24h

![make.fun](https://img.shields.io/badge/make.fun-bounty-blue)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

A slow trend-following bot that trades Coinbase Wrapped BTC (cbBTC) against
USDC minute by minute, entered in the make.fun bounty
[btc-race-24h-20261201-1800](https://make.fun/bounty/btc-race-24h-20261201-1800)
("Race a BTC trading bot live for 24 hours", $100 over the top 50).

## Strategy

The 1-minute cbBTC tape is mostly chop — 1-minute returns average about
7 bps of noise — so fast signals whipsaw and pay the ~26 bps round-trip
cost over and over. This bot only trades the slow, multi-hour moves:

- **Entry** (flat only): buy with all cash when either trigger fires —
  a Donchian breakout (latest close clears the highest close of the
  previous 120 bars by at least 15 bps), or slow momentum (the trailing
  240-bar return reaches +80 bps or more).
- **Exit** (holding only): sell everything when the trailing 240-bar
  return falls to -20 bps or below.

On the kit dev window this makes a single round trip — buying the early
recovery and selling near the end of the day's up move — for a solidly
positive net PnL with about 1% maximum drawdown.

## Files

- `main.py` — the bot (Python 3.13, standard library only).
- `vendor/makefun_bars.py` — a byte-for-byte copy of the kit's Python SDK
  shim for the `agent-fun/bars-replay/v1` protocol.

## Run locally

```sh
node <kit>/cli/makefun.mjs grade-local --kit <kit> --bot . --driver docker --worktree
```

## Determinism

Integer math only. No randomness, no wall clock, no environment reads, no
files outside the repository. Two runs on the same data produce identical
orders.
