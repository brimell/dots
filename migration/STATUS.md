# Migration status — 2026-12-15

The initial deployment failed because a combined installer option returned a false success; see [failure diagnosis and verified repair](INSTALLER_FAILURE.md). That mechanism is now fixed, and the running VM has recovered through a reload with 255 bindings and zero automated runtime-check failures. The follow-up [theme repair](THEME_REPAIR.md) completed theme assets, generated state, startup PATH and missing external helpers. Interactive checks remain outstanding.

Implementation completed on `migration/hyde`, based on official stable HyDE `cc824554` (v26.11.12). This branch is intended for staged deployment and runtime acceptance. It is not production verified and must not be merged into main until those checks succeed.

## Recovery and history

Original personal main: `64099864332bc3b2be7c6351e6ba6fcc577ffe43`. Legacy upstream main: `3c8b0dfb5e7f8e41a67b80463513f10d57cab1a4`. Current upstream: `cc824554ac63417d58253ea6764dc0045d963dce`. Main and legacy share `85ad3909`; legacy and HyDE share `9c9e9389`. The upstream-based branch avoids replaying obsolete generated files. Original main/recovery branches are retained. `backup/migration-before-implementation` preserves the previous migration HEAD; its uncommitted state and live configuration capture are privately archived outside Git in the host local state directory. No browser profile was captured into the public tree.

Remotes: origin = brimell/dots; upstream = prasanthrangan/hyprdots (deprecated); hyde = HyDE-Project/HyDE. Only origin receives this branch. There is no merge to main or published-history rewrite.

## Implemented

* Current HyDE runtime architecture, libraries, manifests and versioned migrations.
* Personal live Lua navigation/submaps, floating rules, workspace rules, animations, Steam-aware close, scratchpad, application shortcuts and legacy compatible defaults. Missing kblight.py replaced with explicit brightnessctl LED discovery and unsupported-hardware errors.
* Exact recovered inactive border `rgba(343B4655)`, transparent active border, 0.4 adaptive pointer and natural scrolling disabled globally and for touchpads (latest user request). Personal final policy runs after workflows; SUPER+L manual lock removed, navigation L retained.
* Live Waybar layout and styling plus converted legacy alternatives, upstream selectors, notification controls, clipboard history and empty tray styling fix.
* Flatpak Vivaldi browser/MIME defaults and hardened interface importer, versioned forest image; no Sync data or profile databases committed.
* Native Wayland Parallels prlcc settings, environment detection, display bridge, current scale and single virtual-output guards. Generic desktop is not assigned invented physical monitor values.
* Explicit personal deployment, private full backup, per-file rollback, idempotency, dependency preflight and update branch preparation.

## Upstream edits requiring attention on sync

The four-line tail hook in `.local/share/hypr/hyde.lua` loads `personal-final` after selected workflows. User configuration alone loads before workflows on a direct hyde.lua entry path; the hook guarantees both entry paths honour personal policy. Keep this ordering when resolving updates. Other edits are user configuration seeds, portable Waybar seed styles, package manifest/browser choices and architecture guards. Runtime naming and theme architecture remain upstream. Additional narrow fixes cover theme import failure propagation, GTK2 include spelling, shader diagnostics and desktop-only TOML export; see THEME_REPAIR.md.

## Verification

Format validator passed across all Lua, TOML (duplicate table detection), JSON/JSONC, Python and shell files, using Python 3.13/json5, luac and modern Bash. macOS Bash 3.2 cannot parse some upstream Bash 5 syntax, so Bash 5 was installed for validation.

Isolated tests passed: personal Waybar module/style references, repeated Vivaldi imports with private backups and preserved unrelated profile data, personal deployment dry-run/idempotency/symlink/absent-file rollback. Full HyDE loader and personal module were checked using the VM's actual Hyprland 0.57.2 `--verify-config`, with command execution disabled and workflow/border/input/binding assertions. This validates API compatibility and configuration ordering without deploying or replacing the live desktop.

The VM was inspected read-only using Parallels. Current live configerrors was empty; live sensitivity was 0.0 and explicit requested 0.4 takes precedence. Live VM has Waybar 0.16.0 and native prlcc; LuaRocks is missing and must be installed through the dependency process. All 70 resolved repository dependencies were available or already installed when checked against the VM's pacman repositories; the unused standalone Electron dependency was removed because flags files do not require a runtime. Bridge policy tests also passed for stale serials, invalid methods/modes, fixed profiles and multi-output refusal. Both loader entry paths passed actual compositor API verification.

## Runtime acceptance still required

The repair verified a real Hyprland reload, installed runtime and registered bindings. Full clean installation, fresh graphical login, clipboard transfer, interactive resizing, visual tray rendering and idle-lock cycle remain unverified. Run the commands in DEPLOYMENT.md and runtime-check.sh, including each manual check. Check application availability (code/thunar and optional tray applications), glyph fonts, installed Catppuccin gallery assets, GTK/Qt/Rofi/Hyprlock/notifications and Vivaldi launch/export after Flatpak installation. Vivaldi UI theme archive import needs the private source archive and documented browser interaction. AUR build success and Parallels Tools/kernel compatibility remain system-dependent. Use ROLLBACK.md from a TTY or snapshot if session startup fails.

Full system rollback uses the Parallels snapshot. Per-file overlay rollback deliberately does not uninstall packages or undo upstream system service actions. Keep backups private.

Personal theme naming: the active personal setup is now `rimell`, with explicit recovered Bibata-Modern-Ice cursor metadata at size 24. Both compositor and GTK state were verified after applying it, with one Waybar layer. See PERSONAL_CUSTOMISATIONS.md for the deployment helper and cursor asset handling.

Scrolling direction was inverted at the user’s request after the rimell/cursor changes. Live `input:natural_scroll` and `input:touchpad:natural_scroll` both reported false after reload; the runtime checker passed. The VM entered stopping state before the subsequent isolated compositor fixture could run, so that additional fixture was not claimed for this final boolean-only change. Local Lua syntax validation passed.
