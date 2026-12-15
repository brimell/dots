#!/usr/bin/env bash
set -Eeuo pipefail

ARCHIVE="${1:-}"
BACKGROUND_IMAGE="${2:-}"
if [[ -z "$ARCHIVE" || ! -f "$ARCHIVE" ]]; then
  echo "Usage: $0 /path/to/vivaldi-ui-config.zip [/path/to/forest.jpg]" >&2
  exit 2
fi

if [[ -z "$BACKGROUND_IMAGE" ]]; then
  for candidate in \
    "/mnt/psf/Home/Downloads/forest.jpg" \
    "$HOME/Downloads/forest.jpg" \
    "/mnt/psf/Home/Downloads/forest.webp" \
    "$HOME/Downloads/forest.webp"; do
    if [[ -f "$candidate" ]]; then
      BACKGROUND_IMAGE="$candidate"
      break
    fi
  done
fi

if [[ -z "$BACKGROUND_IMAGE" ]] && command -v curl >/dev/null 2>&1; then
  cached_image="$HOME/.cache/vivaldi-dotfiles/forest.jpg"
  mkdir -p "$(dirname "$cached_image")"
  if curl -fsSL "https://raw.githubusercontent.com/brimell/dots/main/Configs/Vivaldi/forest.jpg" -o "$cached_image"; then
    BACKGROUND_IMAGE="$cached_image"
  fi
fi

APP_ID="com.vivaldi.Vivaldi"
PROFILE="$HOME/.var/app/$APP_ID/config/vivaldi/Default"
PREFS="$PROFILE/Preferences"

# Preferences must not be edited while Vivaldi is running.
flatpak kill "$APP_ID" >/dev/null 2>&1 || true

if ! command -v flatpak >/dev/null 2>&1 || ! flatpak info "$APP_ID" >/dev/null 2>&1; then
  echo "Expected Flatpak Vivaldi ($APP_ID) was not found." >&2
  exit 1
fi
if [[ ! -f "$PREFS" ]]; then
  echo "Vivaldi profile not found at: $PROFILE" >&2
  echo "Open Vivaldi once, complete initial setup, then run this script again." >&2
  exit 1
fi

python3 - "$ARCHIVE" "$PREFS" <<'PY'
import copy, json, os, shutil, sys, tempfile, zipfile
from datetime import datetime
from pathlib import Path

archive = Path(sys.argv[1]).expanduser()
prefs_path = Path(sys.argv[2]).expanduser()
builtin_panels = {
    "PanelBookmarks", "PanelDownloads", "PanelHistory", "PanelNotes",
    "PanelTranslate", "PanelWindow", "PanelReadingList", "PanelMail",
    "PanelContacts", "PanelCalendar", "PanelTasks", "PanelFeeds",
    "PanelWeb", "FlexibleSpacer"
}
mac_only_actions = {
    "COMMAND_QUIT_MAC_MAYBE_WARN", "COMMAND_HIDE_VIVALDI",
    "COMMAND_HIDE_OTHERS", "COMMAND_WINDOW_MINIMIZE"
}

with zipfile.ZipFile(archive) as z:
    source = json.loads(z.read("Default/Preferences"))
src = source["vivaldi"]
with prefs_path.open(encoding="utf-8") as f:
    target = json.load(f)
dst = target.setdefault("vivaldi", {})

# Keep only the user's custom theme. Its background is a macOS-local image
# URL and is intentionally omitted; colours and other theme properties remain.
user_themes = []
for theme in src.get("themes", {}).get("user", []):
    theme = copy.deepcopy(theme)
    theme.pop("backgroundImage", None)
    theme.pop("defaultBackground", None)
    user_themes.append(theme)

themes = dst.setdefault("themes", {})
existing = themes.get("user", [])
if not isinstance(existing, list):
    existing = []
by_id = {t.get("id"): t for t in existing if isinstance(t, dict) and t.get("id")}
for theme in user_themes:
    by_id[theme.get("id")] = theme
themes["user"] = list(by_id.values())
themes["prefer_custom_buttons"] = src.get("themes", {}).get("prefer_custom_buttons", True)

# Import the theme schedule without disturbing unrelated theme settings.
if "theme" in src:
    dst["theme"] = copy.deepcopy(src["theme"])

# Import toolbar layout, excluding Mac-only web panels and extension panels.
toolbars = copy.deepcopy(src.get("toolbars", {}))
if "panel" in toolbars:
    toolbars["panel"] = [x for x in toolbars["panel"] if x in builtin_panels]
dst["toolbars"] = toolbars

# Preserve saved layout IDs and metadata, but remove custom web/extension panel IDs.
layouts = copy.deepcopy(src.get("layouts", {}))
for layout in layouts.get("saved", []):
    tb = layout.get("toolbars", {})
    if "panel" in tb:
        tb["panel"] = [x for x in tb["panel"] if x in builtin_panels]
dst["layouts"] = layouts

# Import panel placement and built-in panel sizes; retain Linux-specific web panels.
src_panels = copy.deepcopy(src.get("panels", {}))
src_panels.pop("web", None)
old_panels = dst.get("panels", {})
old_elements = [
    e for e in old_panels.get("elements", [])
    if isinstance(e, dict) and e.get("id", "").startswith(("WEBPANEL_", "EXT_PANEL_"))
]
src_elements = [
    e for e in src_panels.get("elements", [])
    if isinstance(e, dict) and e.get("id") in builtin_panels
]
src_panels["elements"] = src_elements + old_elements
for key in ("position", "show_close_button", "show_folder_badge", "show_toggle"):
    if key in src_panels:
        old_panels[key] = src_panels[key]
old_panels["elements"] = src_panels["elements"]
dst["panels"] = old_panels

# Import UI preferences that are independent of account data and browsing data.
for key in ("appearance", "tabs", "auto_hide", "menu", "status_bar"):
    if key in src:
        dst[key] = copy.deepcopy(src[key])

# Import address-bar layout/preferences, but never extension IDs or provider IDs.
src_address = src.get("address_bar", {})
address = dst.setdefault("address_bar", {})
for key in ("position", "show_full_url"):
    if key in src_address:
        address[key] = copy.deepcopy(src_address[key])
for key in ("search", "omnibox"):
    if key in src_address and isinstance(src_address[key], dict):
        current = address.setdefault(key, {})
        for safe_key in ("suggest_enabled", "bookmarks_boosted"):
            if safe_key in src_address[key]:
                current[safe_key] = copy.deepcopy(src_address[key][safe_key])

# Translate macOS Command shortcuts to Linux Ctrl. Preserve existing Linux
# actions not present in the Mac profile, and omit macOS-only window commands.
src_actions = src.get("actions", [])
dst_actions = dst.get("actions", [])
if not isinstance(dst_actions, list):
    dst_actions = []
while len(dst_actions) < len(src_actions):
    dst_actions.append({})
for index, group in enumerate(src_actions):
    if not isinstance(group, dict):
        continue
    current = dst_actions[index] if isinstance(dst_actions[index], dict) else {}
    for name, action in group.items():
        if name in mac_only_actions or not isinstance(action, dict):
            continue
        action = copy.deepcopy(action)
        if isinstance(action.get("shortcuts"), list):
            def linux_shortcut(shortcut):
                parts = shortcut.split("+")
                if "meta" in parts:
                    parts = [part for part in parts if part != "meta"]
                    if "ctrl" not in parts:
                        parts.insert(0, "ctrl")
                return "+".join(parts)
            action["shortcuts"] = [
                linux_shortcut(shortcut)
                for shortcut in action["shortcuts"]
                if isinstance(shortcut, str)
            ]
        current[name] = action
    dst_actions[index] = current
dst["actions"] = dst_actions

# Back up the existing Linux preferences before writing anything.
stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
backup = prefs_path.with_name(f"Preferences.before-mac-ui-import-{stamp}.json")
shutil.copy2(prefs_path, backup)

fd, temp_name = tempfile.mkstemp(prefix="Preferences.", dir=prefs_path.parent)
try:
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(target, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    os.chmod(temp_name, prefs_path.stat().st_mode)
    os.replace(temp_name, prefs_path)
except Exception:
    try:
        os.unlink(temp_name)
    except FileNotFoundError:
        pass
    raise

print(f"Imported Vivaldi UI settings into: {prefs_path}")
print(f"Backup of previous Linux preferences: {backup}")
print("Imported: custom theme colours, layout/toolbars, panels, UI preferences and keyboard shortcuts.")
print("Not imported: passwords, cookies, history, bookmarks, tabs, extensions or extension settings.")
print("The Mac theme's custom background image was not included in the archive and remains unset.")
PY

if [[ -n "$BACKGROUND_IMAGE" && -f "$BACKGROUND_IMAGE" ]]; then
  THEME_PACKAGE="$HOME/Downloads/Dark-modified-vivaldi-theme.zip"
  mkdir -p "$HOME/Downloads"
  python3 - "$ARCHIVE" "$BACKGROUND_IMAGE" "$THEME_PACKAGE" <<'PY'
import copy, json, sys, zipfile
from pathlib import Path

archive, image, output = map(Path, sys.argv[1:])
with zipfile.ZipFile(archive) as z:
    prefs = json.loads(z.read("Default/Preferences"))
themes = prefs.get("vivaldi", {}).get("themes", {}).get("user", [])
theme = next((copy.deepcopy(t) for t in themes
              if t.get("id") == "Dark-user-copy"
              or t.get("name") == "Dark (modified)"), None)
if theme is None:
    raise SystemExit("Could not find the Dark (modified) theme in the Mac archive.")

# Vivaldi theme archives carry the image alongside the theme JSON.
theme["backgroundImage"] = image.name
theme["defaultBackground"] = image.name
theme["backgroundPosition"] = "stretch"

with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr("settings.json", json.dumps(theme, ensure_ascii=False, indent=2) + "\n")
    z.write(image, image.name)

print(f"Created complete theme package: {output}")
print(f"Included background image: {image} ({image.stat().st_size:,} bytes)")
PY
  echo
  echo "To finish installing the complete theme:"
  echo "  1. Open Vivaldi → vivaldi://settings/themes"
  echo "  2. Choose Open Theme and select: $THEME_PACKAGE"
  echo "  3. Install the previewed theme and select it."
else
  echo "Forest background image not found. Pass its path as the second argument."
  echo "Expected by default at /mnt/psf/Home/Downloads/forest.jpg or ~/Downloads/forest.jpg."
fi

echo "Import complete. Start Vivaldi with: flatpak run $APP_ID"
