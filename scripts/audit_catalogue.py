#!/usr/bin/env python3
"""Read-only integrity audit for the local DevVault SQLite catalogue."""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
SHELF_LIFE = {"evergreen", "dated", "news"}


def audit_database(path: Path) -> tuple[list[str], list[str], dict[str, int]]:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, int] = {}
    if not path.is_file():
        return [f"Database not found: {path}"], warnings, metrics

    conn = sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        required = {"videos", "mentions", "related", "video_fts"}
        missing = required - tables
        if missing:
            return [f"Missing required tables: {', '.join(sorted(missing))}"], warnings, metrics

        metrics["videos"] = conn.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
        metrics["mentions"] = conn.execute("SELECT COUNT(*) FROM mentions").fetchone()[0]
        metrics["related_edges"] = conn.execute("SELECT COUNT(*) FROM related").fetchone()[0]

        duplicates = conn.execute("SELECT COUNT(*) FROM (SELECT vid FROM videos GROUP BY vid HAVING COUNT(*) > 1)").fetchone()[0]
        if duplicates:
            errors.append(f"{duplicates} duplicate video IDs")

        for row in conn.execute("SELECT vid,url,title,channel,tags,categories,hn,shelf_life,content_type,level,score,duration_seconds FROM videos"):
            vid = row["vid"]
            if not isinstance(vid, str) or not VIDEO_ID.fullmatch(vid):
                errors.append(f"Invalid YouTube video ID: {vid!r}")
            if not row["title"] or not row["title"].strip():
                errors.append(f"Missing title: {vid}")
            if not row["channel"] or not row["channel"].strip():
                warnings.append(f"Missing channel: {vid}")
            if row["url"] != f"https://www.youtube.com/watch?v={vid}":
                errors.append(f"URL does not match video ID: {vid}")
            if row["shelf_life"] not in SHELF_LIFE:
                errors.append(f"Unknown shelf_life {row['shelf_life']!r}: {vid}")
            if not row["content_type"] or not row["level"]:
                warnings.append(f"Missing content type or level: {vid}")
            if row["score"] is None or row["score"] < 0:
                errors.append(f"Invalid score: {vid}")
            if row["duration_seconds"] is not None and row["duration_seconds"] <= 0:
                errors.append(f"Invalid duration: {vid}")
            for field in ("tags", "categories", "hn"):
                try:
                    value = json.loads(row[field]) if row[field] else ([] if field != "hn" else {})
                    expected = dict if field == "hn" else list
                    if not isinstance(value, expected):
                        errors.append(f"{field} must be {expected.__name__}: {vid}")
                    elif field == "tags" and any(not isinstance(item, str) or not item.strip() for item in value):
                        errors.append(f"tags must contain non-empty strings: {vid}")
                    elif field == "categories" and any(not isinstance(item, dict) or not item.get("id") or not item.get("name") for item in value):
                        errors.append(f"categories must contain objects with id and name: {vid}")
                except (TypeError, json.JSONDecodeError):
                    errors.append(f"Malformed {field} JSON: {vid}")

        bad_mentions = conn.execute("""
            SELECT COUNT(*) FROM mentions m LEFT JOIN videos v ON v.vid=m.vid
            WHERE v.vid IS NULL OR m.hn_url IS NULL OR m.hn_url NOT LIKE 'https://news.ycombinator.com/%'
        """).fetchone()[0]
        if bad_mentions:
            errors.append(f"{bad_mentions} mentions have missing video references or invalid Hacker News URLs")

        bad_edges = conn.execute("""
            SELECT COUNT(*) FROM related r
            LEFT JOIN videos a ON a.vid=r.vid
            LEFT JOIN videos b ON b.vid=r.related_vid
            WHERE a.vid IS NULL OR b.vid IS NULL OR r.vid=r.related_vid OR r.shared_recommenders < 0
        """).fetchone()[0]
        if bad_edges:
            errors.append(f"{bad_edges} related edges have invalid references or values")

        duplicate_edges = conn.execute("""
            SELECT COUNT(*) FROM (
              SELECT vid,related_vid FROM related GROUP BY vid,related_vid HAVING COUNT(*) > 1
            )
        """).fetchone()[0]
        if duplicate_edges:
            errors.append(f"{duplicate_edges} duplicate related-video edges")

        missing_fts = conn.execute("""
            SELECT COUNT(*) FROM videos v LEFT JOIN video_fts f ON f.vid=v.vid WHERE f.vid IS NULL
        """).fetchone()[0]
        orphan_fts = conn.execute("""
            SELECT COUNT(*) FROM video_fts f LEFT JOIN videos v ON v.vid=f.vid WHERE v.vid IS NULL
        """).fetchone()[0]
        metrics["missing_fts_rows"] = missing_fts
        metrics["orphan_fts_rows"] = orphan_fts
        if missing_fts or orphan_fts:
            errors.append(f"FTS index mismatch: {missing_fts} missing rows, {orphan_fts} orphan rows")

        metrics["dated_videos"] = conn.execute("SELECT COUNT(*) FROM videos WHERE shelf_life='dated'").fetchone()[0]
        metrics["duration_metadata"] = conn.execute("SELECT COUNT(*) FROM videos WHERE duration_seconds IS NOT NULL").fetchone()[0]
    finally:
        conn.close()
    return errors, warnings, metrics


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("data/devvault.db"), help="SQLite database path")
    args = parser.parse_args()
    errors, warnings, metrics = audit_database(args.db)
    print("DevVault catalogue audit")
    for key, value in metrics.items():
        print(f"  {key.replace('_', ' ')}: {value:,}")
    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    print(f"Result: {'FAIL' if errors else 'PASS'} ({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
