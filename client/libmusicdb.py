import sqlite3
import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

DATA_DIR = Path.home() / ".local" / "share" / "music-uploader"
DATA_DIR.mkdir(parents=True, exist_ok=True)

MUSIC_DB     = sqlite3.connect(f"{DATA_DIR}/.uploaded-music.db")
MUSIC_CURSOR = MUSIC_DB.cursor()
TABLE_NAME   = "upladed_music"

def create_table():
    try:
        MUSIC_CURSOR.execute(f"""
            CREATE TABLE IF NOT EXISTS {TABLE_NAME}(
                album TEXT PRIMARY KEY,
                hash TEXT NOT NULL)
            """)
        MUSIC_DB.commit()
        logger.info("Table %s created", TABLE_NAME)
    except sqlite3.Error as e:
        logger.error("An error occurred: %s", e)
        sys.exit(1)

def insert_albums(album, album_hash):
    try:
        MUSIC_CURSOR.execute(f"INSERT into {TABLE_NAME} values(?, ?)", (album, album_hash))
        MUSIC_DB.commit()
    except sqlite3.Error as e:
        logger.error("An error occurred: %s", e)

def get_album_db(album):
    res = MUSIC_CURSOR.execute(f"SELECT album, hash FROM {TABLE_NAME} WHERE album=?", (album,))
    row = res.fetchone()
    if row is None:
        return None
    else:
        return row
