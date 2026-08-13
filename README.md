# bake-music - Music pipeline in Python

Personal pipeline for uploading music to a home server running Navidrome. Compresses new albums, uploads them over SSH with hash verification, and automatically organizes them into the Navidrome library on the server side.

Built for personal use. Uses only the Python standard library and tools already present on any Linux distro (`ssh`, `scp`, `sha256sum`) — no external dependencies required.

## Installation

On the server (where Navidrome runs):

```bash
./install_remote.sh
```

On the client (the machine where your music lives):

```bash
./install_local.sh
```

Both scripts create the necessary directories and permissions, install the corresponding symlinks, and in the server's case, set up systemd to run the organizer automatically.

## Usage

After running `install_local.sh`, edit the generated config file at `~/.config/bake-music/config.ini` with your setup details:

```ini
[local]
music_dir = /path/to/your/music/folder

[server]
address = your-server
user = your-user
```

With that configured, whenever you want to upload new music:

```bash
upload-music
```

The script compresses everything in `music_dir` matching the `<Album> - <Artist>` format, uploads it to the server, and verifies it arrived correctly. On the server side, systemd takes care of unzipping and organizing everything into the Navidrome library without any further action.