# Rollback without a working Hyprland session

Use Ctrl+Alt+F3, SSH, or the Parallels console. No compositor command is required. First stop the experimental display service:

```sh
systemctl --user stop dots-parallels-display.service
```

## Personal overlay only

Use the exact directory printed as `ROLLBACK:` during deployment:

```sh
cd ~/dots-hyde
python3 Scripts/personal/deploy.py --rollback "$HOME/.local/state/dots/backups/REPLACE_WITH_TIMESTAMP"
systemctl --user daemon-reload
```

This restores overwritten files and original symlinks and removes files created by that overlay. It does not uninstall packages, revert Vivaldi changes, or roll back upstream deployment. The importer independently backs up Vivaldi preferences; follow its README to restore those while Vivaldi is stopped.

## Full configuration rollback

Use the archive printed by `Scripts/personal/backup.sh` before upstream installation. Preserve the failed installation separately, then restore:

```sh
archive="$HOME/.local/state/dots/full-backups/REPLACE_WITH_TIMESTAMP.tar.gz"
tar -tzf "$archive" >/dev/null || exit 1
failed="$HOME/.local/state/dots/failed-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$failed"
for path in .config .local/bin .local/share/hyde .local/share/hypr .local/share/waybar .local/state/hyde; do
  if test -e "$HOME/$path"; then
    mkdir -p "$failed/$(dirname "$path")"
    mv "$HOME/$path" "$failed/$path"
  fi
done
tar -xzf "$archive" -C "$HOME"
systemctl --user daemon-reload
```

Log in to the prior graphical session. Package installations and system service changes are not reverted by a configuration archive. For a complete system rollback, use the pre-install Parallels snapshot. From macOS:

```sh
prlctl stop Arch
prlctl snapshot-list Arch
prlctl snapshot-switch Arch --id REPLACE_WITH_SNAPSHOT_UUID
prlctl start Arch
```

The original Git configuration remains on `main` at `64099864`, and prior uncommitted migration work was archived outside the repository by this session. Neither is a substitute for the live configuration backup or VM snapshot.
