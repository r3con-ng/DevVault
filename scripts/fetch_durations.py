#!/usr/bin/env python3
"""Fetch optional YouTube duration metadata for the local DevVault catalogue.

The API key is read from the YOUTUBE_API_KEY environment variable and is never
written to disk. Results are cached in durations.json so an interrupted run can
be resumed without spending quota on videos that were already fetched.

Usage:
    export YOUTUBE_API_KEY="AIza..."
    python scripts/fetch_durations.py

    # Re-fetch everything (e.g. a monthly refresh):
    python scripts/fetch_durations.py --refresh
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("DEVVAULT_DATA_DIR", ROOT.parent / "hackertube-data"))
VIDEOS = DATA_DIR / "videos.jsonl"
OUT = ROOT / "data" / "durations.json"
API = "https://www.googleapis.com/youtube/v3/videos"
BATCH = 50
USER_AGENT = "devvault-local/1.0"

DURATION_RE = re.compile(
    r"^P(?:(?P<days>\d+)D)?"
    r"(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?"
    r"(?:(?P<seconds>\d+(?:\.\d+)?)S)?)?$"
)


def iso8601_to_seconds(value: str | None) -> int | None:
    """Convert a YouTube ISO 8601 duration such as PT1H2M3S to seconds."""
    if not value:
        return None
    match = DURATION_RE.match(value)
    if not match:
        return None
    parts = match.groupdict()
    seconds = (
        int(parts["days"] or 0) * 86400
        + int(parts["hours"] or 0) * 3600
        + int(parts["minutes"] or 0) * 60
        + float(parts["seconds"] or 0)
    )
    return int(round(seconds)) or None


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_cache() -> dict:
    if not OUT.exists():
        return {"generated_at": None, "videos": {}}
    try:
        with OUT.open(encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data.get("videos"), dict):
            raise ValueError("missing videos object")
        return data
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"! Could not read {OUT.name}: {exc}. Starting a new cache.", file=sys.stderr)
        return {"generated_at": None, "videos": {}}


def save_cache(cache: dict) -> None:
    videos = cache["videos"]
    with_duration = sum(
        1 for item in videos.values() if item.get("seconds") is not None
    )
    missing = sum(1 for item in videos.values() if item.get("missing"))
    payload = {
        "generated_at": now_iso(),
        "source": "YouTube Data API v3",
        "coverage": {
            "cached": len(videos),
            "with_duration": with_duration,
            "missing": missing,
        },
        "videos": videos,
    }
    tmp = OUT.with_suffix(".json.tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    tmp.replace(OUT)


def fetch_batch(ids: list[str], key: str) -> list[dict]:
    params = urllib.parse.urlencode(
        {
            "part": "snippet,contentDetails,statistics,status",
            "id": ",".join(ids),
            "key": key,
        }
    )
    url = f"{API}?{params}"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    last_error: Exception | None = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.load(response)
            return payload.get("items", [])
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode("utf-8", "replace")
            except Exception:
                pass
            try:
                error = json.loads(body)["error"]
                reason = error.get("errors", [{}])[0].get("reason", "")
                message = error.get("message", body[:300])
            except Exception:
                reason = ""
                message = body[:300] or str(exc)
            if exc.code in (400, 403) and reason in {
                "keyInvalid",
                "API_KEY_INVALID",
                "API_KEY_SERVICE_BLOCKED",
                "accessNotConfigured",
                "quotaExceeded",
                "dailyLimitExceeded",
                "rateLimitExceeded",
            }:
                raise RuntimeError(
                    f"YouTube API error ({exc.code}, {reason or 'unknown'}): {message}"
                ) from exc
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise RuntimeError(
                    f"YouTube API error ({exc.code}): {message}"
                ) from exc
            last_error = exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            if attempt == 3:
                raise RuntimeError(f"Could not reach YouTube: {exc}") from exc

        wait = 2 ** attempt
        print(f"  ... transient error, retrying in {wait}s", file=sys.stderr)
        time.sleep(wait)

    raise RuntimeError(f"YouTube request failed: {last_error}")


def load_vids() -> tuple[list[str], Path]:
    """Return video IDs from the original JSONL catalogue export."""
    if not VIDEOS.exists():
        raise FileNotFoundError(
            f"Missing {VIDEOS.name} in {DATA_DIR}. "
            "Place the source videos.jsonl file in the configured source data directory."
        )

    vids = []
    with VIDEOS.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                vids.append(json.loads(line)["vid"])
    return vids, VIDEOS


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="re-fetch metadata for every video, including cached and missing ones",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="only fetch at most this many videos (useful for testing)",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.15,
        help="seconds to wait between API requests (default: 0.15)",
    )
    args = parser.parse_args()

    key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not key:
        print(
            "Missing YOUTUBE_API_KEY.\n\n"
            "  1. Enable YouTube Data API v3 in Google Cloud Console.\n"
            "  2. Create (and preferably restrict) an API key.\n"
            "  3. Run:\n\n"
            '     export YOUTUBE_API_KEY="AIza..."\n'
            "     python scripts/fetch_durations.py\n\n"
            "See README.md for the full walkthrough. Do not commit the key.",
            file=sys.stderr,
        )
        return 2

    try:
        vids, source = load_vids()
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 2

    OUT.parent.mkdir(parents=True, exist_ok=True)
    cache = load_cache()
    known = cache["videos"]
    todo = vids if args.refresh else [vid for vid in vids if vid not in known]
    if args.limit:
        todo = todo[: args.limit]

    if not todo:
        save_cache(cache)
        print(f"Nothing to fetch. {len(known)} videos already cached in {OUT.name}.")
        return 0

    total_batches = (len(todo) + BATCH - 1) // BATCH
    print(
        f"Fetching {len(todo)} video(s) in {total_batches} request(s) "
        f"({len(known)} already cached) from {source.name}."
    )

    try:
        for index in range(0, len(todo), BATCH):
            batch = todo[index : index + BATCH]
            items = fetch_batch(batch, key)
            by_id = {item["id"]: item for item in items if item.get("id")}
            fetched_at = now_iso()
            batch_missing = 0

            for vid in batch:
                item = by_id.get(vid)
                if not item:
                    known[vid] = {
                        "missing": True,
                        "seconds": None,
                        "fetched_at": fetched_at,
                    }
                    batch_missing += 1
                    continue

                snippet = item.get("snippet") or {}
                content = item.get("contentDetails") or {}
                stats = item.get("statistics") or {}
                status = item.get("status") or {}
                iso = content.get("duration")
                seconds = iso8601_to_seconds(iso)
                live = snippet.get("liveBroadcastContent") not in (None, "none")
                if live and not seconds:
                    seconds = None

                known[vid] = {
                    "missing": False,
                    "seconds": seconds,
                    "iso": iso,
                    "live": live,
                    "embeddable": status.get("embeddable"),
                    "privacy": status.get("privacyStatus"),
                    "upload_status": status.get("uploadStatus"),
                    "published": snippet.get("publishedAt"),
                    "views": int(stats["viewCount"]) if stats.get("viewCount") else None,
                    "likes": int(stats["likeCount"]) if stats.get("likeCount") else None,
                    "fetched_at": fetched_at,
                }

            save_cache(cache)
            batch_no = index // BATCH + 1
            print(
                f"  [{batch_no}/{total_batches}] {len(batch)} checked"
                + (f", {batch_missing} unavailable" if batch_missing else "")
                + f" - {len(known)}/{len(vids)} cached"
            )
            if index + BATCH < len(todo) and args.sleep:
                time.sleep(args.sleep)
    except KeyboardInterrupt:
        save_cache(cache)
        print("\nInterrupted. Progress saved; run the same command to resume.", file=sys.stderr)
        return 130
    except RuntimeError as exc:
        save_cache(cache)
        print(f"\n{exc}", file=sys.stderr)
        print("Progress was saved; fix the problem and run the command again.", file=sys.stderr)
        return 1

    with_duration = sum(
        1 for item in known.values() if item.get("seconds") is not None
    )
    missing = sum(1 for item in known.values() if item.get("missing"))
    print(
        f"Done. {with_duration} duration(s) available, {missing} unavailable. "
        f"Wrote {OUT.name}."
    )
    print("Reload the app (or restart python3 app.py) to use the length filters.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
