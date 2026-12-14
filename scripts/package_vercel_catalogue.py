#!/usr/bin/env python3
"""Build a clean, read-only Vercel Blob archive from the local DevVault catalogue.

The source database is copied using SQLite's backup API, so an active WAL is
included consistently without modifying the original database.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = Path(os.environ.get("DEVVAULT_DATA_DIR", ROOT.parent / "hackertube-data"))
DEFAULT_DB = Path(os.environ.get("DEVVAULT_DB_PATH", ROOT / "data" / "devvault.db"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_DATA_DIR / "taxonomy.json")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "devvault-catalogue.zip")
    args = parser.parse_args()

    if not args.db.is_file():
        raise SystemExit(f"Database not found: {args.db}")
    if not args.taxonomy.is_file():
        raise SystemExit(f"Taxonomy not found: {args.taxonomy}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    snapshot = args.output.with_suffix(".snapshot.db")
    try:
        with sqlite3.connect(args.db) as source, sqlite3.connect(snapshot) as target:
            source.backup(target)
        with sqlite3.connect(f"file:{snapshot}?mode=ro", uri=True) as conn:
            check = conn.execute("PRAGMA quick_check").fetchone()[0]
            counts = {
                table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("videos", "mentions", "related")
            }
        if check != "ok" or counts["videos"] == 0:
            raise SystemExit("SQLite snapshot validation failed.")
        with args.taxonomy.open(encoding="utf-8") as source:
            taxonomy = json.load(source)
        if not isinstance(taxonomy, dict) or not isinstance(taxonomy.get("areas"), list):
            raise SystemExit("Taxonomy validation failed.")

        with zipfile.ZipFile(args.output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            archive.write(snapshot, "devvault.db")
            archive.write(args.taxonomy, "taxonomy.json")
        print(f"Created: {args.output}")
        print(f"Archive size: {args.output.stat().st_size:,} bytes")
        print(f"Catalogue counts: {counts}")
        print("The original SQLite database was not modified.")
    finally:
        snapshot.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
