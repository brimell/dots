#!/usr/bin/env bash
# Run from a TTY before installation. Backup stays outside the public checkout.
set -euo pipefail
backup_root=${XDG_STATE_HOME:-$HOME/.local/state}/dots/full-backups
umask 077
mkdir -p "$backup_root"
archive="$backup_root/$(date +%Y%m%d-%H%M%S).tar.gz"
paths=()
for path in .config .local/bin .local/share/hyde .local/share/hypr .local/share/waybar .local/state/hyde; do
 [[ ! -e $HOME/$path ]] || paths+=("$path")
done
tar -czf "$archive" -C "$HOME" "${paths[@]}"
printf '%s\n' "$archive"
