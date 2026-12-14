"""Isolated synthetic catalogue for API tests; never touches the user's real database."""
from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from pathlib import Path

_TEMP = tempfile.TemporaryDirectory(prefix="devvault-tests-")
_TEST_ROOT = Path(_TEMP.name)
os.environ["DEVVAULT_DATA_DIR"] = str(Path(__file__).parent / "fixtures")
os.environ["DEVVAULT_DB_PATH"] = str(_TEST_ROOT / "test.db")

connection = sqlite3.connect(os.environ["DEVVAULT_DB_PATH"])
connection.executescript("""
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
CREATE TABLE related (vid TEXT, related_vid TEXT, shared_recommenders INTEGER);
CREATE VIRTUAL TABLE video_fts USING fts5(
  vid UNINDEXED, title, channel, summary, why_hn, primary_topic, tags, categories,
  tokenize='unicode61 remove_diacritics 2'
);
""")

records = [
    ("testvid001", "Python Programming Tutorial", "programming tutorial python software engineering", "tutorial", "programming"),
    ("testvid002", "Transformers and Machine Learning", "machine learning transformer models neural networks", "lecture", "machine learning"),
    ("testvid003", "Software Architecture and Testing", "software architecture testing debugging systems", "talk", "software"),
    ("testvid004", "Operating Systems Explained", "operating systems memory compiler computer architecture", "lecture", "systems"),
    ("testvid005", "Neural Networks from Scratch", "neural networks deep learning artificial intelligence", "tutorial", "artificial intelligence"),
    ("testvid006", "Web Security Fundamentals", "web security cryptography privacy encryption", "tutorial", "security"),
    ("testvid007", "Practical Cryptography", "security cryptography privacy secure protocols", "course", "cryptography"),
    ("testvid008", "Database Systems", "database data structures query storage", "lecture", "database"),
    ("testvid009", "Computer Networks", "network internet distributed systems protocols", "course", "networking"),
    ("testvid010", "User Interface Design", "design user interface usability human computer interaction", "talk", "design"),
    ("testvid011", "Debugging Techniques", "programming debugging software development testing", "tutorial", "debugging"),
    ("testvid012", "Compiler Design", "compiler systems programming language architecture", "lecture", "compiler"),
]

for index, (vid, title, summary, kind, topic) in enumerate(records, start=1):
    tags = json.dumps([topic, "technology"])
    categories = json.dumps([{"id": topic.replace(" ", "-"), "name": topic, "area": "technology"}])
    hn = json.dumps({"recommenders": index * 2, "mentions": index, "rec_months": 1, "strong_recs": 1, "first_year": 2018, "last_year": 2026})
    row = (
        vid, "https://www.youtube.com/watch?v=" + vid, title, "Test Channel", summary,
        "Recommended in community discussions", kind, "Beginner", "evergreen", topic,
        tags, categories, "null", hn, float(index), index * 2, index, 1, 1, 2018, 2026,
    )
    connection.execute("INSERT INTO videos VALUES (" + ",".join(["?"] * 24) + ")", (*row, 900 + index * 60, 0, 0))
    connection.execute(
        "INSERT INTO video_fts VALUES (?,?,?,?,?,?,?,?)",
        (vid, title, "Test Channel", summary, "Recommended in community discussions", topic, topic, topic),
    )

# Deterministic co-recommendation edges exercise personalised ranking and pagination.
connection.executemany(
    "INSERT INTO related (vid, related_vid, shared_recommenders) VALUES (?,?,?)",
    [("testvid001", f"testvid{index:03d}", 12 - index) for index in range(2, 10)],
)
connection.commit()
connection.close()
