# Vivaldi configuration

This directory contains a safe importer for transferring selected UI settings from a macOS Vivaldi profile to the Linux Flatpak installation, plus the custom theme package.

## Import

Copy the original `vivaldi-ui-config.zip` archive to the Linux machine. Put the forest background at `/mnt/psf/Home/Downloads/forest.jpg` (or `~/Downloads/forest.jpg`), then run:

```bash
curl -fsSL https://raw.githubusercontent.com/brimell/dots/main/Configs/Vivaldi/import.sh -o /tmp/import-vivaldi.sh
bash /tmp/import-vivaldi.sh /path/to/vivaldi-ui-config.zip
```

The script stops Vivaldi, backs up the existing Linux Preferences file, merges selected settings, and creates `~/Downloads/Dark-modified-vivaldi-theme.zip` containing the theme JSON and forest image. If the image is committed to this repository, the script can fetch it automatically when it is not present in Downloads.

To install the complete theme, open `vivaldi://settings/themes`, choose **Open Theme**, select the generated ZIP, and install the preview. Vivaldi's theme importer installs the image together with the theme; the image is not a separate post-install wallpaper selection.

## Included

- Custom theme colours, transparency, blur, corner radius and forest background image.
- Toolbar arrangement and saved layouts, excluding Mac web panels and extension panels.
- Built-in panel position and widths.
- Address-bar, tab, menu, status-bar and auto-hide preferences.
- Keyboard shortcuts, translating macOS Command modifiers to Linux Ctrl and omitting macOS-only window commands.

## Excluded

- Bookmarks and Speed Dials, passwords and autofill, history and tabs, extensions and extension configuration.
- Cookies, authentication tokens, account state, encryption material, profile identifiers and other private browser data.
- Custom web-panel URLs, extension panel entries and extension-specific shortcut bindings.

The importer reads the supplied archive directly; it does not treat a hand-authored JSON reference as a native Vivaldi Preferences file. The complete theme ZIP is the supported Vivaldi theme-import route. See [Vivaldi's theme documentation](https://help.vivaldi.com/desktop/appearance-customization/shareable-vivaldi-themes/).
