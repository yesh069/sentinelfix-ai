"""Backup SQLite consistently while the single host is serving requests."""

import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv


def snapshot(db, folder):
    folder.mkdir(exist_ok=True, parents=True)
    file = folder / (
        datetime.now(timezone.utc).strftime("snapshot-%Y%m%dT%H%M%S%f") + ".db"
    )
    with (
        closing(
            sqlite3.connect(Path(db).resolve().as_uri() + "?mode=ro", uri=True)
        ) as source,
        closing(sqlite3.connect(file)) as copy,
    ):
        source.backup(copy)
        if copy.execute("pragma integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Backup verification failed")
    return file


if __name__ == "__main__":
    load_dotenv()
    print(snapshot(os.getenv("SF_DB", "data/incidents.db"), Path("data/backups")))
