# Vivaldi configuration

This directory contains a safe importer for transferring selected UI settings from a macOS Vivaldi profile to the Linux Flatpak installation, plus the custom theme package.

## Import

Keep the source archive outside the public repository: it may contain private profile data. Initialise the Flatpak profile by opening Vivaldi once, then run from the checked-out repository:

```bash
bash Configs/Vivaldi/import.sh /private/path/vivaldi-ui-config.zip
```

The importer reads selected UI keys directly without extracting the profile. It stops Vivaldi before writing, merges settings atomically, and creates a private Preferences backup alongside the profile. Repeated imports replace matching theme IDs rather than duplicating them. It uses the versioned `forest.jpg` by default; pass another image as argument two if desired. The generated theme archive is written to `~/Downloads/Dark-modified-vivaldi-theme.zip`. Existing Linux bookmarks, Sync state and browsing data are retained.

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
