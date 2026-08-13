#!/bin/env bash

set -e

OPT_BIN="$HOME/opt/bin"
CONFIG_DIR="$HOME/.config/bake-music"
CONFIG_FILE="config.ini"

CONFIG_FILE_PATH="$CONFIG_DIR/$CONFIG_FILE"

DEFAULT_MUSIC_DIR="$HOME/Music"

echo "Creating symlink for upload-music"

if [ ! -d "$OPT_BIN" ]; then
    echo "$OPT_BIN not found, creating it"
    mkdir -p "$OPT_BIN"
fi

if [ ! -d "$CONFIG_DIR" ]; then
    mkdir -p "$CONFIG_DIR"
fi

if [ ! -f "$CONFIG_FILE_PATH" ]; then
    echo "# Initial config" >> "$CONFIG_FILE_PATH"
    echo "[local]" >> "$CONFIG_FILE_PATH"
    echo "music_dir = $DEFAULT_MUSIC_DIR" >> "$CONFIG_FILE_PATH"

    echo "# Navidrome Server" >> "$CONFIG_FILE_PATH"
    echo "# Add the address of your server or just the hostname if you use tailscale" >> "$CONFIG_FILE_PATH"
    echo "[server]" >> "$CONFIG_FILE_PATH"
    echo "address = " >> "$CONFIG_FILE_PATH"
    echo "user =" >> "$CONFIG_FILE_PATH"
fi

REPO_DIR="$(pwd)"

if [ ! -f  "$OPT_BIN/upload-music" ]; then
    ln -s "$REPO_DIR/client/upload-music.py" "$OPT_BIN/upload-music"
fi


echo "installation completed successfully"
read -rp "Press Enter to edit the configuration..."

"${EDITOR:-nano}" "$CONFIG_FILE_PATH"

exit 0
