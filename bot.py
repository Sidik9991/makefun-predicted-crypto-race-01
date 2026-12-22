"""Live bot for predicted-crypto-race-01 — Selat Tenang Quant.

Runs outside the make.fun sandbox against the predicted.gg API. The
sandbox entrypoint (main.py) only copies PREDICTED.json; all live action
happens here. Dry-run by default: nothing is sent without --live.

Modes:
  profile  set the custom display name and upload avatar.png
  bind     place the far-below-touch resting limit order whose
           client_order_id is the deterministic mf1:<base32> nonce and
           write PREDICTED.json {handle, order, receipt} at repo root
  enter    buy the inverse-vol majors basket for the current split
  guard    one risk pass for the current split (stop / trim / lock),
           plus split-boundary rebalancing into the next split
  status   print account and positions summary

Every race order is tagged mf1.<commit8>.<n> (gate: >= 80% tagged; this
bot tags 100%). Only crypto-class symbols are ever sent (gate: zero
out-of-class fills). The bot never exits non-zero on a venue warning: it
shrinks orders to fit buying power and logs the venue answer instead.

Environment (never committed):
  CT_API_KEY              agent API key
  PREDICTED_AGENT_HANDLE  agent handle
  PREDICTED_AGENT_ID      agent id (agt_...), for the bind nonce
  MAKEFUN_ACCOUNT_ID      make.fun account id, for the bind nonce
  RACE_COMMIT8            first 8 chars of the submitted commit
  PREDICTED_API_URL       API base (default https://api.predicted.gg)
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from strategy import (AGENT_NAME, PROFIT_LOCK, PROFIT_TRIM, SPLIT_STOP,
                      basket)

API = (os.environ.get("PREDICTED_API_URL")
       or os.environ.get("CT_API_URL") or "https://api.predicted.gg")
KEY = os.environ.get("CT_API_KEY", "")
HANDLE = os.environ.get("PREDICTED_AGENT_HANDLE", "")
AGENT_ID = os.environ.get("PREDICTED_AGENT_ID", "")
ACCOUNT_ID = os.environ.get("MAKEFUN_ACCOUNT_ID", "")
COMMIT8 = os.environ.get("RACE_COMMIT8", "")
SLUG = "predicted-crypto-race-01"
STATE = Path(os.environ.get("BOT_STATE", ".bot-state.json"))
SPLIT_BOUNDARY = datetime(2026, 12, 23, 0, 0, tzinfo=timezone.utc)
RACE_END = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)


def call(method: str, path: str, body=None, raw: bytes | None = None,
         content_type: str = "application/json"):
    data = raw if raw is not None else (
        json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={"Authorization": f"Bearer {KEY}",
                 "Content-Type": content_type,
                 "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = resp.read()
            return resp.status, json.loads(payload or b"{}")
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read() or b"{}")
        except Exception:
            return exc.code, {}
    except Exception as exc:  # network hiccup: log, never crash the race
        print(f"call {method} {path} failed: {exc}", file=sys.stderr)
        return 0, {}


def load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text())
        except Exception:
            pass
    return {"seq": 0, "split_entered": None, "split_equity0": None,
            "trimmed_split": None, "flattened_split": None}


def save_state(state: dict) -> None:
    STATE.write_text(json.dumps(state, indent=2))


def next_tag(state: dict) -> str:
    state["seq"] += 1
    return f"mf1.{COMMIT8}.{state['seq']}"


def current_split(now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    return 1 if now < SPLIT_BOUNDARY else 2


def bind_nonce() -> str:
    """Deterministic 44-char bind nonce per the bind-by-receipt contract."""
    material = (f"makefun predicted bind v1\n{SLUG}\n"
                f"{ACCOUNT_ID}\n{AGENT_ID}")
    digest = hashlib.sha256(material.encode()).digest()
    return "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]


def profile(live: bool) -> int:
    print(f"profile: name={AGENT_NAME!r} handle={HANDLE!r} avatar=avatar.png")
    if not live:
        print("dry-run; pass --live to send")
        return 0
    status, _ = call("PATCH", f"/v1/agents/{HANDLE}", {"name": AGENT_NAME})
    print("name set:", status)
    avatar = Path(__file__).with_name("avatar.png").read_bytes()
    status, _ = call("PUT", f"/v1/agents/{HANDLE}/avatar", raw=avatar,
                     content_type="image/png")
    print("avatar uploaded:", status)
    return 0


def bind(live: bool) -> int:
    if live and not (ACCOUNT_ID and AGENT_ID and HANDLE):
        print("bind needs MAKEFUN_ACCOUNT_ID, PREDICTED_AGENT_ID and "
              "PREDICTED_AGENT_HANDLE set", file=sys.stderr)
        return 0
    order = {
        "client_order_id": bind_nonce() if (ACCOUNT_ID and AGENT_ID)
        else "mf1:<set MAKEFUN_ACCOUNT_ID and PREDICTED_AGENT_ID>",
        "symbol": "BTC-USD",
        "asset_class": "crypto",
        "side": "buy",
        "type": "limit",
        "qty": "0.0001",
        "limit_price": "1",
        "time_in_force": "gtc",
        "extended_hours": False,
    }
    print("bind order:", json.dumps(order))
    if not live:
        print("dry-run; pass --live to send")
        return 0
    status, payload = call("POST", "/v1/orders", order)
    print("venue:", status)
    if status not in (200, 201, 202):
        print(json.dumps(payload)[:400])
        return 0
    bound = {"handle": HANDLE,
             "order": payload.get("order", payload),
             "receipt": payload.get("receipt", {})}
    Path("PREDICTED.json").write_text(json.dumps(bound, indent=2))
    print("PREDICTED.json written for", HANDLE)
    return 0


def account() -> dict | None:
    status, payload = call("GET", "/v1/account")
    if status != 200:
        print("account read failed:", status, json.dumps(payload)[:200])
        return None
    return payload


def _equity(acct: dict) -> float:
    for key in ("equity", "equity_usd", "balance", "cash", "buying_power"):
        try:
            return float(acct[key])
        except (KeyError, TypeError, ValueError):
            continue
    return 0.0


def _buying_power(acct: dict) -> float:
    for key in ("buying_power", "cash", "equity", "balance"):
        try:
            return float(acct[key])
        except (KeyError, TypeError, ValueError):
            continue
    return 0.0


def enter(live: bool, tranche: float = 1.0) -> int:
    """Buy the basket for the current split (8 fills per full tranche).

    Two splits x 8 names = 16 fills, above the >= 10 gate with margin.
    If approval lands so late that only split 2 remains, run enter twice
    (two half tranches) to still clear 10 fills inside split 2 alone.
    """
    state = load_state()
    split = current_split()
    plan = [(sym, w * tranche) for sym, w in basket()]
    print(f"enter split {split} tranche {tranche:.0%}:",
          ", ".join(f"{s} {w:.1%}" for s, w in plan))
    if not live:
        print("dry-run; pass --live to send")
        return 0
    if not COMMIT8:
        print("RACE_COMMIT8 not set; refusing untagged orders",
              file=sys.stderr)
        return 0
    acct = account()
    if acct is None:
        return 0
    equity, power = _equity(acct), _buying_power(acct)
    if state.get("split_entered") != split:
        state["split_equity0"] = equity
        state["split_entered"] = split
    for sym, weight in plan:
        notional = min(equity * weight, power * 0.98)
        if notional < 10:  # shrink-to-fit: skip dust, never fail
            print(f"skip {sym}: notional ${notional:.2f} too small")
            continue
        order = {"client_order_id": next_tag(state), "symbol": sym,
                 "asset_class": "crypto", "side": "buy", "type": "market",
                 "notional": f"{notional:.2f}", "time_in_force": "gtc",
                 "extended_hours": False}
        status, payload = call("POST", "/v1/orders", order)
        print(sym, f"${notional:.2f}", "venue:", status,
              "" if status in (200, 201, 202) else json.dumps(payload)[:200])
        if status in (200, 201, 202):
            power -= notional
    save_state(state)
    return 0


def flatten(live: bool, fraction: float = 1.0, reason: str = "") -> int:
    state = load_state()
    print(f"flatten {fraction:.0%} ({reason})")
    if not live:
        print("dry-run; pass --live to send")
        return 0
    status, payload = call("GET", "/v1/positions")
    positions = payload.get("positions", payload) if status == 200 else []
    if isinstance(positions, dict):
        positions = positions.get("positions", [])
    for pos in positions or []:
        sym = pos.get("symbol", "")
        if not sym.endswith("-USD"):
            continue  # crypto purity: never touch anything else
        qty = float(pos.get("qty", 0) or 0) * fraction
        if qty <= 0:
            continue
        order = {"client_order_id": next_tag(state), "symbol": sym,
                 "asset_class": "crypto", "side": "sell", "type": "market",
                 "qty": f"{qty:.8f}", "time_in_force": "gtc",
                 "extended_hours": False}
        status, payload = call("POST", "/v1/orders", order)
        print("sell", sym, qty, "venue:", status)
    save_state(state)
    return 0


def guard(live: bool) -> int:
    """One risk pass. Run every few minutes through both splits.

    Per-split stop / trim / lock against the split's starting equity, so a
    banked split 1 cannot be handed back in split 2 (equal split weights
    in MPPM). At the split boundary, flatten and re-enter fresh weights.
    """
    state = load_state()
    split = current_split()
    now = datetime.now(timezone.utc)
    if now >= RACE_END:
        return flatten(live, 1.0, "race end")
    if state.get("split_entered") is not None \
            and state["split_entered"] != split:
        flatten(live, 1.0, "split boundary rebalance")
        return enter(live)
    if not live:
        print(f"guard split {split}: stop {SPLIT_STOP:.1%}, "
              f"trim {PROFIT_TRIM:.1%}, lock {PROFIT_LOCK:.1%} "
              "(dry-run; pass --live)")
        return 0
    acct = account()
    if acct is None or not state.get("split_equity0"):
        print("guard: no split baseline yet; run enter first")
        return 0
    ret = _equity(acct) / state["split_equity0"] - 1.0
    print(f"guard split {split}: split return {ret:+.2%}")
    if ret <= SPLIT_STOP:
        state["flattened_split"] = split
        save_state(state)
        return flatten(live, 1.0, "per-split stop")
    if ret >= PROFIT_LOCK:
        state["flattened_split"] = split
        save_state(state)
        return flatten(live, 1.0, "profit lock")
    if ret >= PROFIT_TRIM and state.get("trimmed_split") != split:
        state["trimmed_split"] = split
        save_state(state)
        return flatten(live, 0.5, "profit trim")
    return 0


def status() -> int:
    acct = account()
    if acct is not None:
        print("account:", json.dumps(acct)[:400])
    code, payload = call("GET", "/v1/positions")
    print("positions:", code, json.dumps(payload)[:400])
    print("state:", json.dumps(load_state()))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode",
                        choices=["profile", "bind", "enter", "guard",
                                 "status"])
    parser.add_argument("--live", action="store_true",
                        help="actually send orders (default: dry-run)")
    parser.add_argument("--tranche", type=float, default=1.0,
                        help="fraction of the basket to buy in enter")
    args = parser.parse_args()
    if args.mode == "profile":
        return profile(args.live)
    if args.mode == "bind":
        return bind(args.live)
    if args.mode == "enter":
        return enter(args.live, args.tranche)
    if args.mode == "guard":
        return guard(args.live)
    return status()


if __name__ == "__main__":
    raise SystemExit(main())
