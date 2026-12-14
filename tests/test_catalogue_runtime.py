from __future__ import annotations

import io
import os
import zipfile
import uuid
from pathlib import Path

import pytest

from app import catalogue_runtime
from app.main import DB_PATH


def _archive_bytes() -> bytes:
    taxonomy = Path(__file__).parent / "fixtures" / "taxonomy.json"
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(DB_PATH, "devvault.db")
        archive.write(taxonomy, "taxonomy.json")
    return output.getvalue()


def test_local_database_path_remains_default(monkeypatch):
    monkeypatch.delenv("DEVVAULT_CATALOGUE_BLOB_URL", raising=False)
    assert catalogue_runtime.database_path(DB_PATH) == DB_PATH


def test_remote_catalogue_download_is_cached_and_readable(monkeypatch):
    payload = _archive_bytes()
    calls = []

    class Response(io.BytesIO):
        pass

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, request.get_header("Authorization"), timeout))
        return Response(payload)

    blob_url = f"https://example.private.blob.vercel-storage.com/catalogue-{uuid.uuid4().hex}.zip"
    monkeypatch.setenv("DEVVAULT_CATALOGUE_BLOB_URL", blob_url)
    monkeypatch.setenv("BLOB_READ_WRITE_TOKEN", "test-token")
    monkeypatch.setattr(catalogue_runtime.urllib.request, "urlopen", fake_urlopen)
    catalogue_runtime._download_catalogue.cache_clear()
    try:
        resolved_db = catalogue_runtime.database_path(DB_PATH)
        resolved_taxonomy = catalogue_runtime.taxonomy_path(Path("unused-taxonomy.json"))
        assert resolved_db.is_file()
        assert resolved_taxonomy.is_file()
        assert calls == [(
            blob_url,
            "Bearer test-token",
            45,
        )]
        import sqlite3
        with sqlite3.connect(f"file:{resolved_db}?mode=ro", uri=True) as conn:
            assert conn.execute("SELECT COUNT(*) FROM videos").fetchone()[0] == 12
        assert catalogue_runtime.database_path(DB_PATH) == resolved_db
        assert len(calls) == 1
    finally:
        catalogue_runtime._download_catalogue.cache_clear()


def test_remote_catalogue_requires_blob_token(monkeypatch):
    blob_url = f"https://example.private.blob.vercel-storage.com/catalogue-{uuid.uuid4().hex}.zip"
    monkeypatch.setenv("DEVVAULT_CATALOGUE_BLOB_URL", blob_url)
    monkeypatch.delenv("BLOB_READ_WRITE_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="BLOB_READ_WRITE_TOKEN"):
        catalogue_runtime.database_path(DB_PATH)



def test_api_database_connections_are_read_only():
    import sqlite3
    from app.main import db

    with db() as connection:
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            connection.execute("UPDATE videos SET score = score WHERE vid = ?", ("testvid001",))
