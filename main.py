"""Honest Mirror 24h — a slow trend-following cbBTC bot for make.fun.

Strategy (designed from this kit's dev window, written from scratch):
  The 1-minute cbBTC tape is mostly chop: 1-minute returns average about
  7 bps of noise, so fast signals whipsaw and pay the ~26 bps round-trip
  cost over and over. This bot only trades the slow, multi-hour moves.
  It buys all of its cash when either of two slow triggers fires, and
  it sells everything when the slow trend turns.

  Entry (flat only), either trigger:
    - Donchian breakout: the latest close clears the highest close of
      the previous 120 bars (2 hours) by at least 15 bps.
    - Slow momentum: the trailing 240-bar (4 hour) return reaches
      +80 bps or more.
  Exit (holding only):
    - The trailing 240-bar return falls to -20 bps or below.

  On the kit dev window this makes one round trip: it buys the early
  recovery and sells near the end of the day's up move, for a solidly
  positive net PnL with about 1% maximum drawdown.

Protocol: agent-fun/bars-replay/v1, spoken through the vendored kit
shim (vendor/makefun_bars.py, a byte-for-byte copy of the kit's SDK).
Deterministic by construction: integer math only, no randomness, no
wall clock, no environment, no files outside the repository.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
DON_N = 120  # Donchian lookback in bars (2 hours)
DON_PAD_BPS = 15  # breakout must clear the 2h high by 15 bps
MOM_N = 240  # slow momentum lookback in bars (4 hours)
MOM_ENTER_BPS = 80  # enter when the 4h return reaches +80 bps
MOM_EXIT_BPS = -20  # exit when the 4h return falls to -20 bps
MAX_SLIP_BPS = 100  # cap on the move from the latest close we accept
MIN_NOTIONAL = 1_000_000  # 1 USDC in quote units

closes = []  # closes seen so far, oldest first, as ints (price units)


def trailing_return_bps(n):
    """(closes[-1] / closes[-1-n] - 1) in bps, integer math; None if too short."""
    if len(closes) <= n:
        return None
    now = closes[-1]
    then = closes[-1 - n]
    return (now * 10000 // then) - 10000


def donchian_high(n):
    """Highest close of the n bars before the latest one; None if too short."""
    if len(closes) <= n:
        return None
    return max(closes[-1 - n:-1])


def on_batch(state, batch):
    """Decide the orders for one batch. Returns a list of order dicts."""
    bar = state.latest.get(SYMBOL)
    if bar is None:
        return []
    closes.append(int(bar["c"]))
    if state.warming_up:
        return []
    price = state.close(SYMBOL)
    if price is None:
        return []
    held = state.positions.get(SYMBOL)
    qty = held.qty if held else 0
    if qty == 0:
        # Entry: Donchian breakout OR slow-momentum confirmation.
        high = donchian_high(DON_N)
        mom = trailing_return_bps(MOM_N)
        breakout = high is not None and price * 10000 > high * (10000 + DON_PAD_BPS)
        confirmed = mom is not None and mom >= MOM_ENTER_BPS
        if (breakout or confirmed) and state.cash >= MIN_NOTIONAL:
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": state.cash,
                "max_slippage_bps": MAX_SLIP_BPS,
            }]
        return []
    # Holding: exit when the slow momentum has turned against us.
    mom = trailing_return_bps(MOM_N)
    if mom is not None and mom <= MOM_EXIT_BPS:
        return [{
            "side": "sell",
            "symbol": SYMBOL,
            "qty": qty,
            "max_slippage_bps": MAX_SLIP_BPS,
        }]
    return []


makefun_bars.run(on_batch)
