# Deployment to Arch Linux ARM / x86_64

Implementation is a development branch. Static and temporary-home tests do not establish a working graphical session. No installer has been run against the live VM.

## Snapshot and backup

On macOS, shut down or snapshot according to your Parallels snapshot policy. A running VM snapshot is available through:

```sh
prlctl snapshot Arch --name 'Before HyDE personal migration'
prlctl snapshot-list Arch
```

Record the snapshot UUID. In the guest, use a TTY (Ctrl+Alt+F3) or SSH so recovery does not depend on Hyprland:

```sh
git clone --branch migration/hyde https://github.com/brimell/dots.git ~/dots-hyde
cd ~/dots-hyde
bash Scripts/personal/backup.sh
```

Record the printed archive path outside the checkout. It contains private configuration and must never be committed. Existing clones may instead fetch origin and switch to migration/hyde after preserving local modifications.

## Prerequisites and review

The supported installation target is Arch Linux or Arch Linux ARM, systemd, a working network and pacman repositories. Keep the running kernel and Parallels Tools version compatible. Install matching Tools from the Parallels ISO; this repository does not download or replace kernel modules. Native Wayland `prlcc` is retained. Do not install the historical X11 startup override.

```sh
sudo pacman -S --needed python python-json5 lua bash git flatpak
python3 migration/validate-tree.py
python3 Scripts/personal/test-deploy.py
python3 Scripts/personal/packages.py
bash Scripts/personal/install.sh --dry-run
```

The dry run lists only the personal overlay; it does not run upstream's Python bootstrapping, package managers or session hooks. Package preflight fails with the names of unavailable repository packages. Resolve those exact dependencies before proceeding. AUR packages are built from source using `yay`, whose PKGBUILD must support the current architecture. No x86 binary substitution is made on ARM. Electron Wayland flags are seeded without installing a standalone Electron runtime: they do not require one, and ARM repositories do not provide the upstream package. Applications manage their own runtime dependencies. Full installation can still fail if an AUR source package does not build; the upstream installer reports the failure.

## Install

A clean supported system requires upstream deployment before the personal overlay:

```sh
bash Scripts/personal/install.sh --full
```

This invokes upstream's `Scripts/install.sh --install --restore --services --no-nvidia` (packages, restore, services, no NVIDIA), then the personal overlay. The upstream installer can prompt and reload the compositor. Run from a TTY and log out of the old graphical session first. On physical NVIDIA installations use upstream's documented installer options instead of this no-NVIDIA convenience wrapper, then apply the overlay.

When the current upstream HyDE files and dependencies are already installed:

```sh
bash Scripts/personal/install.sh --overlay
```

The overlay backs up every replaced file, including the HyDE loader containing the documented post-workflow hook, selects the personal Waybar layout for the next session, installs/updates Vivaldi using the user Flathub remote and sets MIME defaults. It does not restart Hyprland or Waybar. Changes take effect on next graphical login. Preserve the printed `ROLLBACK:` directory. Reapplying unchanged files makes no additional overlay backup.

Optional sanitized Vivaldi interface import (close Vivaldi first; Sync data is not imported):

```sh
bash Configs/Vivaldi/import.sh /path/to/sanitised-vivaldi-export.zip
```

Inspect its README and selected source before invoking it. The forest background remains in this checkout.

## Parallels and displays

`dots-parallels-session` automatically detects Parallels using DMI/systemd, starts native Wayland prlcc only if absent, and starts a systemd user display bridge. The bridge implements the DisplayConfig API requested by Parallels and validates advertised modes. It preserves the existing display scale and declines multimonitor mutation. No hard-coded screen sizes or physical-machine workarounds are installed. The old fixed four-monitor live profile is not imposed globally.

If you maintain an explicit fixed monitor configuration, disable bridge mutations before login:

```sh
touch ~/.config/hypr/parallels-fixed-monitors
```

Remove that sentinel to permit automatic single-output resizing. Parallels shared folders depend on Tools and host share settings; the installer does not fabricate mount paths. Check `findmnt -t prl_fs`. Host AeroSpace passthrough and Parallels keyboard mapping remain host settings.

## Runtime verification

After graphical login, run:

```sh
cd ~/dots-hyde
bash Scripts/personal/runtime-check.sh
hyprctl configerrors
journalctl --user -b -u dots-parallels-display.service --no-pager
```

Restore the live wallpaper through HyDE after login (the asset is deployed with backups):

```sh
hyde-shell wallpaper.sh --set "$HOME/.local/share/wallpapers/macos-mojave-night.jpg" --global
hyde-shell theme.select.sh
```

Select Catppuccin Mocha in the theme selector if not already active; the full installer includes it through `Scripts/themepatcher.lst`. Theme switching intentionally updates palettes and may select its own wallpaper, so select the Mojave image after the desired theme.

The script prints manual checks for submaps, all bar controls, clipboard in both directions, window resizing, idle lock, theme/wallpaper/workflow changes, reload and fresh login. Complete those before merging into main. Review `configerrors` text even if its exit status is zero. Verify pointer sensitivity 0.4, adaptive acceleration and natural scrolling; invisible active borders and muted inactive borders must persist after each appearance change.

## Subsequent upstream updates

Commit local changes, then run `bash Scripts/personal/update.sh`. It fetches `hyde/master`, creates an update branch, prepares a conventional merge and runs format validation. Review upstream API changes, personal precedence and package availability; update the migration report, commit and test in Linux before deploying. It never deploys an update. Reapply the personal overlay after upstream restoration because upstream correctly preserves existing user files.

## Incomplete runtime recovery

An overlay now refuses to replace personal settings until every required runtime file, environment, and candidate Lua import has passed preflight. Do not work around this by copying a single loader or path.lua. See [the repaired installation failure](INSTALLER_FAILURE.md). A controlled repair can restore the complete runtime without modifying personal configuration:

```sh
bash Scripts/personal/backup.sh
python3 Scripts/personal/deploy.py --runtime-only
python3 Configs/.local/lib/hyde/pyutils/python_env.py create
"$HOME/.local/state/hyde/python_env/bin/python" Configs/.local/lib/hyde/pyutils/python_env.py sync
python3 Configs/.local/lib/hyde/pyutils/lua_env.py create
python3 Scripts/personal/runtime.py
hyprctl reload
bash Scripts/personal/runtime-check.sh
```

Install the dependencies reported by upstream first (including uv/LuaRocks and their build requirements). These commands do not install missing system packages or theme archives. Runtime repair creates a private per-file rollback manifest. Existing desktop settings are preserved. Resolve legacy duplicate display bridge services before starting the new DBus service. A successful `configerrors` check alone cannot identify emergency fallback: the runtime checker also inspects bindings and submaps.
