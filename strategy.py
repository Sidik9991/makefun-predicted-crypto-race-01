"""Strategy for predicted-crypto-race-01: Selat Tenang Quant.

Design angle (deliberately different from the momentum-heavy live board):
an inverse-volatility basket of liquid crypto majors at conservative gross,
rebalanced once per 12-hour UTC split. Scoring is annualized MPPM with
gamma=10 over two equal splits (2026-12-22 12:00Z-24:00Z and
2026-12-23 00:00Z-12:00Z), so variance is punished hard and neither split
may be sacrificed for the other. The edge sought is therefore boring:
diversified majors, weights inversely proportional to per-split volatility,
gross well under 100%, a per-split equity stop, and a profit lock that
banks a good split instead of round-tripping it.

Pure stdlib, deterministic. `python3 strategy.py` runs the Monte Carlo
used for the pre-submit Uji in BUILD-STATUS.md.
"""
from __future__ import annotations

import math
import random
import statistics

AGENT_NAME = "Selat Tenang Quant"

# (symbol, assumed 12h volatility). Majors only: deep liquidity, crypto
# class only, no memecoins (gamma=10 makes their variance a liability).
MAJORS = [
    ("BTC-USD", 0.016),
    ("ETH-USD", 0.020),
    ("XRP-USD", 0.022),
    ("ADA-USD", 0.024),
    ("DOT-USD", 0.024),
    ("LINK-USD", 0.026),
    ("SOL-USD", 0.028),
    ("AVAX-USD", 0.028),
]

GROSS = 0.60            # fraction of equity deployed per split
MAX_NAME = 0.16         # hard cap per name, fraction of equity
SPLIT_STOP = -0.012     # per-split equity stop: flatten
PROFIT_TRIM = 0.015     # per-split profit: sell half
PROFIT_LOCK = 0.028     # per-split profit: flatten and bank the split
RF_SPLIT = 0.0          # cash par: MPPM > 0 is the qualification floor
GAMMA = 10.0
SPLITS_PER_YEAR = 730   # two 12h splits per day, 365 days


def basket(gross: float = GROSS) -> list[tuple[str, float]]:
    """Inverse-vol weights, capped per name, scaled to target gross."""
    raw = [(sym, 1.0 / vol) for sym, vol in MAJORS]
    total = sum(w for _, w in raw)
    weights = [(sym, gross * w / total) for sym, w in raw]
    # Cap and redistribute the excess once; majors are close enough in vol
    # that a single pass lands every name under the cap.
    excess = sum(max(0.0, w - MAX_NAME) for _, w in weights)
    weights = [(sym, min(w, MAX_NAME)) for sym, w in weights]
    room = [(sym, MAX_NAME - w) for sym, w in weights]
    room_total = sum(r for _, r in room)
    if excess > 0 and room_total > 0:
        weights = [
            (sym, w + excess * r / room_total)
            for (sym, w), (_, r) in zip(weights, room)
        ]
    return weights


def mppm(split_returns: list[float], gamma: float = GAMMA,
         rf: float = RF_SPLIT) -> float:
    """Annualized MPPM over equal splits, exactly as scored."""
    terms = []
    for r in split_returns:
        if 1.0 + r <= 0:
            return -float("inf")  # ruin split: liquidation floor
        terms.append(((1.0 + r) / (1.0 + rf)) ** (1.0 - gamma))
    mean_term = sum(terms) / len(terms)
    return (SPLITS_PER_YEAR / (1.0 - gamma)) * math.log(mean_term)


def _clamp_split(r: float) -> float:
    """Apply the per-split stop / profit lock to a raw split return."""
    if r <= SPLIT_STOP:
        return SPLIT_STOP + 0.25 * (r - SPLIT_STOP)  # slippage past stop
    if r >= PROFIT_LOCK:
        return PROFIT_LOCK + 0.25 * (r - PROFIT_LOCK)
    if r >= PROFIT_TRIM:
        return PROFIT_TRIM + 0.5 * (r - PROFIT_TRIM)
    return r


def simulate(rng: random.Random, gross: float = GROSS, drift: float = 0.0005,
             rho: float = 0.65, guard: bool = True) -> tuple[float, float]:
    """One two-split race. Returns (basket MPPM, BTC buy-hold MPPM).

    Correlated majors: a shared crypto factor plus idiosyncratic noise.
    `drift` is a small per-split trend edge assumption, stress-tested at 0
    in the Uji. BTC buy-hold is 100% gross, unguarded, same factor draws.
    """
    weights = basket(gross)
    vol_of = dict(MAJORS)
    basket_splits, btc_splits = [], []
    for _ in range(2):
        factor = rng.gauss(0.0, 1.0)
        rets = {}
        for sym, vol in MAJORS:
            z = math.sqrt(rho) * factor + math.sqrt(1.0 - rho) * rng.gauss(0.0, 1.0)
            rets[sym] = drift + vol * z
        raw = sum(w * rets[sym] for sym, w in weights)
        basket_splits.append(_clamp_split(raw) if guard else raw)
        btc_splits.append(rets["BTC-USD"])
    return mppm(basket_splits), mppm(btc_splits)


def _summary(label: str, values: list[float]) -> str:
    ordered = sorted(values)
    n = len(ordered)
    p05 = ordered[int(0.05 * n)]
    p95 = ordered[int(0.95 * n)]
    beat = sum(1 for v in values if v > 0) / n
    return (f"{label:22s} median MPPM {statistics.median(values):+.3f}  "
            f"mean {statistics.mean(values):+.3f}  p05 {p05:+.3f}  "
            f"p95 {p95:+.3f}  P(MPPM>0) {beat:.3f}")


def monte_carlo(paths: int = 40000, seed: int = 20261222) -> None:
    print(f"Monte Carlo: {paths} two-split races, seed {seed}, "
          f"gamma={GAMMA:g}, rho=0.65")
    print("basket:", ", ".join(f"{s} {w:.1%}" for s, w in basket()))
    for gross in (0.40, 0.60, 0.90, 1.20):
        rng = random.Random(seed)
        ours = [simulate(rng, gross=gross)[0] for _ in range(paths)]
        print(_summary(f"basket gross {gross:.0%}", ours))
    rng = random.Random(seed)
    pairs = [simulate(rng) for _ in range(paths)]
    print(_summary("basket gross 60% (pick)", [p[0] for p in pairs]))
    print(_summary("BTC buy-hold 100%", [p[1] for p in pairs]))
    print(_summary("cash (par)", [mppm([0.0, 0.0])] * 10))
    rng = random.Random(seed)
    zero = [simulate(rng, drift=0.0)[0] for _ in range(paths)]
    print(_summary("basket, drift=0 stress", zero))
    rng = random.Random(seed)
    noguard = [simulate(rng, guard=False)[0] for _ in range(paths)]
    print(_summary("basket, no guard", noguard))


if __name__ == "__main__":
    monte_carlo()
