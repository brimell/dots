# Personal configuration

The live Arch VM was recovered through `prlctl exec` without changing its files. Sensitive recovery archives and full live backups remain outside the public repository under the host's local state directory. The original Git `main` is preserved. Explicit requirements in this migration take precedence over older configuration.

## Desktop and applications

| Setting/source | Current location | Migration decision |
|---|---|---|
| Live top bar, height 31, JetBrainsMono 11px, rounded islands | `Configs/.config/waybar/layouts/personal.jsonc` and `styles/personal.css` | Default personal layout; preserves launcher, clipboard, power, wallpaper, theme, workspaces, clock/idle inhibitor, tray, CPU, memory, network, audio and notifications in live order. |
| Two legacy taskbar/MPRIS layouts | `layouts/personal-1.jsonc`, `personal-2.jsonc` with matching styles | Available through upstream layout selection. Retain taskbar/MPRIS, GPU, battery and microphone controls where meaningful on the host. |
| Empty tray decorative island | Personal layout and `styles/personal*.css` | Tray has no cap modules, background, margin or padding. Visible tray items carry their own rounded background and spacing. Runtime verification must confirm GTK widget behavior with zero and multiple icons. |
| Old `dots-theme` / `dots-wallpaper` actions | Personal Waybar layout | Replaced with supported `hyde-shell theme.select.sh` and `wallpaper.sh --select --global`; no parallel personal theme engine. |
| Old shell actions and notifications | Personal Waybar layout | Launcher, clipboard and power delegate to HyDE. Upstream swaync/dunst modules hide when their matching daemon is absent. |
| Live Catppuccin Mocha bar and terminal | Initial `waybar/theme.css`, `kitty/theme.conf` | Initial colors recovered from live VM; upstream generation and theme switching remain enabled. Personal CSS uses generated color names rather than hardcoded palette overrides. |
| Live Kitty clipboard shortcuts | `Configs/.config/kitty/kitty.conf` | Ctrl+C copy-or-interrupt, Ctrl+V paste, Ctrl+A copy scrollback through wl-copy retained after upstream include. |
| Flatpak Vivaldi | `Configs/.config/hyde/config.toml`, `.config/mimeapps.list` | Browser command is `flatpak run com.vivaldi.Vivaldi`; HTTP, HTTPS, HTML and XHTML associations point at its exported desktop entry. Installer must install Flatpak and Vivaldi; existing profile is not copied. |
| Vivaldi theme, forest image, toolbar, shortcuts and UI | `Configs/Vivaldi/` | Safe importer retained and hardened; input archive remains private. Versioned forest asset is used locally. Repeated import merges matching theme IDs, preserves local Sync and browsing data, backs up Preferences privately and writes atomically. Theme package installation still requires the documented Vivaldi UI action. |

HyDE generates `waybar/style.css` and `theme.css`; edit matching files in `waybar/styles/` for layout-specific styling. `user-style.css` remains available for intentional global overrides. Personal layout selection uses upstream's layout resolver, which pairs `personal.jsonc` with `styles/personal.css`. Switching layouts is supported; switching themes intentionally changes palette while retaining the personal layout structure and geometry. Catppuccin theme availability depends on the upstream gallery assets installed on Linux.

Static desktop reference checks are in `migration/tests/test-desktop.py`. Importer integration uses temporary HOME and mocked Flatpak in `migration/tests/test-vivaldi.py`; it verifies two imports, shortcut conversion, preserved local data, matching theme IDs, private backup modes and forest packaging. These tests do not prove live compositor or GTK rendering behavior.

## Hyprland and hardware

The personal Lua module and Parallels integration are documented in the deployment and status files. Runtime checks must verify the final user override stage after workflow loading, each submap, active/inactive border appearance, input acceleration and scrolling, automatic locking, native clipboard, display resizing and session startup.

## Hyprland personal policy and loading order

`~/.config/hypr/hyprland.lua` bootstraps HyDE when used as the compositor entry point. HyDE loads defaults, window rules, keybindings, generated theme/Wallbash state, user configuration and selected workflows. The personal fork adds one optional `check_require("personal-final")` immediately after workflows in `Configs/.local/share/hypr/hyde.lua`. This is the necessary upstream loader change: the ordinary user file loads before workflows, so a user override alone cannot guarantee final precedence when HyDE is launched directly. Preserve this hook during upstream synchronisation. No other upstream Hyprland Lua modules need modification.

`personal.lua` declares policy; `personal-final.lua` applies it once after workflows. Theme reloads and compositor startup reapply the pointer and border policy through supported `config.reloaded` and `hyprland.start` events. Active and locked-active/group/nogroup borders are transparent `rgba(00000000)`. Inactive equivalents are the exact recovered live value `rgba(343B4655)`. Theme generation, wallpaper changes and Wallbash remain enabled. Pointer sensitivity is `0.4`, acceleration `adaptive`, and natural scrolling is disabled globally and for touchpads, following the latest request to invert the previously enabled direction.

The live AeroSpace ALT navigation, movement, named and numbered workspaces, service/apps/window submaps, floating rules, asymmetric gaps, rounding, blur and animation timings supersede older settings on `main`. In particular ALT+Return launches Kitty and ALT+Tab visits the previous workspace; the old fork used these for fullscreen and focus-down. ALT+F and ALT+J remain the live fullscreen and focus-down actions. Live opaque application windows supersede the old per-application opacity table and purple/pink gradients. Existing upstream SUPER navigation, audio, screenshot, theme, wallpaper, clipboard and scratchpad actions remain; personal conflicts explicitly remove all prior flag variants before replacing them.

SUPER+B, ALT+B and B in the apps submap launch the Vivaldi Flatpak. SUPER+L alone is unbound; L navigation, resizing, group navigation and submap actions remain. Automatic upstream Hypridle locking remains. Lid suspension delegates to systemd and Hypridle's before-sleep lock handling. Steam-aware SUPER+Q / ALT+F4 hide the Steam client into the native special workspace rather than exiting it; SUPER+S recalls it. Other application windows close normally. This replaces obsolete X11 `xdotool windowunmap` behavior.

The absent `kblight.py` is replaced by `dots-kbdlight`, which uses `brightnessctl` only on actual exposed keyboard LED devices and returns a clear failure when none exists. It does not invent control over the host Mac keyboard. Parallels services start through `dots-parallels-session`, which detects the appropriate environment.

### Reproducible compositor API checks

From the repository on Linux:

```sh
bash migration/tests/hypr-api.sh
```

From the macOS checkout with the existing Parallels shared Home mount:

```sh
prlctl exec Arch runuser -u bill -- bash /mnt/psf/Home/Documents/GitHub/dots-hyde-migration/migration/tests/hypr-api.sh
```

The script stages configuration and libraries in a temporary directory. It invokes the installed Hyprland `--verify-config` against both user and direct HyDE entry paths, disables command execution, and asserts duplicate-binding absence, submap availability, exact border/input settings and precedence after a deliberately conflicting workflow fixture. Both paths passed against the running Arch VM's installed Hyprland on 2026-12-15. The verify-only process prints an IPC socket warning because it has no running compositor IPC instance; it returns zero and reports `config ok`. This verifies actual configuration API compatibility without deploying or restarting the live desktop. Visual appearance, hardware interactions and application dispatch behavior still require the runtime procedure.

The live Mojave Night wallpaper is retained from `origin/modernise/arm-hyprland` under `Wallpapers/` and deployed into `~/.local/share/wallpapers/`. Select it using the supported command in DEPLOYMENT.md after choosing Catppuccin Mocha. No machine-specific absolute wallpaper path is committed.

Theme readiness and startup recovery are recorded in [THEME_REPAIR.md](THEME_REPAIR.md). Personal wallpaper.backend is `hyprpaper`; notification startup delegates to the existing SwayNC service. Personal Lua supplies the local launcher PATH for display-manager sessions. Missing supporting files are seeded without overwriting existing preferences.

## Personal theme name and cursor

The personal theme is **rimell**, derived at deployment from the installed standard Catppuccin Mocha assets. The standard gallery retains its original Mocha entry; rimell is the user's named variant with the Mojave wallpaper. `Scripts/personal/personal-theme.py` creates it atomically, preserves existing personal files, and manages explicit `$CURSOR_THEME = Bibata-Modern-Ice` and `$CURSOR_SIZE = 24` metadata with private backups. This is the recovered cursor family and compositor size. An omitted cursor field previously allowed the preceding theme's cursor to carry over, and the referenced Bibata asset was missing.

Cursor assets now deploy to the XDG user icon directory without a duplicate privileged `/usr/local` installation. Selecting rimell updates the cursor through the normal theme-generation path; it does not force the same cursor on other themes. New full installations select rimell when no previous state exists. Updates preserve the current selection. Re-running the helper preserves custom theme content and applies the managed cursor fields.
