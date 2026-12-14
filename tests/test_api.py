from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_imported_catalogue():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["videos"] > 0


def test_feed_paginates_without_duplicate_ids():
    first = client.get("/api/feed", params={"limit": 5, "offset": 0}).json()
    second = client.get("/api/feed", params={"limit": 5, "offset": 5}).json()
    assert len(first["items"]) == 5
    assert len(second["items"]) == 5
    assert not ({v["vid"] for v in first["items"]} & {v["vid"] for v in second["items"]})


def test_search_returns_matching_results():
    response = client.get("/api/search", params={"q": "transformers", "limit": 10})
    assert response.status_code == 200
    assert response.json()["total"] > 0
    assert response.json()["items"]


def test_playlists_have_real_catalogue_items():
    response = client.get("/api/playlists")
    assert response.status_code == 200
    playlists = response.json()["items"]
    assert len(playlists) >= 5
    assert all(item["slug"] and item["video_count"] >= 0 for item in playlists)
    detail = client.get("/api/playlists/software-foundations")
    assert detail.status_code == 200
    assert detail.json()["items"]


def test_unknown_playlist_returns_404():
    assert client.get("/api/playlists/not-a-real-path").status_code == 404


def test_unknown_video_returns_404():
    assert client.get("/api/video/not-a-real-video").status_code == 404


def test_recommendations_empty_seed_is_safe():
    response = client.get("/api/recommendations")
    assert response.status_code == 200
    assert response.json()["items"] == []


def test_recommendations_exclude_seed_video():
    import sqlite3
    from app.main import DB_PATH

    with sqlite3.connect(DB_PATH) as conn:
        seed = conn.execute("SELECT vid FROM videos LIMIT 1").fetchone()[0]
    response = client.get("/api/recommendations", params={"seeds": seed, "limit": 5})
    assert response.status_code == 200
    assert all(item["vid"] != seed for item in response.json()["items"])


def test_learning_path_progress_shape():
    response = client.get("/api/learning-paths/progress")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 5
    assert all(0 <= item["percent"] <= 100 for item in items)


def test_learning_path_progress_counts_completed_seed():
    import sqlite3
    from app.main import DB_PATH, PLAYLISTS, playlist_items

    _, videos, _ = playlist_items(PLAYLISTS[0]["slug"], 1)
    assert videos
    response = client.get("/api/learning-paths/progress", params={"completed": videos[0]["vid"]})
    assert response.status_code == 200
    first = response.json()["items"][0]
    assert first["completed"] == 1


def test_search_can_filter_by_content_type():
    response = client.get("/api/search", params={"q": "python", "content_type": "tutorial", "limit": 10})
    assert response.status_code == 200
    assert all(item["content_type"] == "tutorial" for item in response.json()["items"])


def test_hybrid_search_reports_safe_lexical_fallback_without_optional_model():
    response = client.get("/api/search", params={"q": "machine learning", "mode": "hybrid", "limit": 5})
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode_requested"] == "hybrid"
    assert payload["mode_used"] in {"hybrid", "lexical_fallback"}
    assert payload["items"]


def test_lexical_search_mode_is_explicit():
    response = client.get("/api/search", params={"q": "transformers", "mode": "lexical", "limit": 5})
    assert response.status_code == 200
    assert response.json()["mode_used"] == "lexical"


def test_security_headers_are_present():
    response = client.get("/api/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_search_rejects_invalid_mode_and_oversized_query():
    assert client.get("/api/search", params={"q": "python", "mode": "remote"}).status_code == 422
    assert client.get("/api/search", params={"q": "x" * 201}).status_code == 422
