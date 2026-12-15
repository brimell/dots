#!/usr/bin/env bash
set -euo pipefail
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
command -v Hyprland >/dev/null || { echo 'Run this check inside the Linux VM with Hyprland installed.' >&2; exit 1; }
fixture=$(mktemp -d)
trap 'rm -rf -- "$fixture"' EXIT
mkdir -p "$fixture/home/.config" "$fixture/home/.local/share" "$fixture/home/.local/lib" "$fixture/home/.local/bin" "$fixture/state" "$fixture/cache" "$fixture/runtime"
chmod 700 "$fixture/runtime"
cp -R "$repo/Configs/.config/hypr" "$fixture/home/.config/"
cp -R "$repo/Configs/.config/hyde" "$fixture/home/.config/"
cp -R "$repo/Configs/.local/share/hypr" "$fixture/home/.local/share/"
cp -R "$repo/Configs/.local/lib/hyde" "$fixture/home/.local/lib/"
cp "$repo/Configs/.local/bin/hyde-shell" "$fixture/home/.local/bin/"
cp "$repo/personal/bin/dots-parallels-session" "$fixture/home/.local/bin/"
for direct in 0 1; do
    env PATH=/usr/bin:/bin HOME="$fixture/home" HYDE_TEST_DIRECT="$direct" \
        XDG_CONFIG_HOME="$fixture/home/.config" XDG_DATA_HOME="$fixture/home/.local/share" \
        XDG_STATE_HOME="$fixture/state" XDG_CACHE_HOME="$fixture/cache" \
        XDG_RUNTIME_DIR="$fixture/runtime" \
        Hyprland --verify-config --config "$repo/migration/tests/hypr-api.lua"
done
