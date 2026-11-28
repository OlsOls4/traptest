#!/usr/bin/env bash
# TrapTest one-command stranger entry point: venv + install -> tests
# -> live miner discovery -> dry-run (spends $0, writes nothing) ->
# serve the leaderboard locally (optional).
#
# Usage:  ./scripts/replay.sh
#   or:   TRAPTEST_BURNER_ADDRESS=0x... ./scripts/replay.sh
#         (prints mint instructions for that burner address)
#   or:   ./scripts/replay.sh --serve
#         (also serves docs/leaderboard at http://localhost:8123/;
#         without --serve the script exits after the dry-run, because
#         `python3 -m http.server` blocks until Ctrl-C and a scripted
#         replay could otherwise never exit cleanly)
#
# The dry-run uses your real burner key when .burner3.key exists
# (TRAPTEST_KEY overrides the path). On a fresh clone with no key
# yet, it uses a temporary throwaway key (generated in /tmp, deleted
# afterwards, never funded) purely so the dry-run can validate the
# full path — and then prints the copy-paste mint instructions so
# you can fund a real burner. Nothing here buys anything, writes a
# results file, or touches a private key.
set -euo pipefail
cd "$(dirname "$0")/.."

SERVE=0
if [ "${1:-}" = "--serve" ]; then
  SERVE=1
fi

# Step 0: environment bootstrap. A fresh clone's system python has
# no eth-account (and no pytest), so step 1 used to fail outright.
# Create the venv here and install requirements into it; every
# command below runs under .venv/bin/python.
if [ ! -x .venv/bin/python ] || ! .venv/bin/python -c "import eth_account" 2>/dev/null; then
  echo "== 0/4 environment (creating .venv, installing requirements) =="
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi
PY=.venv/bin/python

echo "== 1/4 tests =="
$PY -m unittest discover -s tests

echo "== 2/4 live miners (free discovery, no purchase) =="
$PY -m traptest.run --list-miners

echo "== 3/4 dry-run (24 traps x 2 providers, \$0 spent) =="
KEY="${TRAPTEST_KEY:-.burner3.key}"
TMP_KEY=""
if [ -f "$KEY" ]; then
  DRY_KEY="$KEY"
  echo "using burner key file: $KEY"
else
  # Throwaway key for validation only: fresh, unfunded, deleted below.
  TMP_KEY="$(mktemp /tmp/traptest-dry-run-key-XXXXXX)"
  $PY - "$TMP_KEY" <<'PY'
import sys
from eth_account import Account
path = sys.argv[1]
acct = Account.create()
with open(path, "w") as f:
    f.write("0x" + acct.key.hex())
print("no burner key file found: dry-run uses a temporary throwaway key")
print(f"temporary dry-run payer (unfunded, deleted after this run): {acct.address}")
PY
  DRY_KEY="$TMP_KEY"
fi
OUT="$(mktemp -u /tmp/traptest-dry-run-XXXXXX.json)"
$PY -m traptest.run --traps traps-frozen-2026-11-09.json \
  --providers 9002,8453 --key "$DRY_KEY" \
  --out "$OUT" --dry-run --payment escrow
if [ -n "$TMP_KEY" ]; then
  rm -f "$TMP_KEY"
  echo
  echo "== mint instructions (no funded burner yet) =="
  $PY scripts/fund_burner.py ${TRAPTEST_BURNER_ADDRESS:+--address "$TRAPTEST_BURNER_ADDRESS"}
  echo "Save your burner key (hex, 0x-prefixed, mode 600) to .burner3.key,"
  echo "fund it with the mint above, then re-run ./scripts/replay.sh."
fi

if [ "$SERVE" = "1" ]; then
  echo
  echo "== 4/4 leaderboard (local) =="
  echo "Serving docs/leaderboard at http://localhost:8123/ (Ctrl-C to stop)"
  $PY -m http.server 8123 --directory docs/leaderboard
else
  echo
  echo "== 4/4 leaderboard skipped (pass --serve to serve it) =="
  echo "Replay OK: tests green, miners listed, dry-run spent \$0."
  echo "Serve the leaderboard with: $PY -m http.server 8123 --directory docs/leaderboard"
fi
