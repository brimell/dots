#!/usr/bin/env bash
# Compatibility entry point for the single upstream update implementation.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd)
exec bash "$root/Scripts/personal/update.sh" "$@"
