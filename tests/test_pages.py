from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_each_primary_section_has_its_own_html_page():
    pages = {
        "/": "home",
        "/browse": "browse",
        "/daily": "daily",
        "/for-you": "for-you",
        "/evergreen": "evergreen",
        "/progress": "progress",
        "/watched": "watched",
        "/categories": "categories",
        "/liked": "liked",
        "/history": "history",
        "/later": "later",
        "/playlists": "playlists",
        "/settings": "settings",
        "/about": "about",
        "/watch/testvideo01": "watch",
    }
    for route, page_name in pages.items():
        response = client.get(route)
        assert response.status_code == 200, route
        assert response.headers["content-type"].startswith("text/html")
        assert f'data-page="{page_name}"'.encode() in response.content


def test_all_pages_load_the_shared_reference_ui_assets():
    for asset in ("/static/reference.css", "/static/multipage.css", "/static/multipage.js"):
        response = client.get(asset)
        assert response.status_code == 200, asset
        assert response.content


def test_watch_page_rejects_malformed_video_ids():
    assert client.get("/watch/not-valid").status_code == 404


def test_search_results_use_a_dedicated_list_layout_and_empty_states():
    script = client.get("/static/multipage.js").text
    assert "function searchCard(v)" in script
    assert 'root.className=searchMode?"results":"grid"' in script
    assert "function emptyState(" in script


def test_library_requests_are_batched():
    script = client.get("/static/multipage.js").text
    assert "for(let i=0;i<ids.length;i+=12)" in script


def test_page_templates_have_shared_navigation_and_branding():
    for route in ("/", "/liked", "/history", "/later", "/categories", "/settings"):
        response = client.get(route)
        assert b"DevVault" in response.content
        assert b'data-nav="liked"' in response.content
        assert b'data-nav="history"' in response.content
        assert b'data-nav="later"' in response.content
        assert b'data-nav="categories"' in response.content


def test_all_pages_have_an_explicitly_named_global_search_control():
    from pathlib import Path

    for page in Path("static/pages").glob("*.html"):
        source = page.read_text(encoding="utf-8")
        assert 'id="search-input"' in source, page.name
        assert 'aria-label="Search videos, topics and channels"' in source, page.name


def test_light_and_dark_theme_accents_have_contrast_safe_values():
    css = client.get("/static/multipage.css").text
    assert ":root{--accent:#a94300}" in css
    assert ':root[data-theme="dark"]{--accent:#ff965c}' in css


def test_primary_page_titles_use_level_one_headings():
    from pathlib import Path

    for page in Path("static/pages").glob("*.html"):
        if page.name == "watch.html":
            continue  # The video title is rendered as the page H1 after the API response.
        source = page.read_text(encoding="utf-8")
        assert "<h1" in source, page.name


def test_watch_page_sections_use_level_two_headings():
    script = client.get("/static/multipage.js").text
    assert '<section class="watch-section"><h2>Study notes</h2>' in script
    assert '<section class="watch-section"><h2>Transcript & chapters</h2>' in script


def test_every_page_has_a_keyboard_skip_link():
    from pathlib import Path

    for page in Path("static/pages").glob("*.html"):
        source = page.read_text(encoding="utf-8")
        assert '<a class="skip-link" href="#view">Skip to content</a>' in source, page.name


def test_brand_mark_and_favicon_are_shared_across_all_pages():
    from pathlib import Path

    for page in Path("static/pages").glob("*.html"):
        source = page.read_text(encoding="utf-8")
        assert 'href="/static/favicon.svg"' in source, page.name
        assert 'src="/static/devvault-mark.svg"' in source, page.name
        assert 'aria-label="DevVault home"' in source, page.name

    assert client.get("/static/favicon.svg").status_code == 200
    assert client.get("/static/devvault-mark.svg").status_code == 200


def test_navigation_icons_are_hidden_from_assistive_technology():
    from pathlib import Path

    for page in Path("static/pages").glob("*.html"):
        source = page.read_text(encoding="utf-8")
        assert '<span class="nav-icon" aria-hidden="true">' in source, page.name
        assert 'aria-controls="side"' in source, page.name


def test_search_placeholder_matches_its_accessible_name():
    from pathlib import Path

    for page in Path("static/pages").glob("*.html"):
        source = page.read_text(encoding="utf-8")
        assert 'aria-label="Search videos, topics and channels"' in source, page.name
        assert 'placeholder="Search videos, topics and channels"' in source, page.name


def test_dark_theme_primary_ctas_use_a_contrast_safe_foreground():
    css = client.get("/static/multipage.css").text
    assert ':root[data-theme="dark"] .hero-links .pill:first-child' in css
    assert ':root[data-theme="dark"] .empty-state .pill{color:#17100b}' in css


def test_video_study_fields_have_descriptive_accessible_names():
    script = client.get("/static/multipage.js").text
    assert 'aria-label="Study notes for this video"' in script
    assert 'aria-describedby="notes-help"' in script
    assert 'aria-label="Transcript with timestamps for this video"' in script
    assert 'aria-describedby="transcript-help"' in script
    assert 'id="notes-status" class="sub" role="status" aria-live="polite"' in script
