"""Runtime loading for DevVault's immutable production catalogue.

Local development continues to use the generated SQLite file. On Vercel, a
private Vercel Blob archive is downloaded once per warm function instance into
/tmp; the database is opened read-only and remains compatible with SQLite FTS5.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
import threading
import urllib.request
from urllib.parse import urlparse
import zipfile
from functools import lru_cache
from pathlib import Path

_DOWNLOAD_LOCK = threading.Lock()


def _validate_catalogue(db_path: Path, taxonomy_path: Path) -> None:
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as conn:
        check = conn.execute("PRAGMA quick_check").fetchone()
        if not check or check[0] != "ok":
            raise RuntimeError("The hosted DevVault catalogue failed SQLite integrity validation.")
        required = {"videos", "mentions", "related", "video_fts"}
        actual = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        if not required.issubset(actual):
            raise RuntimeError("The hosted DevVault catalogue is missing required tables.")
        if conn.execute("SELECT COUNT(*) FROM videos").fetchone()[0] < 1:
            raise RuntimeError("The hosted DevVault catalogue contains no videos.")
    with taxonomy_path.open(encoding="utf-8") as source:
        taxonomy = json.load(source)
    if not isinstance(taxonomy, dict) or not isinstance(taxonomy.get("areas"), list):
        raise RuntimeError("The hosted DevVault taxonomy is invalid.")


@lru_cache(maxsize=1)
def _download_catalogue(blob_url: str, token: str) -> tuple[Path, Path]:
    parsed_url = urlparse(blob_url)
    if parsed_url.scheme != "https" or not (parsed_url.hostname or "").endswith(".private.blob.vercel-storage.com"):
        raise RuntimeError("DEVVAULT_CATALOGUE_BLOB_URL must be a private HTTPS Vercel Blob URL.")
    cache_key = hashlib.sha256(blob_url.encode("utf-8")).hexdigest()[:16]
    cache_root = Path(tempfile.gettempdir()) / f"devvault-catalogue-{cache_key}"
    cache_root.mkdir(parents=True, exist_ok=True)
    db_path = cache_root / "devvault.db"
    taxonomy_path = cache_root / "taxonomy.json"

    with _DOWNLOAD_LOCK:
        if db_path.is_file() and taxonomy_path.is_file():
            try:
                _validate_catalogue(db_path, taxonomy_path)
                return db_path, taxonomy_path
            except (OSError, ValueError, sqlite3.Error, RuntimeError):
                db_path.unlink(missing_ok=True)
                taxonomy_path.unlink(missing_ok=True)

        archive_fd, archive_name = tempfile.mkstemp(
            prefix="devvault-catalogue-", suffix=".zip", dir=cache_root
        )
        archive_path = Path(archive_name)
        try:
            request = urllib.request.Request(
                blob_url,
                headers={"Authorization": f"Bearer {token}", "User-Agent": "DevVault/1.0"},
            )
            with os.fdopen(archive_fd, "wb") as output:
                with urllib.request.urlopen(request, timeout=45) as response:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        output.write(chunk)

            staged_db = cache_root / "devvault.staged.db"
            staged_taxonomy = cache_root / "taxonomy.staged.json"
            with zipfile.ZipFile(archive_path) as archive:
                names = set(archive.namelist())
                if not {"devvault.db", "taxonomy.json"}.issubset(names):
                    raise RuntimeError("Catalogue archive must contain devvault.db and taxonomy.json.")
                for name, destination in (
                    ("devvault.db", staged_db),
                    ("taxonomy.json", staged_taxonomy),
                ):
                    info = archive.getinfo(name)
                    if info.file_size > 150 * 1024 * 1024:
                        raise RuntimeError(f"Unexpectedly large catalogue archive member: {name}")
                    with archive.open(name) as source, destination.open("wb") as output:
                        while True:
                            chunk = source.read(1024 * 1024)
                            if not chunk:
                                break
                            output.write(chunk)

            _validate_catalogue(staged_db, staged_taxonomy)
            os.replace(staged_db, db_path)
            os.replace(staged_taxonomy, taxonomy_path)
            return db_path, taxonomy_path
        except Exception:
            try:
                os.close(archive_fd)
            except OSError:
                pass
            raise
        finally:
            archive_path.unlink(missing_ok=True)
            (cache_root / "devvault.staged.db").unlink(missing_ok=True)
            (cache_root / "taxonomy.staged.json").unlink(missing_ok=True)


def database_path(local_path: Path) -> Path:
    blob_url = os.environ.get("DEVVAULT_CATALOGUE_BLOB_URL")
    if not blob_url:
        return local_path
    token = os.environ.get("BLOB_READ_WRITE_TOKEN")
    if not token:
        raise RuntimeError(
            "DEVVAULT_CATALOGUE_BLOB_URL is set but BLOB_READ_WRITE_TOKEN is missing."
        )
    return _download_catalogue(blob_url, token)[0]


def taxonomy_path(local_path: Path) -> Path:
    blob_url = os.environ.get("DEVVAULT_CATALOGUE_BLOB_URL")
    if not blob_url:
        return local_path
    token = os.environ.get("BLOB_READ_WRITE_TOKEN")
    if not token:
        raise RuntimeError(
            "DEVVAULT_CATALOGUE_BLOB_URL is set but BLOB_READ_WRITE_TOKEN is missing."
        )
    return _download_catalogue(blob_url, token)[1]
