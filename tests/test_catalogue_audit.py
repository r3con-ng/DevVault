import sqlite3

from scripts.audit_catalogue import audit_database


def make_catalogue(path):
    with sqlite3.connect(path) as conn:
        conn.executescript("""
            CREATE TABLE videos (
                vid TEXT PRIMARY KEY, url TEXT, title TEXT, channel TEXT, summary TEXT,
                why_hn TEXT, content_type TEXT, level TEXT, shelf_life TEXT,
                primary_topic TEXT, tags TEXT, categories TEXT, quote TEXT, hn TEXT,
                score REAL, hn_recommenders INTEGER, hn_mentions INTEGER,
                hn_rec_months INTEGER, hn_strong_recs INTEGER, hn_first_year INTEGER,
                hn_last_year INTEGER, duration_seconds INTEGER,
                duration_live INTEGER NOT NULL DEFAULT 0,
                duration_missing INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE mentions (
                hn_comment_id TEXT, hn_url TEXT, vid TEXT, author TEXT, month TEXT,
                story_title TEXT, stance TEXT, why TEXT, quote TEXT, text TEXT
            );
            CREATE TABLE related (vid TEXT, related_vid TEXT, shared_recommenders INTEGER);
            CREATE VIRTUAL TABLE video_fts USING fts5(
                vid UNINDEXED, title, channel, summary, why_hn, primary_topic, tags, categories
            );
        """)
        vid = "abcdefghijk"
        title = "A valid catalogue item"
        channel = "DevVault Test"
        tags = '["python"]'
        categories = '[{"id":"python","name":"Python","area":"engineering"}]'
        hn = '{"recommenders":3}'
        conn.execute(
            """INSERT INTO videos
            (vid,url,title,channel,tags,categories,hn,shelf_life,content_type,level,score)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (vid, f"https://www.youtube.com/watch?v={vid}", title, channel,
             tags, categories, hn, "evergreen", "talk", "general", 1.0),
        )
        conn.execute(
            "INSERT INTO video_fts VALUES (?,?,?,?,?,?,?,?)",
            (vid, title, channel, "", "", "python", tags, categories),
        )
    return "abcdefghijk"


def test_catalogue_audit_accepts_consistent_database(tmp_path):
    database = tmp_path / "catalogue.db"
    make_catalogue(database)

    errors, warnings, metrics = audit_database(database)

    assert errors == []
    assert warnings == []
    assert metrics["videos"] == 1
    assert metrics["missing_fts_rows"] == 0
    assert metrics["orphan_fts_rows"] == 0


def test_catalogue_audit_detects_malformed_metadata_and_self_edges(tmp_path):
    database = tmp_path / "catalogue.db"
    vid = make_catalogue(database)
    with sqlite3.connect(database) as conn:
        conn.execute("UPDATE videos SET tags='not-json' WHERE vid=?", (vid,))
        conn.execute("INSERT INTO related VALUES (?,?,?)", (vid, vid, 1))

    errors, _, _ = audit_database(database)

    assert any("Malformed tags JSON" in error for error in errors)
    assert any("related edges" in error for error in errors)
