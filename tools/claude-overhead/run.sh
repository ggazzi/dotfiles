#!/usr/bin/env bash
# run.sh --settings FILE --name NAME [--prompt FILE] [--wait SECS] [--idle SECS] [--cwd DIR] [-- claude args...]
#
# One measured interactive session through the logging proxy. Logs land in
# $SCRATCH/runs/NAME/ (proxy logs + tty.log); analyze them with analyze.py.
# SCRATCH defaults to <Main checkout>/.scratch/plugin-eval, which must hold the
# patched proxy at proxy/proxy.mjs (see README.md next to this script).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
scratch=${SCRATCH:-$(git -C "$here" worktree list --porcelain | sed -n '1s/^worktree //p')/.scratch/plugin-eval}
settings='' name='' prompt=- wait=30 idle=30 cwd=$PWD
while [ $# -gt 0 ]; do
  case $1 in
    --settings) settings=$2; shift 2 ;;
    --name) name=$2; shift 2 ;;
    --prompt) prompt=$(realpath "$2"); shift 2 ;;
    --wait) wait=$2; shift 2 ;;
    --idle) idle=$2; shift 2 ;;
    --cwd) cwd=$2; shift 2 ;;
    --) shift; break ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done
[ -n "$settings" ] && [ -n "$name" ] || { sed -n '2p' "$0" >&2; exit 2; }
settings=$(realpath "$settings")   # a relative --settings path silently fails
out=$scratch/runs/$name
[ ! -e "$out" ] || { echo "$out exists; pick another --name" >&2; exit 1; }
mkdir -p "$out"
port=${PORT:-$((8800 + RANDOM % 1000))}
LOG_DIR=$out PORT=$port node "$scratch/proxy/proxy.mjs" >"$out/proxy.out" 2>&1 &
proxy=$!
trap 'kill $proxy 2>/dev/null' EXIT
sleep 1
expect "$here/session.exp" "$cwd" "$out/tty.log" "$port" "$prompt" "$wait" "$idle" --settings "$settings" "$@"
echo "$out"
