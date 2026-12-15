#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/../.." && pwd)
if [[ ${1:-} == --overlay || ${1:-} == --full ]]; then
 [[ $(uname -s) == Linux ]] || { echo "Deployment requires Linux; use --dry-run on other hosts" >&2; exit 1; }
fi
prefer_personal_theme=0
if [[ ${1:-} == --full && ! -s ${XDG_STATE_HOME:-$HOME/.local/state}/hyde/staterc ]]; then
 prefer_personal_theme=1
fi
case ${1:---help} in
 --dry-run) python3 "$root/Scripts/personal/deploy.py" --dry-run; exit ;;
 --overlay) python3 "$root/Scripts/personal/deploy.py" ;;
 --full)
   [[ $(uname -s) == Linux ]] || { echo 'Full installation requires Linux' >&2; exit 1; }
   python3 "$root/Scripts/personal/packages.py"
   python3 "$root/Scripts/personal/seed-config.py"
   # Use a source AUR helper on ARM; never install an x86-only helper binary.
   export getAur=yay
   bash "$root/Scripts/install.sh" --install --restore --services --no-nvidia
   python3 "$root/Scripts/personal/deploy.py"
   ;;
 *) echo "Usage: $0 --dry-run | --overlay | --full"; exit 2 ;;
esac
python3 "$root/Scripts/personal/seed-config.py"
python3 "$root/Scripts/personal/personal-theme.py" --select-if-unset
# Export the newly deployed TOML settings for shell tools immediately, including
# the wallpaper backend. This is a one-shot parse, not a session restart.
PATH="$HOME/.local/bin:$PATH" hyde-shell config --no-daemon
if [[ $prefer_personal_theme == 1 ]]; then
 PATH="$HOME/.local/bin:$PATH" hyde-shell theme.switch.sh -q -s rimell
fi
if command -v systemctl >/dev/null; then systemctl --user daemon-reload; fi
if command -v flatpak >/dev/null; then
 flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
 flatpak install --user --or-update -y flathub com.vivaldi.Vivaldi
else echo 'flatpak required: install flatpak, then rerun to install Vivaldi' >&2; exit 1; fi
for type in x-scheme-handler/http x-scheme-handler/https text/html application/xhtml+xml; do
 xdg-mime default com.vivaldi.Vivaldi.desktop "$type"
done
