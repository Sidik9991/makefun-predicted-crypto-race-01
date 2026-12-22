"""Sandbox entrypoint for predicted-crypto-race-01 (Python 3.13, stdlib).

The make.fun harness runs this with no network and no secrets; its only
job is to copy the bind receipt PREDICTED.json from the repository root
(/bot) to /output/PREDICTED.json. Live trading runs outside the sandbox
via bot.py. This entrypoint never exits non-zero on a content problem:
a missing or malformed receipt is reported and a placeholder-shaped file
is written instead, so the harness always receives valid JSON.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path


def main() -> int:
    bot_dir = Path(os.environ.get("MAKEFUN_BOT_DIR", "/bot"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"output dir unavailable: {exc}", file=sys.stderr)
        return 0
    src = bot_dir / "PREDICTED.json"
    dst = output_dir / "PREDICTED.json"
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "handle" not in data:
            raise ValueError("PREDICTED.json missing handle")
        shutil.copyfile(src, dst)
    except Exception as exc:  # shrink-to-fit, never fail the harness
        print(f"PREDICTED.json not copied cleanly ({exc}); "
              "writing placeholder", file=sys.stderr)
        try:
            dst.write_text(json.dumps({"handle": "", "order": {},
                                       "receipt": {}}), encoding="utf-8")
        except OSError as write_exc:
            print(f"placeholder write failed: {write_exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
