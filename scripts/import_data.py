from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("DEVVAULT_DATA_DIR", ROOT.parent / "hackertube-data"))
DB_PATH = Path(os.environ.get("DEVVAULT_DB_PATH", ROOT / "data" / "devvault.db"))


def records(name):
    with (DATA_DIR / name).open(encoding="utf-8") as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def main():
    required = ["videos.jsonl", "mentions.jsonl", "related.jsonl", "taxonomy.json"]
    missing = [name for name in required if not (DATA_DIR / name).is_file()]
    if missing:
        raise SystemExit(f"Missing dataset files in {DATA_DIR}: {', '.join(missing)}")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    duration_file = ROOT / "data" / "durations.json"
    duration_cache = {}
    if duration_file.is_file():
        try: duration_cache = json.loads(duration_file.read_text(encoding="utf-8")).get("videos", {})
        except (OSError, ValueError, json.JSONDecodeError): print("Warning: ignoring unreadable local duration cache.")
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.executescript("""
    CREATE TABLE videos (
      vid TEXT PRIMARY KEY, url TEXT, title TEXT, channel TEXT, summary TEXT, why_hn TEXT,
      content_type TEXT, level TEXT, shelf_life TEXT, primary_topic TEXT, tags TEXT,
      categories TEXT, quote TEXT, hn TEXT, score REAL,
      hn_recommenders INTEGER, hn_mentions INTEGER, hn_rec_months INTEGER,
      hn_strong_recs INTEGER, hn_first_year INTEGER, hn_last_year INTEGER,
      duration_seconds INTEGER, duration_live INTEGER NOT NULL DEFAULT 0, duration_missing INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE mentions (
      hn_comment_id TEXT, hn_url TEXT, vid TEXT, author TEXT, month TEXT, story_title TEXT,
      stance TEXT, why TEXT, quote TEXT, text TEXT
    );
    CREATE INDEX mentions_vid_idx ON mentions(vid);
    CREATE TABLE related (vid TEXT, related_vid TEXT, shared_recommenders INTEGER);
    CREATE INDEX related_vid_idx ON related(vid);
    CREATE VIRTUAL TABLE video_fts USING fts5(vid UNINDEXED, title, channel, summary, why_hn, primary_topic, tags, categories, tokenize='unicode61 remove_diacritics 2');
    """)

    video_rows = []
    fts_rows = []
    for v in records("videos.jsonl"):
        hn = v.get("hn") or {}
        row = (
            v.get("vid"), v.get("url"), v.get("title"), v.get("channel"), v.get("summary"),
            v.get("why_hn"), v.get("content_type"), v.get("level"), v.get("shelf_life"),
            v.get("primary_topic"), json.dumps(v.get("tags", []), ensure_ascii=False),
            json.dumps(v.get("categories", []), ensure_ascii=False),
            json.dumps(v.get("quote"), ensure_ascii=False), json.dumps(hn, ensure_ascii=False),
            float(v.get("score") or 0), int(hn.get("recommenders") or 0), int(hn.get("mentions") or 0),
            int(hn.get("rec_months") or 0), int(hn.get("strong_recs") or 0),
            int(hn.get("first_year") or 0), int(hn.get("last_year") or 0),
            duration_cache.get(v.get("vid"), {}).get("seconds"),
            int(bool(duration_cache.get(v.get("vid"), {}).get("live"))),
            int(bool(duration_cache.get(v.get("vid"), {}).get("missing"))),
        )
        video_rows.append(row)
        fts_rows.append((v.get("vid"), v.get("title", ""), v.get("channel", ""), v.get("summary", ""),
                         v.get("why_hn", ""), v.get("primary_topic", ""),
                         " ".join(v.get("tags", [])), " ".join(c.get("name", "") for c in v.get("categories", []))))
    conn.executemany("INSERT INTO videos VALUES (" + ",".join(["?"] * 24) + ")", video_rows)
    conn.executemany("INSERT INTO video_fts VALUES (?,?,?,?,?,?,?,?)", fts_rows)

    mention_rows = []
    for m in records("mentions.jsonl"):
        mention_rows.append(tuple(m.get(k) for k in (
            "hn_comment_id", "hn_url", "vid", "author", "month", "story_title", "stance", "why", "quote", "text"
        )))
    conn.executemany("INSERT INTO mentions VALUES (?,?,?,?,?,?,?,?,?,?)", mention_rows)

    related_rows = []
    for item in records("related.jsonl"):
        for relation in item.get("related", []):
            related_rows.append((item["vid"], relation["vid"], int(relation.get("shared_recommenders", 0))))
    conn.executemany("INSERT INTO related VALUES (?,?,?)", related_rows)
    conn.execute("CREATE INDEX videos_score_idx ON videos(score DESC)")
    conn.execute("CREATE INDEX videos_topic_idx ON videos(primary_topic)")
    conn.execute("CREATE INDEX videos_duration_idx ON videos(duration_seconds)")
    conn.commit()
    print(f"Imported {len(video_rows):,} videos, {len(mention_rows):,} mentions and {len(related_rows):,} related edges.")
    print(f"Duration metadata imported: {sum(1 for item in duration_cache.values() if item.get(chr(115)+chr(101)+chr(99)+chr(111)+chr(110)+chr(100)+chr(115)) is not None):,}")
    print(f"SQLite database: {DB_PATH}")
    conn.close()


if __name__ == "__main__":
    main()
