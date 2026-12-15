# Vivaldi configuration

This directory contains a sanitised extraction of the macOS Vivaldi profile, intended as a reference for reproducing the browser UI on Linux.

## Included

- The active custom theme's colour, radius, blur and transparency settings.
- Toolbar arrangement and saved layout attributes.
- Built-in panel order and widths.
- Address-bar, tab, menu and auto-hide preferences.
- Built-in keyboard shortcuts, with macOS Command (Meta) modifiers translated to Linux Ctrl where appropriate.

## Deliberately excluded

- Bookmarks and Speed Dials, passwords and autofill, history and tabs, extensions and extension configuration (these are handled by Vivaldi Sync).
- Cookies, authentication tokens, account state, encryption material, profile identifiers and other private browser data.
- Custom web-panel URLs and extension panel entries.

## Caveats

The custom theme references a locally stored background image in the original macOS profile. That image was not included in the supplied archive, so the colour palette and other theme properties are preserved but the exact wallpaper/background image is not. To include it, export or locate the source image separately and add it as a distinct, reviewed asset.

settings.json is a sanitised, portable reference document, not a raw Vivaldi Preferences file. Do not overwrite a Linux Preferences file with it. Vivaldi versions and operating-system-specific shortcuts can differ; review the shortcut mappings on the target installation before applying them.

The source archive contained account/session material in addition to UI preferences. None of that material has been committed.
