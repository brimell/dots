# Completing the theme deployment

The initial combined-option installer failure skipped much more than the Lua loader. The first repair restored compositor code and managed environments, but did not deploy the gallery, archive assets, missing application configuration seeds or downloaded launch helpers. Therefore `hyde-shell reload` correctly failed with no theme directory, and the first runtime checker was incomplete. A successful source-tree/API test was insufficient evidence of a working installed desktop.

## Corrections

* Imported Catppuccin Mocha through the upstream `theme.patch.sh` mechanism, including its GTK and icon archives. Installed the declared Wallbash GTK4 and icon assets. The forest browser background is independent and untouched.
* Selected the supported **Hyprpaper** backend already installed and used by this VM. Personal TOML and package lists now agree on that backend. The upstream awww implementation remains available to users who install and select it.
* Added explicit kconfig (`kwriteconfig6`), xsettingsd and SwayNC dependencies. SwayNC is selected through `desktop.start.notifications` using its existing systemd service, avoiding a competing notification daemon.
* Seeded only missing GTK2, GTK3, Qt5, Qt6, Kvantum, cursor, Waybar user-style and lock/shader layout files. `seed-config.py` preserves existing files and symlinks and refuses to write through parent symlinks. It is safe to rerun.
* Restored the external `app2unit`, `xdg-terminal-exec` and `grimblast` dots with the upstream deez manifests. These executables are fetched dependencies, not files in Configs; readiness checks now include them.
* Fixed SDDM startup PATH in personal Lua and imported it into DBus/systemd. Interactive shell PATH had hidden this problem. Both loader paths are tested under `/usr/bin:/bin` with real compositor APIs.
* Applied upstream migration v26.10.1 to archive legacy Waybar JSON fragments; restored the missing user CSS seed. The old fragments remain in the VM's private state backup directory.
* Theme import failures now propagate through sync/async restore and the installer. Dry runs no longer create theme placeholders or report queued work as completed.
* Runtime readiness now requires a usable selected theme, its referenced assets, shared Wallbash assets, an installed configured wallpaper backend, default shader assets and generated colour/UI state. It rejects empty directories and stale selected themes before personal deployment.
* Corrected the upstream GTK2 `.mime` include typo to `.mine`, retained precise shader failure diagnostics and stopped treating valid desktop-only TOML as a missing legacy Hyprlang configuration error.

## Verification

Regression coverage includes missing/empty/stale themes, missing assets/backend, missing external helpers, shader assets and generated state; safe seed idempotency and symlink behavior; failing sync/async imports; desktop-only TOML export; actual Lua socket reads; restricted startup PATH; full compositor API checks; and the earlier deployment/rollback tests.

The exact `hyde-shell reload` command was executed in the VM after recovery. It regenerates the wallpaper cache and theme state using Catppuccin Mocha and Hyprpaper. The Mojave wallpaper, personal borders, pointer settings and keybindings remain selected. The compositor itself was reloaded rather than restarted by the repair. The VM restarted independently during the repair; validation reconnected to the new session.

Backups remain private in the VM, including the pre-theme archive `.local/state/dots/full-backups/20261215-153010.tar.gz`, runtime rollback manifests, targeted startup backups and `.local/state/hyde/migration/v26.10.1/waybar/modules`. No live profiles, logs or archives are committed.

The skipped legacy `hypr/animations/theme.conf` Wallbash template can still print an optional missing-directory warning. Current HyDE does not load that hyprlang file; personal Lua animations remain active. No obsolete config directory was created merely to silence it. Visual appearance, clipboard transfers, interactive resize and the next complete login still require manual acceptance.

## Repair procedure for an incomplete installation

Use a private full backup first. Run these only on Linux with the declared system dependencies installed, from this checkout:

```sh
bash Scripts/personal/backup.sh
python3 Scripts/personal/deploy.py --runtime-only
python3 Configs/.local/lib/hyde/pyutils/python_env.py create
"$HOME/.local/state/hyde/python_env/bin/python" Configs/.local/lib/hyde/pyutils/python_env.py sync
python3 Configs/.local/lib/hyde/pyutils/lua_env.py create

deez="$HOME/.local/state/hyde/python_env/bin/deez"
"$deez" --source "$PWD" --config Scripts/dots/hyde.toml dots --skip-git --deploy app2unit xdg-terminal-exec grimblast
"$deez" --source "$PWD" --config Scripts/dots/archives.toml dots --skip-git --deploy icon-wallbash cursor-bibata-modern-ice
"$deez" --source "$PWD" --config Scripts/dots/wallbash.toml dots --skip-git --deploy wallbash-gtk
python3 Scripts/personal/seed-config.py
```

Import the desired theme through the supported importer rather than copying only its `hypr.theme`. This command is for the recovered Mocha setup; preserve an existing usable theme on other systems:

```sh
export PATH="$HOME/.local/bin:$HOME/.local/lib/hyde:$PATH"
hyde-shell theme.patch.sh 'Catppuccin Mocha' https://github.com/HyDE-Project/hyde-themes/tree/Catppuccin-Mocha --skipcaching false
hyde-shell config --no-daemon
python3 Scripts/personal/personal-theme.py
hyde-shell theme.switch.sh -s rimell
hyde-shell wallpaper.sh --set "$HOME/.local/share/wallpapers/macos-mojave-night.jpg" --global
hyde-shell reload
python3 Scripts/personal/runtime.py
bash Scripts/personal/runtime-check.sh
```

If Waybar reports a top-level string instead of an object from `modules/*.jsonc`, run the upstream fragment migration and restart only the bar. Do not delete the user's entire Waybar directory:

```sh
sh Scripts/migrations/v26.10.1.sh
```

Ordinary installations should use the corrected personal full installer. A clean Arch installation and all interactive paths are not implied by targeted repair tests.

## Standard theme collection

The follow-up gallery deployment installed and validated every entry in `Scripts/themepatcher.lst`: Catppuccin Mocha, Catppuccin Latte, Rosé Pine, Tokyo Night, Material Sakura, Graphite Mono, Decay Green, Edge Runner, Frosted Glass, Gruvbox Retro, Synth Wave and Nordic Blue. The earlier targeted repair had imported only Mocha; the remaining defaults had been skipped by the original failed installer.

All twelve theme definitions, wallpaper sets and referenced assets passed the readiness checker without selecting them. Selector previews were generated through the upstream wallpaper cache. The saved active state and Mocha's Mojave wallpaper link were checked unchanged after import. The collection is deployed as user assets outside Git; the repository retains the upstream import manifest rather than duplicating gallery archives.

Open the theme selector with **SUPER+SHIFT+T** or `hyde-shell theme.select.sh`. This collection is the standard bundled list, not every optional theme in the larger online gallery. Full installations use this list; the overlay readiness gate deliberately permits a smaller usable selection for users who choose one.

## Duplicate bar correction

The repair initially started Waybar without `XDG_SESSION_DESKTOP`, creating `hyde-unknown-bar.service`. A later normal invocation used `hyde-Hyprland-bar.service`; upstream checked only the caller's unit name, so both could run. The legacy unknown service was stopped without restarting the session.

Waybar now derives a consistent Hyprland unit identity from the compositor/session environment, defaults missing session information to this distribution's Hyprland identity, and checks for existing user Waybar processes even when systemd's expected unit is inactive. This also prevents duplicating a directly launched or legacy-managed bar. Runtime verification now requires exactly one user Waybar process. Regression coverage is `python3 Scripts/personal/test-waybar-singleton.py`; actual VM calls under missing, normal and differently cased desktop variables retained one process and one Waybar layer surface on Virtual-1.

## rimell personal theme

The user subsequently named the personal setup **rimell**. The named variant uses the installed Mocha resources and Mojave wallpaper while keeping the standard gallery separate. Explicit Bibata-Modern-Ice/24 metadata prevents cursor carryover when returning from another theme. The missing cursor pack was installed through the upstream cursor dot after removing its unnecessary duplicate system-wide tarball destination. Actual theme application verified the rimell selection, loaded Lua cursor values, GTK cursor values, installed cursor files and exactly one bar surface.
