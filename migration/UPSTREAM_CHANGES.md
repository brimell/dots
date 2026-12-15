# Upstream changes and adoption decisions

Baseline: personal `main` 64099864; legacy Hyprdots `upstream/main` 3c8b0dfb; official stable HyDE `hyde/master` cc824554 (v26.11.12), fetched 2026-12-15. Development and release-candidate branches are inspected but not substituted for stable master.

## History and migration method

Personal main and legacy upstream share 85ad3909. Legacy upstream and HyDE share 9c9e9389; the three-way personal comparison uses 85ad3909. Thus the histories are related, but neither rebasing the personal commit stack nor merging text conflicts converts configuration semantics. This branch starts on official HyDE master and carries a small personal overlay. Original main, remote modernise branch, recovery refs and local private archives preserve earlier work. No unrelated-history merge or published-history rewrite is used.

## Changes inherited from legacy Hyprdots

The legacy history after the personal fork already introduced animation selectors, Kitty cursor trails and user preferences, fastfetch integration, GPU polling fixes, quieter brightness controls, updated Qt platform integration, Dunst compatibility fixes and Waybar/idle-inhibitor corrections. Its terminal notice deprecates Hyprdots in favour of HyDE. These improvements are incorporated through the current HyDE tree where they survive; obsolete legacy files and helper paths are not restored. Legacy shell fragments in Waybar modules are specifically incompatible with current JSONC document includes.

## Changes introduced or substantially redesigned by HyDE

| Component | Change and reason | Desktop impact and decision |
| --- | --- | --- |
| Configuration ownership | Runtime code in `.local/lib/hyde`, desktop data in `.local/share`, user settings in `.config`; declarative dot manifests distinguish sync from preserve | Adopted. Personal settings use user modules and an explicit deployment overlay. Upstream libraries retain their paths. |
| Hyprland | Lua replaces hyprlang; typed dispatcher and rule APIs, dynamic theme state, layouts/workflows and events | Adopted. Old sourced `.conf` files no longer execute. Personal navigation, scratchpad and window rules need semantic conversion, not filename replacement. Workflows run after user config, so preference precedence is explicitly handled. |
| Session | `hyde-shell`, managed Python/Lua environments, session environment import and background services | Adopted. A user Lua file is not a standalone substitute for the HyDE loader. Old service and completion files may shadow new code; upstream versioned migrations handle known cases. |
| Installer/update | Versioned migrations, deez-dots TOML manifests, dependency groups, preserve versus sync, uv-managed Python | Adopted, with personal backup/deployment tooling. Package availability must be checked on ARM; desktop installation is not run on macOS. |
| Waybar | JSONC modules, user layouts, GTK styling, menu integration and layout selection replace config.ctl assembly | Adapted to personal layouts. No legacy fragment generator. Tray remains available without an empty decorated container. |
| Wallbash/themes | Generated colour templates, runtime state, multiple wallpaper backends, theme import/gallery, GTK/Qt integration | Adopted. Personal border settings apply independently of colour generation; Wallbash remains enabled for the rest of the desktop. |
| Wallpaper | awww/swww, hyprpaper and optional backend support; webp indexing and thumbnails | Adopted without imposing optional GPU-heavy backends on a VM. Existing wallpaper remains recoverable. |
| Lock/idle | Hyprlock and Hypridle replace old swaylock assumptions; DPMS dispatch updated for Lua | Adopted. Automatic idle locking stays; explicit SUPER+L lock removed. |
| Rofi | Selectors and scripts use `hyde-shell`, current theme resources and generated colours | Adopted. Personal launch commands target current helpers rather than old scrPath. |
| GTK/Qt/icons/cursor | Per-session dconf profile, qt6ct palettes, isolated GTK4 settings and theme integration | Adopted. No global disabling of themes to retain border preferences. Existing selected assets require checking in the VM. |
| Applications | Configured applications resolved at keypress; MIME fallback; Kitty user settings and generated colours | Adapted: Flatpak Vivaldi is browser; original forest-theme importer retained. Sync-owned browser data is excluded. |
| Notifications | Dunst and optional swaync, configurable popup position, regenerated styling | Adopted. Personal Waybar exposes notification controls. |
| Utilities | Python/Lua ports, window mute/pin, screenshot/OCR, eye care, animation/blur selection, package-manager abstraction | Adopted as upstream features; optional components require their declared dependencies. |

## Significant recent fixes incorporated

The included CHANGELOG records fixes beyond cosmetic changes: staterc writers now lock and replace atomically, and escape shell metacharacters (avoids lost state and command execution through theme names); Waybar theme actions survive their own bar reload; old invalid Hyprdots module fragments are moved aside by v26.10.1; wallpaper daemon output no longer hangs installer capture; GTK4 theme switching avoids a reload loop; Qt6 palette backgrounds no longer match text; Dolphin dialogs float without accidentally matching unrelated app IDs; uv environments use copy mode on ext4; sensor polling handles missing temperature and zero readings; custom-module padding follows newer Waybar GTK widgets; package-manager interactive operations preserve locale. These are retained unmodified in upstream runtime code.

## Deliberate exclusions and adaptations

* No forced NVIDIA packages, multilib, x86-only browsers or VM monitor settings on physical hardware. ARM availability is a deployment preflight concern, not an assumed AUR substitute.
* No Thorium default or personal Thorium package requirement. Vivaldi Flatpak owns web MIME associations.
* No obsolete X11 clipboard bridge: native Parallels Wayland client and HyDE clipboard history have separate responsibilities.
* No legacy purple/pink border gradients. Current live muted inactive border and invisible active border supersede those historical settings.
* No automatic deployment during upstream synchronisation, no merge to main, and no runtime-success claim based on syntax checks.
* Experimental session restore, extra wallpaper backends, shaders and alternative workflows remain available upstream but are not automatically enabled for the VM.

## Sources

Source files reviewed at the pinned revision: [migration rationale](../Hyprdots-to-HyDE.md), [Lua migration](../MIGRATION-LUA.md), [bindings](../KEYBINDINGS.md), [release history](../CHANGELOG.md), `Scripts/migrations/`, `Scripts/dots/`, `Configs/.local/share/hypr/hyde.lua`, theme and Waybar runtime libraries. Official companion: <https://hydeproject.pages.dev/en/help/lua/>. File-level indexes in this directory are supplementary audit aids, not the migration decisions.
