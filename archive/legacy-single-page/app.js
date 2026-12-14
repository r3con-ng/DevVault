const $ = (selector) => document.querySelector(selector);
const state = { view: "home", sort: "score", lengthBucket: "", searchType: "", searchMode: "hybrid", offset: 0, limit: 24, total: 0, query: "", category: null, area: null, busy: false };
let dialogReturnFocus = null;
const store = {
  get(key) { try { return JSON.parse(localStorage.getItem("dv-" + key) || "[]"); } catch { return []; } },
  set(key, value) { localStorage.setItem("dv-" + key, JSON.stringify(value)); },
  add(key, id) { const values = this.get(key).filter(x => x !== id); values.unshift(id); this.set(key, values.slice(0, 300)); },
  remove(key, id) { this.set(key, this.get(key).filter(x => x !== id)); }
};
const escapeHTML = (value = "") => String(value).replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c]));
const number = value => new Intl.NumberFormat().format(value || 0);
const imageURL = vid => "https://i.ytimg.com/vi/" + encodeURIComponent(vid) + "/hq2.jpg";
const safeExternalURL = value => { try { const url = new URL(String(value || "")); return url.protocol === "https:" ? url.href : ""; } catch { return ""; } };

async function api(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error((await response.json().catch(() => ({}))).detail || "Request failed");
  return response.json();
}
function videoCard(v) {
  const liked = store.get("liked").includes(v.vid);
  const later = store.get("later").includes(v.vid);
  const watched = store.get("watched").includes(v.vid);
  const duration = Number(v.duration_seconds) > 0 ? '<span class="dot">' + Math.floor(v.duration_seconds / 60) + ' min</span>' : "";
  const reason = v.recommendation_reason || v.why_hn || v.summary || "";
  return `<article class="video-card" data-vid="${escapeHTML(v.vid)}" data-reason="${escapeHTML(v.recommendation_reason || "")}">
    <div class="thumb-wrap">
      <button class="thumb-open" data-open="${escapeHTML(v.vid)}" aria-label="Play video: ${escapeHTML(v.title)}"><img class="thumb" src="${imageURL(v.vid)}" loading="lazy" alt=""></button>
      <span class="thumb-ribbon">${watched ? "✓ WATCHED" : number(v.hn_recommenders) + " HN RECOMMENDATIONS"}</span>
      <button class="thumb-save" data-action="later" data-id="${escapeHTML(v.vid)}" aria-label="Save to Watch Later" aria-pressed="${later}">${later ? "✓" : "+"}</button>
    </div>
    <div class="card-body">
      <h3 class="card-title"><button class="card-open" data-open="${escapeHTML(v.vid)}" aria-label="Open video: ${escapeHTML(v.title)}">${escapeHTML(v.title)}</button></h3>
      <div class="card-channel">${escapeHTML(v.channel || "Unknown channel")}</div>
      <div class="card-meta"><span>${number(v.hn_recommenders)} HN recommenders</span><span class="dot">${escapeHTML(v.content_type || "video")}</span><span class="dot">${escapeHTML(v.shelf_life || "")}</span>${duration}</div>
      <div class="card-reason">${escapeHTML(reason)}</div>
      <div class="card-actions">
        <button class="small-action" data-action="like" data-id="${escapeHTML(v.vid)}" aria-pressed="${liked}">${liked ? "♥ Liked" : "♡ Like"}</button>
        <button class="small-action" data-action="watched" data-id="${escapeHTML(v.vid)}" aria-pressed="${watched}">${watched ? "✓ Watched" : "Mark watched"}</button>
      </div>
    </div>
  </article>`;
}
function bindCards(root = document) {
  root.querySelectorAll(".thumb").forEach(img => img.addEventListener("error", () => { const fallback = document.createElement("div"); fallback.className = "thumb-fallback"; fallback.textContent = "Thumbnail unavailable"; img.replaceWith(fallback); }, {once:true}));
  root.querySelectorAll("[data-open]").forEach(el => el.addEventListener("click", () => openVideo(el.dataset.open, el.closest(".video-card")?.dataset.reason || "")));
  root.querySelectorAll("[data-action]").forEach(el => el.addEventListener("click", event => {
    event.stopPropagation();
    const action = el.dataset.action;
    const key = action === "like" ? "liked" : action === "watched" ? "watched" : "later";
    const list = store.get(key);
    if (list.includes(el.dataset.id)) store.remove(key, el.dataset.id); else store.add(key, el.dataset.id);
    const active = store.get(key).includes(el.dataset.id);
    el.textContent = action === "like" ? (active ? "♥ Liked" : "♡ Like") : action === "watched" ? (active ? "✓ Watched" : "Mark watched") : (active ? "✓" : "+");
    el.setAttribute("aria-pressed", String(active));
    if (action === "later") el.setAttribute("aria-label", active ? "Remove from Watch Later" : "Save to Watch Later");
    if (state.view === "watched" || $("#hide-watched")?.checked) loadFeed();
  }));
}
async function loadStats() {
  const s = await api("/api/stats");
  $("#length-select").disabled = !(s.duration_count > 0);
  $("#length-select").title = s.duration_count > 0 ? (number(s.duration_count) + " videos have duration metadata") : "Run scripts/fetch_durations.py to enable length filters";
  $("#stats-strip").innerHTML = `<span><strong>${number(s.videos)}</strong> videos</span><span><strong>${number(s.mentions)}</strong> HN mentions</span><span><strong>150</strong> topics</span><span><strong>${number(s.evergreen)}</strong> evergreen</span>`;
}
async function loadFeed(reset = true) {
  if (state.busy) return;
  state.busy = true;
  if (reset) { state.offset = 0; $("#video-grid").innerHTML = ""; }
  $("#status").textContent = "Loading videos…";
  try {
    let data;
    if (["liked", "later", "history", "watched"].includes(state.view)) {
      const key = state.view === "liked" ? "liked" : state.view === "later" ? "later" : state.view;
      const ids = store.get(key);
      const results = await Promise.all(ids.slice(state.offset, state.offset + state.limit).map(id => api("/api/video/" + encodeURIComponent(id)).catch(() => null)));
      data = { items: results.filter(Boolean), total: ids.length };
    } else if (state.view === "personalized") {
      const seeds = [...new Set([...store.get("liked"), ...store.get("watched"), ...store.get("later")])].slice(0, 100);
      data = seeds.length ? await api("/api/recommendations?seeds=" + encodeURIComponent(seeds.join(",")) + "&limit=" + state.limit + "&offset=" + state.offset) : { items: [], total: 0, offset: state.offset };
      $("#section-subtitle").textContent = seeds.length ? "Based on your liked, watched and saved videos · local recommendations." : "Like, save or complete a few videos to personalise this feed.";
    } else if (state.view === "daily") {
      const now = new Date();
      const localDay = now.getFullYear() + "-" + String(now.getMonth() + 1).padStart(2, "0") + "-" + String(now.getDate()).padStart(2, "0");
      const params = new URLSearchParams({ day: localDay, limit: state.limit, offset: state.offset });
      if (state.category) params.set("category", state.category);
      if (state.area) params.set("area", state.area);
      if (state.searchType) params.set("content_type", state.searchType);
      if (state.lengthBucket) params.set("duration_bucket", state.lengthBucket);
      data = await api("/api/daily?" + params);
      $("#section-subtitle").textContent = "Today’s curated mix · " + new Intl.DateTimeFormat(undefined, {dateStyle: "long"}).format(now) + " · refreshes each local day.";
    } else if (state.query) {
      const searchParams = new URLSearchParams({q: state.query, limit: state.limit, offset: reset ? 0 : state.offset, sort: "relevance", mode: state.searchMode});
      if (state.searchType) searchParams.set("content_type", state.searchType);
      if (state.lengthBucket) searchParams.set("duration_bucket", state.lengthBucket);
      data = await api("/api/search?" + searchParams);
    } else {
      const params = new URLSearchParams({ sort: state.view === "evergreen" ? "evergreen" : state.sort, limit: state.limit, offset: state.offset });
      if (state.category) params.set("category", state.category);
      if (state.area) params.set("area", state.area);
      if (state.lengthBucket) params.set("duration_bucket", state.lengthBucket);
      data = await api("/api/feed?" + params);
    }
    state.total = data.total || 0;
    const fetchedCount = (data.items || []).length;
    let items = data.items || [];
    if ($("#hide-watched")?.checked && !["watched", "history"].includes(state.view)) items = items.filter(item => !store.get("watched").includes(item.vid));
    $("#video-grid").insertAdjacentHTML("beforeend", items.map(videoCard).join(""));
    bindCards($("#video-grid"));
    const searchModeLabel = state.query ? (data.mode_used === "hybrid" ? " · hybrid" : data.mode_used === "lexical_fallback" ? " · keyword fallback" : " · keywords") : "";
    $("#result-count").textContent = state.total ? number(state.total) + " results" + searchModeLabel : "";
    renderActiveFilters();
    $("#status").textContent = items.length ? "" : fetchedCount && $("#hide-watched")?.checked ? "Everything in this batch is already watched. Load more or turn off Hide watched." : (state.view === "personalized" ? "Your For You feed is ready to learn from you. Like, save or mark a few videos as watched to build your recommendations." : "No videos found. Try another search or topic.");
    $("#load-more").hidden = state.offset + fetchedCount >= state.total || fetchedCount === 0;
    if (state.view === "evergreen") $("#section-title").textContent = "Evergreen favourites";
    state.offset += fetchedCount;
  } catch (error) { $("#status").textContent = "Could not load videos: " + error.message; }
  finally { state.busy = false; }
}
async function loadCategories() {
  const taxonomy = await api("/api/categories");
  $("#category-strip").innerHTML = taxonomy.areas.slice(0, 8).map(a => `<button class="topic-chip" data-area="${escapeHTML(a.id)}">${escapeHTML(a.name)}</button>`).join("");
  $("#category-strip").querySelectorAll("[data-area]").forEach(btn => btn.addEventListener("click", () => {
    state.area = btn.dataset.area; state.category = null; state.query = ""; state.view = "home";
    $("#section-title").textContent = btn.textContent; loadFeed();
  }));
  $("#category-view").innerHTML = taxonomy.areas.map(area => `<div class="category-area"><h3>${escapeHTML(area.name)}</h3><div class="category-list">${area.categories.map(cat => `<button class="category-item" data-category="${escapeHTML(cat.id)}">${escapeHTML(cat.name)}</button>`).join("")}</div></div>`).join("");
  $("#category-view").querySelectorAll("[data-category]").forEach(btn => btn.addEventListener("click", () => {
    state.category = btn.dataset.category; state.area = null; state.view = "home"; state.query = "";
    $("#category-view").hidden = true; $("#video-grid").hidden = false; $("#section-title").textContent = btn.textContent; loadFeed();
  }));
}
function setView(view) {
  state.view = view; state.query = ""; state.searchType = ""; state.category = null; state.area = null; state.offset = 0;
  $("#search-input").value = "";
  document.querySelectorAll(".side-link[data-view]").forEach(btn => btn.classList.toggle("active", btn.dataset.view === view));
  $("#category-view").hidden = !["categories", "playlists", "progress"].includes(view);
  $("#video-grid").hidden = ["categories", "playlists", "progress"].includes(view);
  $("#load-more").hidden = true;
  const titles = { home:"Recommended for the curious", daily:"Your daily discovery mix", personalized:"Picked for you", progress:"Your learning progress", evergreen:"Evergreen favourites", liked:"Liked videos", later:"Watch later", history:"Watch history", watched:"Watched videos", categories:"Explore topics", playlists:"Learning paths" };
  $("#section-title").textContent = titles[view] || "Recommended videos";
  if (view === "daily") $("#section-subtitle").textContent = "A date-seeded mix refreshed each local day, balanced across topics and creators.";
  $("#section-eyebrow").textContent = view === "home" ? "THE COLLECTION" : view === "daily" ? "DAILY DISCOVERY" : view.toUpperCase();
  $("#intro").hidden = view !== "home";
  $(".stats-strip").hidden = view !== "home";
  $(".topic-section").hidden = view !== "home";
  $("#category-strip").hidden = view !== "home";
  $("#sort-select").closest("label").hidden = ["daily","liked","later","history","watched","categories","playlists","progress","personalized"].includes(view);
  $("#hide-watched").checked = false;
  $("#length-select").value = state.lengthBucket;
  $("#length-filter-wrap").hidden = ["liked","later","history","watched","categories","playlists","progress","personalized"].includes(view);
  $("#search-type-wrap").hidden = view !== "home" || !state.query;
  $("#search-mode-wrap").hidden = view !== "home" || !state.query;
  $("#search-type").value = state.searchType;
  if (view === "categories") { $("#category-view").hidden = false; $("#status").textContent = "Choose a topic to explore its videos."; }
  else if (view === "playlists") { loadPlaylists(); }
  else if (view === "progress") { renderProgress(); }
  else loadFeed();
}
function closeSidebar(restoreFocus = false) {
  document.body.classList.remove("sidebar-open");
  $("#sidebar-toggle").setAttribute("aria-expanded", "false");
  if (restoreFocus) $("#sidebar-toggle").focus();
}
document.querySelectorAll("[data-view]").forEach(el => el.addEventListener("click", e => {
  e.preventDefault(); setView(el.dataset.view); closeSidebar();
  if (el.closest(".sidebar")) $("#section-title").focus();
}));
$("#sidebar-backdrop").addEventListener("click", () => closeSidebar(true));
$("#sidebar-toggle").addEventListener("click", () => {
  const open = !document.body.classList.contains("sidebar-open");
  if (open) { document.body.classList.add("sidebar-open"); $("#sidebar-toggle").setAttribute("aria-expanded", "true"); $("#sidebar").querySelector(".side-link")?.focus(); }
  else closeSidebar(true);
});
$("#theme-toggle").addEventListener("click", () => {
  const dark = document.body.classList.toggle("dark");
  localStorage.setItem("dv-theme", dark ? "dark" : "light");
  $("#theme-toggle").setAttribute("aria-pressed", String(dark));
  $("#theme-toggle").setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
});
if (localStorage.getItem("dv-theme") === "dark") { document.body.classList.add("dark"); $("#theme-toggle").setAttribute("aria-pressed", "true"); $("#theme-toggle").setAttribute("aria-label", "Switch to light theme"); } else { $("#theme-toggle").setAttribute("aria-pressed", "false"); }
$("#hide-watched").addEventListener("change", () => loadFeed());
function submitSearch() { state.query = $("#search-input").value.trim(); state.searchType = $("#search-type").value; $("#search-type-wrap").hidden = !state.query; $("#search-mode-wrap").hidden = !state.query; state.view = "home"; $("#category-view").hidden = true; $("#video-grid").hidden = false; $("#intro").hidden = true; $(".stats-strip").hidden = true; $(".topic-section").hidden = true; $("#section-title").textContent = state.query ? "Search results" : "Recommended for the curious"; loadFeed(); }
$("#search-submit").addEventListener("click", submitSearch);
$("#search-input").addEventListener("keydown", event => { if (event.key === "Enter") { clearTimeout(searchTimer); submitSearch(); } });
$("#sort-select").addEventListener("change", e => { state.sort = e.target.value; loadFeed(); });
$("#length-select").addEventListener("change", e => { state.lengthBucket = e.target.value; loadFeed(); });
let searchTimer;
$("#search-input").addEventListener("input", e => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.query = e.target.value.trim(); state.searchType = $("#search-type").value; $("#search-type-wrap").hidden = !state.query; $("#search-mode-wrap").hidden = !state.query; state.view = "home"; state.category = null; state.area = null;
    $("#category-view").hidden = true; $("#video-grid").hidden = false; $("#intro").hidden = true; $(".stats-strip").hidden = true; $(".topic-section").hidden = true;
    $("#section-title").textContent = state.query ? "Search results" : "Recommended for the curious";
    loadFeed();
  }, 220);
});
$("#load-more").addEventListener("click", () => loadFeed(false));
$("#dialog-close").addEventListener("click", () => $("#video-dialog").close());
$("#video-dialog").addEventListener("close", () => {
  const target = dialogReturnFocus;
  dialogReturnFocus = null;
  if (target?.isConnected) target.focus();
});
$("#video-dialog").addEventListener("click", e => { if (e.target === $("#video-dialog")) $("#video-dialog").close(); });
document.addEventListener("keydown", e => {
  if (e.key === "/" && !["INPUT","TEXTAREA","SELECT"].includes(document.activeElement.tagName)) { e.preventDefault(); $("#search-input").focus(); }
  if (e.key === "Escape" && document.body.classList.contains("sidebar-open")) { closeSidebar(true); }
});
(async function init() {
  try { await Promise.all([loadStats(), loadCategories()]); await loadFeed(); }
  catch (error) { $("#status").textContent = "Startup error: " + error.message; }
})();


// Curated learning paths backed by the local catalogue.
async function loadPlaylists() {
  $("#category-view").hidden = false;
  $("#video-grid").hidden = true;
  $("#status").textContent = "Loading learning paths…";
  try {
    const data = await api("/api/playlists");
    $("#category-view").innerHTML = '<div class="playlist-grid">' + data.items.map(p => `
      <article class="playlist-card">
        <p class="eyebrow">${escapeHTML(p.level)} · ${number(p.video_count)} VIDEOS</p>
        <h3>${escapeHTML(p.title)}</h3>
        <p>${escapeHTML(p.description)}</p>
        <button class="small-action" data-playlist="${escapeHTML(p.slug)}">Explore learning path →</button>
      </article>`).join("") + "</div>";
    $("#category-view").querySelectorAll("[data-playlist]").forEach(button =>
      button.addEventListener("click", () => loadPlaylist(button.dataset.playlist)));
    $("#status").textContent = data.items.length ? "" : "No learning paths available.";
  } catch (error) { $("#status").textContent = "Could not load learning paths: " + error.message; }
}

async function loadPlaylist(slug) {
  $("#category-view").hidden = true;
  $("#video-grid").hidden = false;
  $("#video-grid").innerHTML = "";
  $("#status").textContent = "Building your learning path…";
  try {
    const data = await api("/api/playlists/" + encodeURIComponent(slug) + "?limit=60");
    $("#section-title").textContent = data.title;
    $("#section-eyebrow").textContent = "CURATED LEARNING PATH";
    $("#status").textContent = data.description + " · " + number(data.total) + " videos";
    $("#video-grid").innerHTML = data.items.map(videoCard).join("");
    bindCards($("#video-grid"));
    $("#result-count").textContent = number(data.total) + " videos";
    $("#load-more").hidden = true;
  } catch (error) { $("#status").textContent = "Could not load this learning path: " + error.message; }
}


function renderProgress() {
  const watched = store.get("watched");
  const liked = store.get("liked");
  const later = store.get("later");
  const history = store.get("history");
  const paths = [
    ["Software Engineering Foundations", "software-foundations"],
    ["Systems, Performance & Low-level Computing", "systems-and-performance"],
    ["AI, Machine Learning & the Future", "ai-and-machine-learning"],
    ["Security, Privacy & the Web", "security-and-privacy"],
    ["Data, Networks & the Internet", "data-and-the-internet"],
    ["Design, Creativity & Human-Computer Interaction", "design-and-human-computing"]
  ];
  $("#category-view").innerHTML = `
    <div class="playlist-grid progress-grid">
      <article class="playlist-card"><p class="eyebrow">LEARNING ACTIVITY</p><h3>${number(watched.length)}</h3><p>Videos marked completed</p></article>
      <article class="playlist-card"><p class="eyebrow">YOUR LIBRARY</p><h3>${number(liked.length + later.length)}</h3><p>Liked and saved videos</p></article>
      <article class="playlist-card"><p class="eyebrow">RECENT ACTIVITY</p><h3>${number(history.length)}</h3><p>Videos in your local watch history</p></article>
    </div>
    <div class="category-area"><h3>Learning path activity</h3><p class="dialog-copy">Progress is tracked locally in this browser. Mark a video as watched to build your completed-video count.</p>
      <div class="category-list">${paths.map(([name, slug]) => `<div class="category-item">${escapeHTML(name)} <span class="muted">· progress becomes available as you complete path videos</span></div>`).join("")}</div>
    </div>`;
  $("#status").textContent = "Your activity stays in this browser; no account or cloud sync is required.";
  $("#result-count").textContent = "Local activity";
  $("#load-more").hidden = true;
}


// Study workspace: notes and user-provided transcripts stay in this browser.
const studyStore = {
  read(vid) { try { return JSON.parse(localStorage.getItem("dv-study-" + vid) || '{"notes":"","transcript":""}'); } catch { return {notes:"",transcript:""}; } },
  write(vid, value) { localStorage.setItem("dv-study-" + vid, JSON.stringify(value)); }
};
function parseChapters(transcript) {
  const lines = transcript.split("\n");
  const chapters = [];
  for (const line of lines) {
    const match = line.match(/^\s*((?:\d{1,2}:)?\d{1,2}:\d{2})\s+(.+)$/);
    if (!match) continue;
    const parts = match[1].split(":").map(Number);
    const seconds = parts.length === 3 ? parts[0] * 3600 + parts[1] * 60 + parts[2] : parts[0] * 60 + parts[1];
    if (chapters.length && seconds <= chapters[chapters.length - 1].seconds) continue;
    chapters.push({seconds, title: match[2].trim()});
  }
  return chapters;
}
function seekVideo(seconds) {
  const player = $(".player");
  if (!player) return;
  player.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(player.dataset.vid) + "?start=" + seconds;
}
async function openVideo(id, recommendationReason = "") {
  const focusReturn = $("#video-dialog").open ? dialogReturnFocus : document.activeElement;
  try {
    const v = await api("/api/video/" + encodeURIComponent(id));
    dialogReturnFocus = focusReturn;
    store.add("history", id);
    const saved = studyStore.read(id);
    const chapters = parseChapters(saved.transcript);
    const hn = v.hn || {};
    $("#dialog-content").innerHTML = `
      <iframe class="player" data-vid="${escapeHTML(v.vid)}" src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(v.vid)}" title="${escapeHTML(v.title)}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
      <h2 class="dialog-title" id="dialog-title">${escapeHTML(v.title)}</h2>
      <div class="card-channel">${escapeHTML(v.channel || "Unknown channel")} · ${number(hn.recommenders)} recommenders · score ${escapeHTML(v.score)}</div>
      <div class="evidence-strip"><span><strong>${number(hn.mentions || v.hn_mentions)}</strong> HN mentions</span><span><strong>${number(hn.strong_recs || v.hn_strong_recs)}</strong> strong recommendations</span><span><strong>${escapeHTML(hn.first_year || v.hn_first_year || "—")}–${escapeHTML(hn.last_year || v.hn_last_year || "—")}</strong> discussion years</span></div>
      ${recommendationReason ? `<div class="dialog-section recommendation-context"><strong>Why this is in your feed</strong><p class="dialog-copy">${escapeHTML(recommendationReason)}</p></div>` : ""}
      <p class="dialog-copy">${escapeHTML(v.summary || "")}</p>
      <p class="dialog-copy"><strong>Why people recommend it:</strong> ${escapeHTML(v.why_hn)}</p>
      <div class="card-actions">
        <button class="small-action" data-action="like" data-id="${escapeHTML(v.vid)}" aria-pressed="${store.get("liked").includes(v.vid)}">${store.get("liked").includes(v.vid) ? "♥ Liked" : "♡ Like"}</button>
        <button class="small-action" data-action="later" data-id="${escapeHTML(v.vid)}" aria-pressed="${store.get("later").includes(v.vid)}">${store.get("later").includes(v.vid) ? "✓ Saved" : "+ Watch later"}</button>
        <button class="small-action" data-action="watched" data-id="${escapeHTML(v.vid)}" aria-pressed="${store.get("watched").includes(v.vid)}">${store.get("watched").includes(v.vid) ? "✓ Watched" : "Mark watched"}</button>
        <a class="external-link" href="https://www.youtube.com/watch?v=${encodeURIComponent(v.vid)}" target="_blank" rel="noopener">Open on YouTube ↗</a>
      </div>
      <div class="dialog-section">
        <strong>Study notes</strong>
        <p class="dialog-copy">Private notes saved only in this browser.</p>
        <textarea id="study-notes" class="study-editor" rows="5" placeholder="Write key ideas, questions and takeaways...">${escapeHTML(saved.notes)}</textarea>
        <button class="primary-button" id="save-notes">Save notes</button><span id="notes-status" class="muted"></span>
      </div>
      <div class="dialog-section">
        <strong>Transcript & chapters</strong>
        <p class="dialog-copy">Paste a transcript containing timestamped lines such as 00:01:20 Introduction. Chapters are generated only from timestamps you provide; none are assumed to exist in the catalogue.</p>
        <textarea id="study-transcript" class="study-editor" rows="7" placeholder="00:00 Introduction&#10;01:25 First concept&#10;05:40 Example">${escapeHTML(saved.transcript)}</textarea>
        <button class="quiet-button" id="save-transcript">Save transcript & build chapters</button>
        <div id="chapter-list" class="chapter-list">${chapters.length ? chapters.map(c => `<button class="chapter-button" data-seek="${c.seconds}">${Math.floor(c.seconds/60)}:${String(c.seconds%60).padStart(2,"0")} · ${escapeHTML(c.title)}</button>`).join("") : "<p class='muted'>No timestamped chapters yet. Add a transcript above to create them.</p>"}</div>
      </div>
      <div class="dialog-section"><strong>Topics</strong><p class="dialog-copy">${escapeHTML((v.tags || []).join(" · "))}</p></div>
      <div class="dialog-section"><strong>Hacker News mentions</strong>${(v.mentions_detail || []).slice(0,8).map(m => `<div class="mention"><span class="muted">${escapeHTML(m.month)} · ${escapeHTML(m.stance)} · ${escapeHTML(m.author)}</span><p>${escapeHTML(m.quote || m.why || m.text)}</p><a href="${safeExternalURL(m.hn_url)}" target="_blank" rel="noopener noreferrer">Original HN comment ↗</a></div>`).join("") || "<p class='dialog-copy'>No mention excerpts available.</p>"}</div>
      <div class="dialog-section"><strong>Also recommended by the same people</strong><div class="related-list">${(v.related_items || []).slice(0,8).map(r => `<div class="mention"><a href="#" data-related="${escapeHTML(r.vid)}">${escapeHTML(r.title)}</a><span class="muted"> · ${escapeHTML(r.channel)} · ${r.shared_recommenders} shared recommenders</span></div>`).join("") || "<p class='dialog-copy'>No related items.</p>"}</div></div>`;
    $("#dialog-content").querySelectorAll("[data-related]").forEach(el => el.addEventListener("click", e => { e.preventDefault(); openVideo(el.dataset.related); }));
    $("#dialog-content").querySelectorAll("[data-seek]").forEach(el => el.addEventListener("click", () => seekVideo(Number(el.dataset.seek))));
    bindCards($("#dialog-content"));
    $("#save-notes").addEventListener("click", () => {
      const value = studyStore.read(id); value.notes = $("#study-notes").value; studyStore.write(id, value);
      $("#notes-status").textContent = " · Saved locally";
    });
    $("#save-transcript").addEventListener("click", () => {
      const value = studyStore.read(id); value.transcript = $("#study-transcript").value; studyStore.write(id, value);
      const picks = parseChapters(value.transcript);
      $("#chapter-list").innerHTML = picks.length ? picks.map(c => `<button class="chapter-button" data-seek="${c.seconds}">${Math.floor(c.seconds/60)}:${String(c.seconds%60).padStart(2,"0")} · ${escapeHTML(c.title)}</button>`).join("") : "<p class='muted'>No timestamped chapters found. Use lines like 00:02:15 Topic title.</p>";
      $("#chapter-list").querySelectorAll("[data-seek]").forEach(el => el.addEventListener("click", () => seekVideo(Number(el.dataset.seek))));
    });
    $("#video-dialog").showModal();
    api("/api/similar/" + encodeURIComponent(v.vid) + "?limit=6").then(data => {
      if (!data.items || !data.items.length) return;
      const section = document.createElement("div"); section.className = "dialog-section";
      section.innerHTML = "<strong>Semantically similar videos</strong><div class='related-list'>" + data.items.map(item => "<div class='mention'><a href='#' data-semantic='" + escapeHTML(item.vid) + "'>" + escapeHTML(item.title) + "</a><span class='muted'> · " + escapeHTML(item.channel) + "</span></div>").join("") + "</div>";
      $("#dialog-content").appendChild(section);
      section.querySelectorAll("[data-semantic]").forEach(link => link.addEventListener("click", event => { event.preventDefault(); openVideo(link.dataset.semantic); }));
    }).catch(() => {});
  } catch (error) { $("#status").textContent = error.message; }
}

// Real per-path completion based on the user's locally completed video IDs.
async function renderProgress() {
  const watched = store.get("watched");
  const liked = store.get("liked");
  const later = store.get("later");
  const history = store.get("history");
  $("#category-view").innerHTML = '<p class="status">Calculating learning progress…</p>';
  $("#status").textContent = "Progress is private and stored locally in this browser.";
  $("#result-count").textContent = "Local activity";
  $("#load-more").hidden = true;
  try {
    const params = new URLSearchParams({completed: watched.join(",")});
    const data = await api("/api/learning-paths/progress?" + params);
    $("#category-view").innerHTML = `
      <div class="playlist-grid progress-grid">
        <article class="playlist-card"><p class="eyebrow">COMPLETED</p><h3>${number(watched.length)}</h3><p>Videos marked watched</p></article>
        <article class="playlist-card"><p class="eyebrow">YOUR LIBRARY</p><h3>${number(liked.length + later.length)}</h3><p>Liked and saved videos</p></article>
        <article class="playlist-card"><p class="eyebrow">WATCH HISTORY</p><h3>${number(history.length)}</h3><p>Videos opened in this browser</p></article>
      </div>
      <div class="category-area"><h3>Learning path completion</h3><div class="path-progress-list">${data.items.map(path => `
        <article class="path-progress">
          <div class="path-progress-head"><strong>${escapeHTML(path.title)}</strong><span>${path.completed}/${path.total} · ${path.percent}%</span></div>
          <div class="progress-track"><span style="width:${path.percent}%"></span></div>
          <button class="small-action" data-open-path="${escapeHTML(path.slug)}">Continue path →</button>
        </article>`).join("")}</div></div>`;
    $("#category-view").querySelectorAll("[data-open-path]").forEach(button => button.addEventListener("click", () => loadPlaylist(button.dataset.openPath)));
  } catch (error) { $("#category-view").innerHTML = '<p class="status">Could not calculate progress: ' + escapeHTML(error.message) + '</p>'; }
}
$("#search-type").addEventListener("change", () => { state.searchType = $("#search-type").value; if (state.query) loadFeed(); });
$("#search-mode").addEventListener("change", () => { state.searchMode = $("#search-mode").value; if (state.query) loadFeed(); });

function renderActiveFilters() {
  const labels = [];
  if (state.area) labels.push("Field: " + state.area.replaceAll("-", " "));
  if (state.category) labels.push("Topic: " + state.category.replaceAll("-", " "));
  if (state.lengthBucket) labels.push("Length: " + state.lengthBucket.replaceAll("-", "–"));
  if (state.searchType) labels.push("Type: " + state.searchType);
  if ($("#hide-watched").checked) labels.push("Hiding watched");
  const root = $("#active-filters");
  root.textContent = "";
  labels.forEach(label => { const chip = document.createElement("span"); chip.className = "filter-pill"; chip.textContent = label; root.append(chip); });
  $("#clear-filters").hidden = labels.length === 0;
}
$("#clear-filters").addEventListener("click", () => {
  state.area = null; state.category = null; state.lengthBucket = ""; state.searchType = "";
  $("#length-select").value = ""; $("#search-type").value = ""; $("#hide-watched").checked = false;
  document.querySelectorAll(".topic-chip").forEach(button => button.classList.remove("selected"));
  renderActiveFilters(); loadFeed();
});
