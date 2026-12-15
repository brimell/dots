# Vivaldi configuration

This directory contains a safe importer for transferring selected UI settings from a macOS Vivaldi profile to the Linux Flatpak installation.

## Import

Copy the original `vivaldi-ui-config.zip` archive to the Linux machine, then run:

```bash
curl -fsSL https://raw.githubusercontent.com/brimell/dots/main/Configs/Vivaldi/import.sh -o /tmp/import-vivaldi.sh
bash /tmp/import-vivaldi.sh /path/to/vivaldi-ui-config.zip
```

The script stops Vivaldi, backs up the existing Linux Preferences file, merges selected settings, and leaves the Linux profile's unrelated data intact.

## Included

- Custom theme colours and appearance (the macOS-local background image is omitted).
- Toolbar arrangement and saved layouts, excluding Mac web panels and extension panels.
- Built-in panel position and widths.
- Address-bar, tab, menu, status-bar and auto-hide preferences.
- Keyboard shortcuts, translating macOS Command modifiers to Linux Ctrl and omitting macOS-only window commands.

## Excluded

- Bookmarks and Speed Dials, passwords and autofill, history and tabs, extensions and extension configuration.
- Cookies, authentication tokens, account state, encryption material, profile identifiers and other private browser data.
- Custom web-panel URLs, extension panel entries and extension-specific shortcut bindings.

The importer reads the supplied archive directly; it does not treat a hand-authored JSON reference as a native Vivaldi Preferences file. Review the script before running it if you want to inspect the exact changes.
