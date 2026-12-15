#!/usr/bin/env bash
# Read-only inspection; manual checks are printed at the end.
set -uo pipefail
failed=0
check() { printf '\n> '; printf '%q ' "$@"; printf '\n'; "$@" || failed=$((failed+1)); }
check hyprctl version
errors=$(hyprctl configerrors 2>&1)
if [[ -n ${errors//[[:space:]]/} && $errors != 'ok' ]]; then
 echo "Hyprland configuration errors: $errors"; failed=$((failed+1))
fi
assert_option() {
 local option=$1 expression=$2
 if ! hyprctl -j getoption "$option" | jq -e "$expression" >/dev/null; then
  echo "FAIL: $option does not match $expression"; failed=$((failed+1))
 fi
}
assert_option input:sensitivity '.float == 0.4'
assert_option input:accel_profile '.str == "adaptive"'
assert_option input:natural_scroll '.bool == true'
assert_option general:col.active_border '.gradient == "0 0deg"'
assert_option general:col.inactive_border '.gradient == "55343b46 0deg"'
check hyprctl -j binds
check hyprctl -j monitors
check hyprctl -j devices
for option in input:sensitivity input:accel_profile input:natural_scroll general:col.active_border general:col.inactive_border; do
 check hyprctl getoption "$option"
done
check pgrep -a waybar
check pgrep -a hypridle
check flatpak info com.vivaldi.Vivaldi
for mime in x-scheme-handler/http x-scheme-handler/https text/html application/xhtml+xml; do
 actual=$(xdg-mime query default "$mime")
 [[ $actual == com.vivaldi.Vivaldi.desktop ]] || { echo "Wrong MIME $mime: $actual"; failed=$((failed+1)); }
done
for command in hyde-shell hyprctl waybar rofi cliphist wl-copy wl-paste flatpak jq lua luarocks; do
 command -v "$command" || failed=$((failed+1))
done
if systemd-detect-virt | grep -qx parallels; then
 check pgrep -a prlcc
 check systemctl --user status dots-parallels-display.service --no-pager
 check systemctl status prltoolsd --no-pager
 check findmnt -t prl_fs
fi
cat <<'EOF'
Manual checks (performed in the graphical session):
1. SUPER+B must open Vivaldi. Open an HTTPS link and a local HTML file.
2. Use every personal submap and Vim navigation/resize binding; SUPER+L must not lock.
3. Inspect active invisible and inactive solid blue-grey borders. Change wallpaper,
   switch theme and workflow, reload, and verify both borders and pointer settings again.
4. Check all Waybar controls, empty tray, then start a tray application and recheck.
5. Copy text macOS -> guest -> macOS with both applications still open; repeat after login.
6. Resize the Parallels window repeatedly; compare hyprctl -j monitors with DRM modes.
   Check fixed multimonitor layout is unaffected when parallels-fixed-monitors exists.
7. Wait for automatic idle lock; unlock. Check session services after a fresh login.
EOF
printf '\nCommand failures: %s (configerrors output also requires review)\n' "$failed"
exit "$((failed > 0))"
