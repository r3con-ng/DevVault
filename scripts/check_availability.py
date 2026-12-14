#!/usr/bin/env python3
"""Check public YouTube accessibility for the local DevVault catalogue.

Uses YouTube's multi-video watch page in batches of up to 50 IDs. IDs omitted
from a batch receive an individual yt-dlp metadata check for classification.
No video media is downloaded. Results are checkpointed after every batch.

The check is an external availability snapshot, not a guarantee of playback in
every country, account state, age setting, or embed configuration.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get("DEVVAULT_DB", ROOT / "data" / "devvault.db"))
OUT = ROOT / "data" / "youtube_availability.json"
BASE = "https://www.youtube.com/watch_videos?video_ids="


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_ids() -> list[tuple[str, str]]:
    if not DB.exists():
        raise FileNotFoundError(f"Catalogue database not found: {DB}")
    with sqlite3.connect(DB) as con:
        rows = con.execute(
            "SELECT vid, title FROM videos ORDER BY score DESC, vid"
        ).fetchall()
    return [(str(vid), str(title or "")) for vid, title in rows]


def load_cache() -> dict:
    if not OUT.exists():
        return {"generated_at": None, "method": "yt-dlp batched watch_videos", "videos": {}}
    try:
        data = json.loads(OUT.read_text(encoding="utf-8"))
        if isinstance(data.get("videos"), dict):
            return data
    except (OSError, ValueError):
        pass
    raise RuntimeError(f"Existing cache is not valid JSON: {OUT}")


def save(cache: dict) -> None:
    cache["generated_at"] = now()
    cache["catalogue_database"] = DB.name
    cache["coverage"] = {
        "checked": len(cache["videos"]),
        "accessible": sum(v.get("status") == "accessible" for v in cache["videos"].values()),
        "unavailable": sum(v.get("status") == "unavailable" for v in cache["videos"].values()),
        "restricted_or_unresolved": sum(v.get("status") == "restricted_or_unresolved" for v in cache["videos"].values()),
        "errors": sum(v.get("status") == "error" for v in cache["videos"].values()),
    }
    tmp = OUT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(OUT)


def extract_batch(ids: list[str]) -> dict[str, dict]:
    import yt_dlp
    url = BASE + ",".join(ids)
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
        "ignoreerrors": False,
        "socket_timeout": 25,
        "retries": 2,
        "extractor_retries": 2,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        message = str(exc).lower()
        if any(term in message for term in ("429", "too many requests", "rate limit", "sign in to confirm")):
            raise
        availability_terms = (
            "nonetype object has no attribute 'get'", "not available in your country", "available in your country",
            "video unavailable", "private video", "has been removed", "does not exist",
            "blocked due to the claimed content", "this video is not available",
        )
        if not any(term in message for term in availability_terms):
            raise
        if len(ids) == 1:
            return {}
        midpoint = len(ids) // 2
        time.sleep(0.75)
        left = extract_batch(ids[:midpoint])
        time.sleep(0.75)
        right = extract_batch(ids[midpoint:])
        return {**left, **right}
    # YouTube may return an empty extractor result for a mixed batch that
    # contains private or otherwise restricted entries. Split the batch to
    # isolate those entries without marking every ID as an error.
    if info is None:
        if len(ids) == 1:
            return {}
        midpoint = len(ids) // 2
        time.sleep(0.75)
        left = extract_batch(ids[:midpoint])
        time.sleep(0.75)
        right = extract_batch(ids[midpoint:])
        return {**left, **right}
    entries = info.get("entries") if isinstance(info, dict) else None
    if not entries and len(ids) > 1:
        midpoint = len(ids) // 2
        time.sleep(0.75)
        left = extract_batch(ids[:midpoint])
        time.sleep(0.75)
        right = extract_batch(ids[midpoint:])
        return {**left, **right}
    if entries is None:
        entries = []
    return {
        str(entry["id"]): entry
        for entry in entries
        if isinstance(entry, dict) and entry.get("id")
    }



def classify_error(message: str) -> str:
    """Classify a metadata-extraction failure without overstating certainty."""
    lower = message.lower()
    if any(term in lower for term in (
        "not available in your country", "available in your country", "available in united kingdom",
        "geo-restricted", "geographic restriction", "region blocked",
    )):
        return "restricted_or_unresolved"
    if any(term in lower for term in (
        "private video", "video unavailable", "has been removed",
        "does not exist", "blocked due to the claimed content",
        "this video is not available",
    )):
        return "unavailable"
    if any(term in lower for term in (
        "sign in", "age-restricted", "confirm your age", "members-only",
        "private", "login required",
    )):
        return "restricted_or_unresolved"
    return "error"

def verify_missing(vid: str) -> dict:
    import yt_dlp
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "socket_timeout": 25,
        "retries": 2,
        "extractor_retries": 2,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
        if not info:
            return {"status": "restricted_or_unresolved", "detail": "No metadata returned"}
        return {
            "status": "accessible",
            "title": info.get("title"),
            "availability": info.get("availability"),
            "duration": info.get("duration"),
            "detail": "Resolved by individual metadata check",
        }
    except Exception as exc:
        message = str(exc).strip().replace("\n", " ")[:500]
        return {"status": classify_error(message), "detail": message}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="recheck IDs already present in the cache")
    parser.add_argument("--limit", type=int, default=0, help="limit the number of catalogue IDs (for testing)")
    parser.add_argument("--batch-size", type=int, default=50, choices=range(1, 51))
    parser.add_argument("--sleep", type=float, default=1.25, help="delay between batch requests in seconds")
    args = parser.parse_args()

    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        print("Install yt-dlp first: pip install yt-dlp", file=sys.stderr)
        return 2

    try:
        catalogue = load_ids()
        cache = load_cache()
    except (OSError, RuntimeError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if args.limit:
        catalogue = catalogue[:args.limit]
    all_ids = [vid for vid, _ in catalogue]
    todo = all_ids if args.refresh else [
        vid for vid in all_ids
        if vid not in cache["videos"] or cache["videos"][vid].get("status") == "error"
    ]
    if not todo:
        print(f"All {len(all_ids)} selected catalogue IDs already have results.")
        return 0

    print(
        f"Checking {len(todo)} of {len(all_ids)} catalogue IDs "
        f"in batches of {args.batch_size}; no media will be downloaded.",
        flush=True,
    )
    total = (len(todo) + args.batch_size - 1) // args.batch_size
    title_by_id = dict(catalogue)

    try:
        for offset in range(0, len(todo), args.batch_size):
            batch = todo[offset:offset + args.batch_size]
            batch_no = offset // args.batch_size + 1
            fetched_at = now()
            try:
                returned = extract_batch(batch)
                for vid in batch:
                    entry = returned.get(vid)
                    if entry:
                        cache["videos"][vid] = {
                            "status": "accessible",
                            "title": entry.get("title") or title_by_id.get(vid),
                            "availability": entry.get("availability"),
                            "checked_at": fetched_at,
                            "method": "batched watch_videos page",
                        }
                    else:
                        cache["videos"][vid] = {
                            **verify_missing(vid),
                            "title": title_by_id.get(vid),
                            "checked_at": now(),
                            "method": "individual follow-up",
                        }
            except Exception as exc:
                message = str(exc).strip().replace("\n", " ")[:500]
                for vid in batch:
                    cache["videos"][vid] = {
                        "status": "error",
                        "title": title_by_id.get(vid),
                        "detail": message,
                        "checked_at": now(),
                        "method": "batch request failed",
                    }
                save(cache)
                print(f"[{batch_no}/{total}] batch failed: {message}", file=sys.stderr, flush=True)
                if any(term in message.lower() for term in ("429", "too many requests", "rate limit", "sign in to confirm")):
                    print("Stopping after a rate-limit or access challenge; rerun to resume.", file=sys.stderr)
                    return 1

            save(cache)
            cov = cache["coverage"]
            print(
                f"[{batch_no}/{total}] {len(batch)} IDs processed | "
                f"{len(cache['videos'])}/{len(all_ids)} cached | "
                f"{cov['accessible']} accessible, {cov['unavailable']} unavailable, "
                f"{cov['restricted_or_unresolved']} restricted/unresolved, {cov['errors']} errors",
                flush=True,
            )
            if offset + args.batch_size < len(todo) and args.sleep > 0:
                time.sleep(args.sleep)
    except KeyboardInterrupt:
        save(cache)
        print("\nInterrupted; completed results are checkpointed. Run again to resume.", file=sys.stderr)
        return 130

    save(cache)
    print(f"Completed. Results: {OUT}")
    print(json.dumps(cache["coverage"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
