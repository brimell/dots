# Arch Linux ARM on Parallels (Apple Silicon)

## Tested environment
Arch Linux ARM aarch64, Hyprland 0.57-series Lua configuration, Parallels Desktop, Apple Silicon Mac. SDDM with the Hyprland UWSM session. The VM uses VirtIO graphics with VirGL. The tested display scale is 2.

## Parallels Tools
Attach the Tools ISO from the Parallels Actions menu. Install matching kernel headers (check the running kernel against installed packages before proceeding):
```sh
sudo pacman -S --needed linux-aarch64-headers base-devel dkms perl
sudo mkdir -p /mnt/parallels-tools
sudo mount -o ro /dev/sr0 /mnt/parallels-tools
cd /mnt/parallels-tools
sudo ./install --install --progress
```
Reboot and check `systemctl status prltoolsd` and `pgrep -a prlcc`. Tools 26.4.0.57468 installed successfully on the tested VM without DKMS modules. Shared clipboard, folders and multiple displays still require functional testing.

## Dynamic resolution
The native control agent attempts GNOME DisplayConfig, which Hyprland does not implement. The tested workaround uses a guest-side resolution bridge and runs prlcc under XWayland. The bridge reads the first advertised DRM mode, waits for stability, applies it using Hyprland's Lua monitor API and retries mismatches. Save as ~/.local/bin/parallels-auto-resize and make executable:
```bash
#!/usr/bin/env bash
set -uo pipefail
declare -A previous_modes stable_counts last_attempt
while true; do
    signature="$(hyprctl -j instances 2>/dev/null | jq -r '.[0].instance // empty')"
    if [[ -z "$signature" ]]; then sleep 1; continue; fi
    export HYPRLAND_INSTANCE_SIGNATURE="$signature"
    monitors="$(hyprctl -j monitors 2>/dev/null)" || { sleep 1; continue; }
    for connector in /sys/class/drm/card*-Virtual-*; do
        [[ -f "$connector/modes" ]] || continue
        [[ "$(cat "$connector/status")" == connected ]] || continue
        output="${connector##*/}"; output="${output#*-}"
        read -r mode < "$connector/modes" || continue
        [[ "$mode" =~ ^[0-9]+x[0-9]+$ ]] || continue
        if [[ "${previous_modes[$output]:-}" != "$mode" ]]; then
            previous_modes[$output]="$mode"
            stable_counts[$output]=0
            last_attempt[$output]=0
            continue
        fi
        stable_counts[$output]=$(( ${stable_counts[$output]:-0} + 1 ))
        (( stable_counts[$output] >= 2 )) || continue
        monitor="$(jq -c --arg name "$output" '.[] | select(.name == $name)' <<< "$monitors")"
        [[ -n "$monitor" ]] || continue
        current="$(jq -r '"\(.width)x\(.height)"' <<< "$monitor")"
        scale="$(jq -r '.scale' <<< "$monitor")"
        [[ "$current" != "$mode" ]] || continue
        now="$(date +%s)"
        (( now - ${last_attempt[$output]:-0} >= 2 )) || continue
        last_attempt[$output]="$now"
        echo "Applying $output: $current -> $mode"
        hyprctl eval "hl.monitor({output = \"$output\", mode = \"$mode\", position = \"auto\", scale = $scale})" || continue
        sleep 0.3
        actual="$(hyprctl -j monitors | jq -r --arg name "$output" '.[] | select(.name == $name) | "\(.width)x\(.height)"')"
        echo "Requested $mode; actual $actual"
    done
    sleep 0.25
done
```
Requires jq. Save the following as ~/.config/systemd/user/parallels-auto-resize.service:
```ini
[Unit]
After=graphical-session.target
PartOf=graphical-session.target
[Service]
ExecStart=%h/.local/bin/parallels-auto-resize
Restart=on-failure
RestartSec=2
[Install]
WantedBy=graphical-session.target
```
Run `systemctl --user daemon-reload && systemctl --user enable --now parallels-auto-resize.service`.

Add to the VM's hyprland.lua:
```lua
hl.config({xwayland = {force_zero_scaling = true}})
```
This makes XWayland report physical pixels while Hyprland retains 2x scaling; it can change the apparent size of X11 applications. Install xorg-xrandr for diagnostics. Reload Hyprland.

The following **temporary** test was successful (run in the graphical session, where DISPLAY is set):
```bash
pkill -u "$USER" -x prlcc || true
systemd-run --user --unit=parallels-prlcc-test --collect env -u WAYLAND_DISPLAY DISPLAY="$DISPLAY" XDG_SESSION_TYPE=x11 QT_QPA_PLATFORM=xcb GDK_BACKEND=x11 /usr/bin/prlcc
```
RandR failures were still logged, but repeated resizing worked with the bridge. Compare the first mode in /sys/class/drm/card0-Virtual-1/modes with hyprctl -j monitors and inspect journalctl --user -u parallels-auto-resize.service. The transient prlcc service does not survive reboot. Persistent startup is pending inspection of app-prlcc@autostart.service; do not assume the workaround is fully reboot-safe. The XWayland agent also launches clipboard/drag-and-drop children, so retest those features.

## AeroSpace keyboard passthrough (macOS host)
AeroSpace otherwise intercepts Alt-based workspace and navigation bindings before they reach the guest. Use native focus callbacks, not Hammerspoon. Add to the existing main binding table:
```toml
ctrl-alt-shift-p = 'mode vm'
```
Add a separate mode:
```toml
[mode.vm.binding]
ctrl-alt-shift-p = 'mode main'
```
Add the following entry to the existing on-focus-changed array (preserve other callbacks):
```toml
'exec-and-forget ~/.config/aerospace/vm-mode.sh',
```
Save ~/.config/aerospace/vm-mode.sh on the Mac:
```bash
#!/bin/bash
# Adjust to the actual output of command -v aerospace on the host.
aerospace=/opt/homebrew/bin/aerospace
app="$("$aerospace" list-windows --focused --format '%{app-bundle-id}')" || app=""
case "$app" in
    com.parallels.*) "$aerospace" mode vm ;;
    *) "$aerospace" mode main ;;
esac
```
Make executable, run aerospace reload-config and test switching between the VM and native apps. The observed bundle ID is com.parallels.desktop.console. Automatic mode switching was confirmed working. It follows focused windows, not actual keyboard capture, and may also apply to Parallels settings windows.

## Cmd+Q and Linux shortcut profile
Keep the Parallels Linux shortcut profile. In Parallels Desktop Settings > Shortcuts, select the VM and edit the enabled Cmd+Q mapping from Ctrl+Q to Cmd+Q (Super+Q in Linux). Retain the other Linux mappings, including Cmd+C/V/X/A/Z/S/P/N to their Ctrl equivalents. Do not switch the entire profile to macOS merely to fix quit.

In the guest aerospace.lua use:
```lua
bind("SUPER + Q", d.window.close())
```
Reload Hyprland. This combination was confirmed working. Do not use Alt+Shift+Q as an alternative: it already moves windows to workspace Q.

For troubleshooting, install wev and evtest. wev showed Command alone as Super_L/Mod4; evtest showed Ctrl+Q when the Linux profile translated Cmd+Q. After correcting the mapping the intended raw events are KEY_LEFTMETA and KEY_Q. evtest must monitor the actual virtual keyboard device; wev may not show compositor-consumed shortcuts.

## Clipboard and pointer update (supersedes X11 startup advice above)
Running prlcc under X11 broke clipboard synchronisation. Starting prlcp separately in a Wayland environment did not restore it. Restarting the complete prlcc agent in native Wayland mode restored clipboard functionality in the live session. Do not persist the X11 override as the default; native startup persistence and dynamic resizing coexistence remain to be verified. The old resize bridge must not override fixed multi-monitor modes.

Both physical pointing devices report relative motion through event2. Use Parallels Optimise for games and Hyprland adaptive acceleration, sensitivity 0.0, force_no_accel=false, with adaptive per-device settings for both Parallels virtual mice. The user confirmed satisfactory pointer behaviour. Kitty Ctrl+A copies scrollback directly via wl-copy; Ctrl+C uses copy_or_interrupt and Ctrl+V pastes. Parallels maps the corresponding Command shortcuts to Ctrl. These bindings override ordinary shell Ctrl+A/V behaviour.

## Remaining work
- Restore persistent native Wayland prlcc startup and verify clipboard after reboot; resolve dynamic resizing separately.
- Verify clipboard in both directions after reboot, shared folders, and persistent multi-monitor layout.
- Package the VM-specific scripts/configuration separately from generic dotfiles.
- Complete architecture-aware installer and portable shell configuration before merging the modernisation branch.
- Host-side AeroSpace and Parallels settings are manual configuration, not installed by guest dotfiles.
