#!/bin/env python3

import os
import logging
import zipfile
import sys
import hashlib
import subprocess
import configparser
from pathlib import Path
import libmusicdb as db

logger = logging.getLogger(__name__)
logging.basicConfig (
            level=logging.INFO,
            format="%(levelname)s: %(message)s"
)

CONFIG_PATH = Path.home() / ".config" / "bake-music" / "config.ini"

REQUIRED_CONFIG = {
    "local": ["music_dir"],
    "server": ["address", "user"]
}

def load_and_validate_config() -> configparser.ConfigParser:
    if not CONFIG_PATH.is_file():
        logger.error("couldn't find configuration file in: %s", CONFIG_PATH)
        sys.exit(1)

    config = configparser.ConfigParser()
    config.read(CONFIG_PATH)

    missing = []
    for section, keys in REQUIRED_CONFIG.items():
        if not config.has_section(section):
            missing.append(f"Missing section [{section}]")
            continue
        for key in keys:
            if not config.has_option(section, key) or not config.get(section, key).strip():
                missing.append(f"Missing or empty key '{key}' in [{section}]")

    if missing:
        logger.critical("Error in config.ini:\n - " + "\n - ".join(missing))
        sys.exit(1)

    return config

config = load_and_validate_config()

MUSIC_DIR = config["local"]["music_dir"]

SERVER_HOSTNAME = config["server"]["address"]
SERVER_USER     = config["server"]["user"]
SERVER_INBOX    = "/srv/navidrome/inbox_music"

SERVER = f"{SERVER_USER}@{SERVER_HOSTNAME}"

def get_albums() -> list[str]:
    try:
        albums = os.listdir(MUSIC_DIR)
        normal_albums = []

        for album in albums:
            if album.endswith(".zip"):
                continue

            if db.get_album_db(f"{album}.zip") is not None:
                logger.warning("The album \"%s\" was already uploaded", album)
                continue

            if " - " not in album:
                logger.error("Incompatible format \"%s\", correct format <Album> - <Artist>", album)
                continue

            normal_albums.append(album)
        return normal_albums
    except OSError as e:
        logger.error("An error occurred: %s", e)
        sys.exit(1)

def zip_album(album_path: str, output_path: str) -> bool:
    try:
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:

            for root, dirs, files in os.walk(album_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname   = os.path.relpath(file_path, os.path.dirname(album_path))
                    zipf.write(file_path, arcname)
                    logger.debug("Added: %s", arcname)

        logger.info("Album zipped: \"%s\"", album_path)
        return True
    except (OSError, zipfile.BadZipFile) as e:
        logger.error("Failed to compress \"%s\": %s", album_path, e)
        return False

def zip_all_albums(normal_albums: list[str], zip_albums: list[str]) -> list[str]:
    failed_albums = []
    for album in normal_albums:
        try:
            logger.info("Compressing album: %s", album)
            output_path = os.path.join(MUSIC_DIR, f"{album}.zip")
            album_path  = os.path.join(MUSIC_DIR, album)

            if not zip_album(album_path, output_path):
                failed_albums.append(album)
                if os.path.exists(output_path):
                    os.remove(output_path)
                continue
            zip_albums.append(f"{album}.zip")
        except OSError as e:
            logger.error("An error occurred: %s", e)
            failed_albums.append(album)
            continue

    return failed_albums

def get_album_hash(album_path: str) -> str | None:
    file_hash = hashlib.sha256()
    try:
        with open (album_path, 'rb') as ab:
            while chunk := ab.read(1048576):
                file_hash.update(chunk)
            return file_hash.hexdigest()
    except OSError as e:
        logger.error("An error occurred: %s", e)
        return None

def get_uploaded_album_hash(album: str) -> str | None:
    try:
        logger.info("Getting hash from album in server")
        sha_command = f"sha256sum \"{SERVER_INBOX}/{album}.tmp\""

        result = subprocess.run(["ssh", SERVER, sha_command],
                            capture_output=True, text=True, check=True)

        hash_value, _ = result.stdout.split(" ", 1)
        logger.info("Remote hash gotten: %s", hash_value)
        return hash_value

    except subprocess.SubprocessError as e:
        logger.error("An error occurred: %s", e)
        return None

def upload_albums(albums: list[str]):
    for album in albums:
        try:
            album_path   = os.path.join(MUSIC_DIR, album)
            remote_album = os.path.join(SERVER_INBOX, f"{album}.tmp")

            subprocess.run(["scp", album_path , f"{SERVER}:{remote_album}"], check=True)

            album_hash = get_album_hash(album_path)
            logger.info("Hash gotten: %s", album_hash)
            album_remote_hash = get_uploaded_album_hash(album)

            if album_hash != album_remote_hash:
                logger.error("Error uploading album, deleting:\" %s\"", album)
                subprocess.run(["ssh",SERVER, "rm", "-rf", remote_album], check=True)
                continue

            final_remote_path = remote_album.replace(".tmp", "")
            subprocess.run(["ssh", SERVER, "mv", f"\"{remote_album}\"", f"\"{final_remote_path}\""], check=True)
            os.remove(album_path)

            db.insert_albums(album, album_hash)
            logger.info("Album \"%s\" uploaded successfully", album)
        except subprocess.SubprocessError as e:
            logger.error("Error occurred: %s", e)
            continue

def confirm_upload():
    try:
        file_upload = ".upload_successful"
        path = SERVER_INBOX
        subprocess.run(["ssh", SERVER, "touch", f"{path}/{file_upload}"], check=True)
        logger.info("Upload confirmation sent: %s/%s", path, file_upload)
    except subprocess.SubprocessError as e:
        logger.error("An error occurred: %s", e)

def main():
    zip_albums = []
    db.create_table()
    normal_albums = get_albums()

    failed_albums = zip_all_albums(normal_albums, zip_albums)
    if len(failed_albums) > 0:
        for album in failed_albums:
            logger.warning("Couldn't compress album: %s", album)

    if zip_albums:
        upload_albums(zip_albums)
        confirm_upload()

    else:
        logger.info("Nothing to upload")

    sys.exit(0)

if __name__ == "__main__":
    main()
