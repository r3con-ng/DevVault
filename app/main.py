from __future__ import annotations

import json
import os
import sqlite3
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.catalogue_runtime import database_path, taxonomy_path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("DEVVAULT_DATA_DIR", ROOT.parent / "hackertube-data"))
DB_PATH = Path(os.environ.get("DEVVAULT_DB_PATH", ROOT / "data" / "devvault.db"))
STATIC_DIR = ROOT / "static"
EMBED_PATH = DATA_DIR / "embeddings.npy"
IDS_PATH = DATA_DIR / "embedding_ids.json"

app = FastAPI(title="DevVault", version="1.1.0", description="Independent, community-curated developer video discovery and learning")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
    response.headers.setdefault("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' https://i.ytimg.com data:; frame-src https://www.youtube-nocookie.com; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'")
    return response


def db() -> sqlite3.Connection:
    path = database_path(DB_PATH)
    if not path.exists():
        raise RuntimeError(
            "Database not found. Run scripts/import_data.py locally or configure "
            "DEVVAULT_CATALOGUE_BLOB_URL and BLOB_READ_WRITE_TOKEN on Vercel."
        )
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


def decode(row: sqlite3.Row) -> dict[str, Any]:
    item = dict(row)
    for key in ("tags", "categories", "hn", "quote"):
        if item.get(key):
            item[key] = json.loads(item[key])
    return item


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "pages" / "index.html")


def _page(name: str):
    return FileResponse(STATIC_DIR / "pages" / name)


@app.get("/browse")
def browse_page():
    return _page("browse.html")


@app.get("/daily")
def daily_page():
    return _page("daily.html")


@app.get("/for-you")
def for_you_page():
    return _page("for-you.html")


@app.get("/evergreen")
def evergreen_page():
    return _page("evergreen.html")


@app.get("/progress")
def progress_page():
    return _page("progress.html")


@app.get("/watched")
def watched_page():
    return _page("watched.html")


@app.get("/categories")
def categories_page():
    return _page("categories.html")


@app.get("/liked")
def liked_page():
    return _page("liked.html")


@app.get("/history")
def history_page():
    return _page("history.html")


@app.get("/later")
def later_page():
    return _page("later.html")


@app.get("/playlists")
def playlists_page():
    return _page("playlists.html")


@app.get("/settings")
def settings_page():
    return _page("settings.html")


@app.get("/about")
def about_page():
    return _page("about.html")


@app.get("/watch/{vid}")
def watch_page(vid: str):
    if len(vid) != 11 or not all(ch.isalnum() or ch in "_-" for ch in vid):
        raise HTTPException(404, "Invalid video ID")
    return _page("watch.html")


@app.get("/api/health")
def health():
    with db() as conn:
        count = conn.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
    return {"status": "ok", "videos": count, "semantic_vectors": EMBED_PATH.is_file() and IDS_PATH.is_file()}


@app.get("/api/feed")
def feed(
    sort: str = Query("score", pattern="^(score|recent|evergreen)$"),
    area: str | None = None,
    category: str | None = None,
    content_type: str | None = None,
    duration_bucket: str | None = None,
    limit: int = Query(24, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    clauses, params = [], []
    if area:
        clauses.append("categories LIKE ?")
        params.append(f'%"area":"{area}"%')
    if category:
        clauses.append("categories LIKE ?")
        params.append(f'%"id":"{category}"%')
    if content_type:
        clauses.append("content_type = ?")
        params.append(content_type)
    clauses.append("shelf_life != 'news'")
    duration = _duration_clause(duration_bucket)
    if duration:
        clauses.append(duration[0])
        params.extend(duration[1])
    order = "score DESC, hn_recommenders DESC" if sort == "score" else (
        "hn_last_year DESC, score DESC" if sort == "recent" else
        "CASE shelf_life WHEN 'evergreen' THEN 0 ELSE 1 END, score DESC"
    )
    where = " WHERE " + " AND ".join(clauses)
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM videos" + where, params).fetchone()[0]
        rows = conn.execute("SELECT * FROM videos" + where + f" ORDER BY {order} LIMIT ? OFFSET ?", [*params, limit, offset]).fetchall()
    return {"items": [decode(r) for r in rows], "total": total, "limit": limit, "offset": offset}


def _duration_clause(bucket: str | None):
    ranges = {"under-10": (0, 600), "10-20": (600, 1200), "20-45": (1200, 2700), "45-90": (2700, 5400), "90-plus": (5400, None)}
    if not bucket: return None
    if bucket not in ranges: raise HTTPException(422, "Unknown duration bucket")
    low, high = ranges[bucket]
    if high is None: return ("duration_seconds >= ?", [low])
    return ("duration_seconds >= ? AND duration_seconds < ?", [low, high])


def _daily_hash(value: str) -> int:
    result = 0x811C9DC5
    for char in value:
        result ^= ord(char); result = (result * 0x01000193) & 0xFFFFFFFF
    result ^= result >> 16; result = (result * 0x85EBCA6B) & 0xFFFFFFFF
    result ^= result >> 13; result = (result * 0xC2B2AE35) & 0xFFFFFFFF
    result ^= result >> 16
    return result & 0xFFFFFFFF


def _daily_order(rows: list[sqlite3.Row], day: str) -> list[dict[str, Any]]:
    pool = [decode(row) for row in rows]
    for video in pool:
        unit = (_daily_hash("dv:" + day + ":" + video["vid"]) + 0.5) / 4294967296
        weight = 1 + max(float(video.get("score") or 0.5), 0.5) ** 1.5
        video["_daily_rank"] = unit ** (1 / weight)
    pool.sort(key=lambda item: (item["_daily_rank"], float(item.get("score") or 0), item["vid"]), reverse=True)
    ordered, remaining = [], pool
    while remaining:
        count = min(12, len(remaining))
        area_of = lambda v: (v.get("categories") or [{}])[0].get("area", "")
        category_of = lambda v: (v.get("categories") or [{}])[0].get("id", "")
        area_count = max(1, len({area_of(v) for v in remaining}))
        category_count = max(1, len({category_of(v) for v in remaining}))
        channel_count = max(1, len({v.get("channel") for v in remaining}))
        area_quota = max(2, (count + min(8, area_count) - 1) // min(8, area_count))
        category_quota = max(2, (count + min(10, category_count) - 1) // min(10, category_count))
        channel_quota = max(1, (count + channel_count - 1) // channel_count)
        picked, areas, categories, channels = [], {}, {}, {}
        for video in remaining:
            if len(picked) >= count: break
            area, category, channel = area_of(video), category_of(video), video.get("channel")
            if areas.get(area, 0) >= area_quota or categories.get(category, 0) >= category_quota or channels.get(channel, 0) >= channel_quota: continue
            picked.append(video)
            areas[area] = areas.get(area, 0) + 1
            categories[category] = categories.get(category, 0) + 1
            channels[channel] = channels.get(channel, 0) + 1
        if len(picked) < count:
            chosen = {v["vid"] for v in picked}
            picked.extend(v for v in remaining if v["vid"] not in chosen and len(picked) < count)
        chosen = {v["vid"] for v in picked}
        ordered.extend(picked)
        remaining = [v for v in remaining if v["vid"] not in chosen]
    for video in ordered: video.pop("_daily_rank", None)
    return ordered


@app.get("/api/daily")
def daily(
    day: str = Query(default_factory=lambda: date.today().isoformat(), min_length=10, max_length=10),
    area: str | None = None, category: str | None = None, content_type: str | None = None,
    duration_bucket: str | None = None, limit: int = Query(24, ge=1, le=100), offset: int = Query(0, ge=0),
):
    try: date.fromisoformat(day)
    except ValueError: raise HTTPException(422, "day must use YYYY-MM-DD")
    clauses, params = ["shelf_life != 'news'"], []
    if area: clauses.append("categories LIKE ?"); params.append('%"area":"' + area + '"%')
    if category: clauses.append("categories LIKE ?"); params.append('%"id":"' + category + '"%')
    if content_type: clauses.append("content_type = ?"); params.append(content_type)
    duration = _duration_clause(duration_bucket)
    if duration: clauses.append(duration[0]); params.extend(duration[1])
    with db() as conn: rows = conn.execute("SELECT * FROM videos WHERE " + " AND ".join(clauses), params).fetchall()
    ordered = _daily_order(rows, day)
    return {"items": ordered[offset:offset + limit], "total": len(ordered), "day": day, "limit": limit, "offset": offset,
            "strategy": "date-seeded weighted ranking with topic/channel diversity"}


@lru_cache(maxsize=1)
def local_query_encoder():
    from fastembed import TextEmbedding
    model_name = os.environ.get("DEVVAULT_EMBED_MODEL", "BAAI/bge-small-en-v1.5")
    cache_dir = Path(os.environ.get("DEVVAULT_MODEL_CACHE", Path.home() / ".cache" / "devvault" / "fastembed"))
    marker = cache_dir / "devvault-semantic-ready.json"
    if not marker.is_file():
        raise FileNotFoundError("Run scripts/setup_semantic_search.py to cache the local model first")
    metadata = json.loads(marker.read_text(encoding="utf-8"))
    if metadata.get("model") != model_name or not all((cache_dir / name).is_file() for name in metadata.get("files", [])):
        raise FileNotFoundError("The local embedding model cache is incomplete; run the setup script again")
    # FastEmbed uses ONNX Runtime on CPU; no PyTorch or CUDA download is needed.
    return TextEmbedding(model_name=model_name, cache_dir=str(cache_dir))


def semantic_query_results(query: str, content_type: str | None = None, duration_bucket: str | None = None, top_k: int = 300):
    """Embed a query with the cached FastEmbed ONNX model and rank supplied vectors."""
    if not EMBED_PATH.is_file() or not IDS_PATH.is_file():
        return [], "embeddings_unavailable"
    try:
        import numpy as np
        encoder = local_query_encoder()
        vector = np.asarray(next(encoder.embed([query])), dtype=np.float32)
        vector /= max(float(np.linalg.norm(vector)), 1e-12)
        matrix = np.load(EMBED_PATH, mmap_mode="r")
        ids = json.loads(IDS_PATH.read_text(encoding="utf-8"))
        if matrix.ndim != 2 or matrix.shape[0] != len(ids) or matrix.shape[1] != vector.shape[0]:
            return [], "embedding_dimension_mismatch"
        scores = np.asarray(matrix @ vector, dtype=np.float32)
        order = np.argsort(-scores)[:top_k]
        candidates = [(ids[int(i)], float(scores[int(i)])) for i in order if float(scores[int(i)]) > 0]
        if content_type or duration_bucket:
            filters, values = [], []
            if content_type:
                filters.append("content_type = ?")
                values.append(content_type)
            duration = _duration_clause(duration_bucket)
            if duration:
                filters.append(duration[0])
                values.extend(duration[1])
            with db() as conn:
                allowed = {r[0] for r in conn.execute("SELECT vid FROM videos WHERE " + " AND ".join(filters), values)}
            candidates = [item for item in candidates if item[0] in allowed]
        return candidates, "local_fastembed_onnx"
    except ImportError:
        return [], "semantic_dependencies_missing"
    except FileNotFoundError:
        return [], "local_model_not_cached"
    except (OSError, ValueError, RuntimeError, KeyError):
        return [], "local_model_unavailable"


@app.get("/api/search")
def search(q: str = Query(..., min_length=1, max_length=200), limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0), content_type: str | None = None, duration_bucket: str | None = None, sort: str = Query("relevance", pattern="^(relevance|community)$"), mode: str = Query("hybrid", pattern="^(lexical|hybrid)$")):
    query = " ".join(q.strip().split())
    if not query:
        return {"items": [], "total": 0, "mode_used": "lexical"}
    terms = [t for t in query.replace('"', " ").split() if any(ch.isalnum() for ch in t)]
    fts_query = " AND ".join('"' + t.replace('"', '""') + '"' for t in terms)
    filter_parts, filter_values = [], []
    if content_type:
        filter_parts.append("v.content_type = ?")
        filter_values.append(content_type)
    duration = _duration_clause(duration_bucket)
    if duration:
        filter_parts.append("v." + duration[0])
        filter_values.extend(duration[1])
    filter_sql = (" AND " + " AND ".join(filter_parts)) if filter_parts else ""
    query_params = (fts_query, *filter_values)
    with db() as conn:
        lexical_rows = []
        try:
            if fts_query:
                total = conn.execute("SELECT COUNT(*) FROM video_fts JOIN videos v ON v.vid=video_fts.vid WHERE video_fts MATCH ?" + filter_sql, query_params).fetchone()[0]
                order_sql = "v.hn_recommenders DESC, v.score DESC, rank ASC" if sort == "community" else "rank ASC, v.hn_recommenders DESC, v.score DESC"
                lexical_rows = conn.execute("SELECT v.*, bm25(video_fts) AS rank FROM video_fts JOIN videos v ON v.vid=video_fts.vid WHERE video_fts MATCH ?" + filter_sql + " ORDER BY " + order_sql + " LIMIT 500", query_params).fetchall()
            else:
                total = 0
        except sqlite3.OperationalError:
            total = 0
        if not lexical_rows and len(query) >= 2:
            pattern = f"%{query}%"
            where = "(title LIKE ? OR channel LIKE ? OR summary LIKE ? OR primary_topic LIKE ?)" + (" AND content_type=?" if content_type else "")
            params = [pattern] * 4 + ([content_type] if content_type else [])
            if duration:
                where += " AND " + duration[0]
                params.extend(duration[1])
            lexical_rows = conn.execute("SELECT * FROM videos WHERE " + where + " ORDER BY score DESC LIMIT 500", params).fetchall()
            total = conn.execute("SELECT COUNT(*) FROM videos WHERE " + where, params).fetchone()[0]
        lexical_ids = [r["vid"] for r in lexical_rows]
        semantic, semantic_status = semantic_query_results(query, content_type, duration_bucket) if mode == "hybrid" else ([], "not_requested")
        if mode == "hybrid" and semantic:
            # Reciprocal-rank fusion is robust to different lexical and cosine score scales.
            fused = {}
            semantic_scores = dict(semantic)
            for rank, vid in enumerate(lexical_ids, 1): fused[vid] = fused.get(vid, 0.0) + 1.0 / (60 + rank)
            for rank, (vid, _) in enumerate(semantic, 1): fused[vid] = fused.get(vid, 0.0) + 1.0 / (60 + rank)
            ranked_ids = sorted(fused, key=fused.get, reverse=True)
            by_id = {r["vid"]: r for r in lexical_rows}
            missing_ids = [vid for vid in ranked_ids if vid not in by_id]
            for start in range(0, len(missing_ids), 400):
                batch = missing_ids[start:start + 400]
                marks = ",".join("?" for _ in batch)
                extra = conn.execute("SELECT * FROM videos WHERE vid IN (" + marks + ")", batch).fetchall()
                by_id.update({r["vid"]: r for r in extra})
            selected = []
            for rank, vid in enumerate(ranked_ids):
                row = by_id.get(vid)
                if row is None: continue
                item = decode(row)
                item["search_score"] = round(fused[vid], 6)
                if vid in semantic_scores: item["semantic_score"] = round(semantic_scores[vid], 4)
                selected.append(item)
            items = selected[offset:offset + limit]
            return {"items": items, "total": len(selected), "query": query, "offset": offset, "mode_requested": mode, "mode_used": "hybrid", "semantic_status": semantic_status, "signals": ["sqlite_fts5", "local_query_embeddings"]}
        items = [decode(r) for r in lexical_rows[offset:offset + limit]]
        return {"items": items, "total": total, "query": query, "offset": offset, "mode_requested": mode, "mode_used": "lexical_fallback" if mode == "hybrid" else "lexical", "semantic_status": semantic_status, "signals": ["sqlite_fts5"]}


@app.get("/api/categories")
def categories():
    path = taxonomy_path(DATA_DIR / "taxonomy.json")
    with path.open(encoding="utf-8") as f:
        taxonomy = json.load(f)
    return taxonomy


@app.get("/api/video/{vid}")
def video(vid: str):
    with db() as conn:
        row = conn.execute("SELECT * FROM videos WHERE vid = ?", (vid,)).fetchone()
        if not row:
            raise HTTPException(404, "Video not found")
        mentions = conn.execute(
            """SELECT hn_comment_id, hn_url, author, month, story_title, stance, why, quote, text
               FROM mentions WHERE vid = ? ORDER BY month DESC LIMIT 20""", (vid,)
        ).fetchall()
        related = conn.execute("SELECT related_vid, shared_recommenders FROM related WHERE vid = ? ORDER BY shared_recommenders DESC", (vid,)).fetchall()
        related_items = []
        for item in related:
            target = conn.execute("SELECT vid, title, channel, summary, content_type, score, hn_recommenders, shelf_life FROM videos WHERE vid = ?", (item["related_vid"],)).fetchone()
            if target:
                related_items.append({**dict(target), "shared_recommenders": item["shared_recommenders"]})
    result = decode(row)
    result["mentions_detail"] = [dict(m) for m in mentions]
    result["related_items"] = related_items
    return result


@app.get("/api/similar/{vid}")
def similar(vid: str, limit: int = Query(12, ge=1, le=30)):
    if not EMBED_PATH.exists() or not IDS_PATH.exists():
        raise HTTPException(503, "Embedding files unavailable")
    try:
        import numpy as np
        ids = json.loads(IDS_PATH.read_text(encoding="utf-8"))
        if vid not in ids:
            raise HTTPException(404, "Video has no embedding")
        matrix = np.load(EMBED_PATH, mmap_mode="r")
        index = ids.index(vid)
        scores = np.asarray(matrix @ matrix[index], dtype=np.float32)
        order = np.argsort(-scores)
        picks = [(ids[int(i)], float(scores[int(i)])) for i in order if ids[int(i)] != vid][:limit]
        with db() as conn:
            result = []
            for target, score in picks:
                row = conn.execute("SELECT vid,title,channel,summary,content_type,score,hn_recommenders,shelf_life FROM videos WHERE vid=?", (target,)).fetchone()
                if row:
                    result.append({**dict(row), "similarity": round(score, 4)})
        return {"items": result}
    except ImportError:
        raise HTTPException(503, "Install NumPy to enable semantic similarity")


@app.get("/api/stats")
def stats():
    with db() as conn:
        row = conn.execute("""SELECT COUNT(*) videos,
            SUM(CASE WHEN shelf_life='evergreen' THEN 1 ELSE 0 END) evergreen,
            SUM(CASE WHEN hn_recommenders=0 THEN 1 ELSE 0 END) AS reference_count,
            SUM(CASE WHEN duration_seconds IS NOT NULL THEN 1 ELSE 0 END) AS duration_count
            FROM videos""").fetchone()
        mentions = conn.execute("SELECT COUNT(*) FROM mentions").fetchone()[0]
    return {**dict(row), "mentions": mentions}


@app.get("/favicon.ico")
def favicon():
    raise HTTPException(404)


# Curated learning paths are data-driven collections over the local catalogue.
PLAYLISTS = [
    {"slug":"software-foundations","title":"Software Engineering Foundations","description":"Programming languages, architecture, testing and the craft of building reliable software.","level":"Beginner → Advanced","terms":["programming","software architecture","testing","debugging","compiler","programming language"]},
    {"slug":"systems-and-performance","title":"Systems, Performance & Low-level Computing","description":"Understand computers closer to the metal: operating systems, memory, compilers and performance.","level":"Intermediate → Advanced","terms":["systems programming","operating systems","performance","memory","compiler","computer architecture"]},
    {"slug":"ai-and-machine-learning","title":"AI, Machine Learning & the Future","description":"Explore machine learning, neural networks, AI safety and the ideas shaping intelligent systems.","level":"All levels","terms":["artificial intelligence","machine learning","neural network","AI safety","deep learning"]},
    {"slug":"security-and-privacy","title":"Security, Privacy & the Web","description":"Security thinking, cryptography, privacy and the foundations of safer software.","level":"Intermediate","terms":["security","cryptography","privacy","hacking","web security","encryption"]},
    {"slug":"data-and-the-internet","title":"Data, Networks & the Internet","description":"How data systems, networks, databases and the internet work under the hood.","level":"All levels","terms":["database","network","internet","distributed systems","data structures","protocol"]},
    {"slug":"design-and-human-computing","title":"Design, Creativity & Human-Computer Interaction","description":"The human side of technology: interface design, usability, creativity and product thinking.","level":"All levels","terms":["design","user interface","human computer interaction","usability","creativity"]}
]


def playlist_items(slug: str, limit: int = 24):
    playlist = next((p for p in PLAYLISTS if p["slug"] == slug), None)
    if not playlist:
        raise HTTPException(404, "Learning path not found")
    clauses = []
    params = []
    for term in playlist["terms"]:
        pattern = f"%{term.lower()}%"
        clauses.append("(lower(title) LIKE ? OR lower(summary) LIKE ? OR lower(primary_topic) LIKE ? OR lower(tags) LIKE ? OR lower(categories) LIKE ?)")
        params.extend([pattern] * 5)
    where = " OR ".join(clauses)
    with db() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM videos WHERE shelf_life != 'news' AND ({where})", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM videos WHERE shelf_life != 'news' AND ({where}) ORDER BY score DESC, hn_recommenders DESC LIMIT ?",
            [*params, limit],
        ).fetchall()
    return playlist, [decode(row) for row in rows], total


@app.get("/api/playlists")
def playlists():
    result = []
    for item in PLAYLISTS:
        _, videos, total = playlist_items(item["slug"], 1)
        result.append({**item, "video_count": total, "featured": videos[0] if videos else None})
    return {"items": result}


@app.get("/api/playlists/{slug}")
def playlist_detail(slug: str, limit: int = Query(60, ge=1, le=100)):
    playlist, items, total = playlist_items(slug, limit)
    return {**playlist, "items": items, "total": total}


@app.get("/api/recommendations")
def recommendations(
    seeds: str = Query("", max_length=12000, description="Comma-separated video IDs from the local library"),
    limit: int = Query(24, ge=1, le=60),
    offset: int = Query(0, ge=0),
):
    """Local-first recommendations from co-recommendation edges and supplied embeddings."""
    seed_ids = list(dict.fromkeys(x.strip() for x in seeds.split(",") if x.strip()))[:100]
    if not seed_ids:
        return {"items": [], "total": 0, "offset": offset, "signals": []}

    scores: dict[str, float] = {}
    reasons: dict[str, str] = {}
    placeholders = ",".join("?" for _ in seed_ids)
    with db() as conn:
        # Shared Hacker News recommenders are the strongest explainable signal.
        rows = conn.execute(
            f"""SELECT related_vid, SUM(shared_recommenders) AS weight, COUNT(*) AS overlap
                FROM related WHERE vid IN ({placeholders})
                GROUP BY related_vid ORDER BY weight DESC LIMIT 400""",
            seed_ids,
        ).fetchall()
        for row in rows:
            vid = row["related_vid"]
            if vid not in seed_ids:
                scores[vid] = scores.get(vid, 0.0) + float(row["weight"]) * 2.0 + int(row["overlap"]) * 3.0
                reasons[vid] = "Recommended by people who also recommended videos in your library"

        # Add supplied vector similarity when available; no external model/API is used.
        semantic_used = False
        if EMBED_PATH.exists() and IDS_PATH.exists():
            try:
                import numpy as np
                ids = json.loads(IDS_PATH.read_text(encoding="utf-8"))
                positions = {vid: i for i, vid in enumerate(ids)}
                seed_positions = [positions[v] for v in seed_ids if v in positions]
                if seed_positions:
                    matrix = np.load(EMBED_PATH, mmap_mode="r")
                    profile = np.asarray(matrix[seed_positions].mean(axis=0), dtype=np.float32)
                    norm = float(np.linalg.norm(profile))
                    if norm:
                        profile /= norm
                        sims = np.asarray(matrix @ profile, dtype=np.float32)
                        for i in np.argsort(-sims)[:250]:
                            vid = ids[int(i)]
                            if vid not in seed_ids and float(sims[int(i)]) > 0:
                                scores[vid] = scores.get(vid, 0.0) + float(sims[int(i)]) * 20.0
                                reasons.setdefault(vid, "Similar to topics in your liked, watched or saved videos")
                        semantic_used = True
            except (ImportError, ValueError, OSError, KeyError):
                pass

        ranked = sorted(scores, key=scores.get, reverse=True)
        all_items = []
        if ranked:
            marks = ",".join("?" for _ in ranked)
            rows = conn.execute(
                f"""SELECT * FROM videos WHERE vid IN ({marks}) AND shelf_life != 'news'""",
                ranked,
            ).fetchall()
            by_id = {r["vid"]: decode(r) for r in rows}
            for vid in ranked:
                if vid in by_id:
                    item = by_id[vid]
                    item["recommendation_score"] = round(scores[vid], 3)
                    item["recommendation_reason"] = reasons.get(vid, "Related to your library")
                    all_items.append(item)
        items = all_items[offset:offset + limit]
    return {"items": items, "total": len(all_items), "offset": offset, "signals": ["shared_hn_recommenders"] + (["provided_embeddings"] if semantic_used else [])}


@app.get("/api/learning-paths/progress")
def learning_path_progress(completed: str = Query("", max_length=12000)):
    """Calculate per-path completion from locally completed video IDs."""
    completed_ids = list(dict.fromkeys(x.strip() for x in completed.split(",") if x.strip()))[:300]
    results = []
    for path in PLAYLISTS:
        clauses, params = [], []
        for term in path["terms"]:
            pattern = f"%{term.lower()}%"
            clauses.append("(lower(title) LIKE ? OR lower(summary) LIKE ? OR lower(primary_topic) LIKE ? OR lower(tags) LIKE ? OR lower(categories) LIKE ?)")
            params.extend([pattern] * 5)
        where = " OR ".join(clauses)
        with db() as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM videos WHERE shelf_life != 'news' AND ({where})", params).fetchone()[0]
            if completed_ids:
                marks = ",".join("?" for _ in completed_ids)
                done = conn.execute(f"SELECT COUNT(*) FROM videos WHERE shelf_life != 'news' AND vid IN ({marks}) AND ({where})", [*completed_ids, *params]).fetchone()[0]
            else:
                done = 0
        results.append({"slug": path["slug"], "title": path["title"], "total": total, "completed": done, "percent": max(1, round(done / total * 100)) if done and total else 0})
    return {"items": results, "completed_count": len(completed_ids)}
