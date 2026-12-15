# Deployment failure: 2026-12-15

## Observed failure and cause

The deployed user Lua loader attempted to read `.local/share/hypr/lua/hyde/path.lua`, but the VM had only `.local/share/hypr/hyde.lua`. Inspection also found no `.local/lib/hyde`, `.local/share/hyde`, `.local/share/waybar` or `.local/state/hyde`. Personal overlay backups existed. This was a skipped upstream deployment, not a permission error on the missing file.

The personal full-install wrapper passed `-irsn` as one argument. The upstream installer accepts separate arguments only. Its unknown-option branch called `show_help`, which exited zero. The wrapper interpreted that successful no-op as successful installation and applied the personal overlay, including a standalone HyDE loader without its runtime tree. The preflight had checked package availability, not installed runtime completeness. Earlier configuration API tests staged complete source trees, so they did not exercise this real installation path.

## Corrections and regression coverage

The wrapper passes `--install --restore --services --no-nvidia` as separate arguments. Unknown upstream options return status 2; intentional `--help` remains status 0. The upstream help examples now use separate supported options. The personal installer retains `set -euo pipefail`, so an actual upstream nonzero exit prevents overlay deployment. Runtime completeness and ordering are additionally enforced by the deployment mechanism; a successful process exit alone is insufficient evidence of a complete installation.

Run `python3 Scripts/personal/test-install.py`. It executes the real parser in a disposable fixture and verifies that the exact old `-irsn` invocation fails. A mocked full-install fixture verifies the supported argument sequence, preserves upstream failure status 47 and asserts the personal deployment was never invoked after failure. These tests execute no package managers and change no host or VM configuration.

## Deployment gate and repair implementation

`Scripts/personal/runtime.py` inventories every shipped file under the HyDE library, Hyprland data, HyDE data, Wallbash data and Waybar data trees, the portal descriptor and both launchers. Development metadata, bytecode caches and HyDE schema documentation are excluded consistently with upstream manifests. It rejects missing/unreadable/empty files, runtime content differing from this revision and missing executable permissions where the source requires them. It also requires the managed Python environment and Lua bootstrap rocks. Candidate preflight imports the real managed Python/Lua dependencies and parses the proposed personal configuration using `Hyprland --verify-config` against the **installed** runtime. It asserts that HyDE bindings and the TOML Vivaldi setting initialise. Startup command execution is disabled and sockets/cache/config are isolated for the test.

`deploy.py` runs these gates before changing any personal file. It commits entry-point loaders last and automatically rolls back a copy failure. Non-default XDG destinations are explicitly rejected until the whole deployment supports them; silently mixing paths is unsafe. `--runtime-only` is an explicit repair operation: it backs up and restores the complete shipped runtime without replacing any personal `.config` files. It does not fabricate managed environments or install system dependencies; use upstream environment helpers before attempting an overlay.

Regression commands:

```sh
python3 Scripts/personal/test-install.py
python3 Scripts/personal/test-runtime.py
python3 Scripts/personal/test-deploy.py
python3 Scripts/personal/runtime.py  # Linux only: real installed-runtime/API check
```

`test-runtime.py` rejects a loader-only install, missing transitive Lua/library/Waybar imports, a missing launcher, damaged nonempty Lua, bad executable permissions and a candidate import/API failure. It verifies personal configuration is untouched in every rejection case and is restored after an injected disk failure. The integration API tests that stage a complete source tree remain useful but are no longer the only deployment safeguard.

## Actual VM recovery and verification

Recovery preserved the VM's complete configuration in `/home/bill/.local/state/dots/full-backups/20261215-151936.tar.gz`; runtime changes have separate rollback manifests under `.local/state/dots/backups/`. These are private VM files, not Git artifacts. The recovery copied complete runtime trees, installed uv/LuaRocks/brightnessctl and prepared the upstream-managed Python/Lua environments with their real helpers. Missing `hyq` was built from official HyDE-Project/hyprquery source commit `002af783eeb8c487a4bf90d75e5a804340557967` for ARM and installed under the user's `.local` prefix (cmake, cli11, nlohmann-json build dependencies installed). Normal installations should use their package manager/AUR source package `hyprquery-git` rather than repeating this emergency source build.

The old active display bridge and polling autoresizer conflicted with the new unit's DBus name. The old unit was backed up and retired, polling was disabled, and the new display bridge was started. Native `prlcc` remained running with its original PID and Wayland flags. This service transition did not restart the graphical session.

Hyprland was recovered with `hyprctl reload`: PID **919** and the original instance signature remained unchanged. Registered bindings increased from **3 emergency bindings to 255**, with `apps`, `service` and `window` submaps, SUPER+B present and SUPER+L absent. Live configerrors was empty, sensitivity was 0.4, the inactive border was `55343b46 0deg`, and loaded TOML selected Flatpak Vivaldi. The updated read-only runtime-check script completed with **zero command failures**. Interactive clipboard transfer, physical VM window resizing, visual theme transitions and fresh-login checks remain manual acceptance tests; they are not implied by these results.
