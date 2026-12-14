(() => {
"use strict";
const $ = (s, root=document) => root.querySelector(s);
const page = $("#view")?.dataset.page || "home";
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = value => new Intl.NumberFormat().format(value || 0);
const videoCount = value => fmt(value)+" video"+(value===1?"":"s");
const store = {
  get(key){try{return JSON.parse(localStorage.getItem("dv-"+key)||"[]")}catch{return []}},
  set(key,value){localStorage.setItem("dv-"+key,JSON.stringify(value))},
  add(key,id){this.set(key,[id,...this.get(key).filter(x=>x!==id)].slice(0,500))},
  toggle(key,id){const a=this.get(key);this.set(key,a.includes(id)?a.filter(x=>x!==id):[id,...a].slice(0,500));return this.get(key).includes(id)}
};
async function api(path){const r=await fetch(path);if(!r.ok)throw new Error((await r.json().catch(()=>({}))).detail||"Request failed");return r.json()}
function setStatus(message){const el=$("#status");if(el)el.textContent=message||""}
function emptyState(title,description,href="/browse",label="Explore videos"){
 return '<section class="empty-state"><div class="empty-icon" aria-hidden="true">⌕</div><h3>'+esc(title)+'</h3><p>'+esc(description)+'</p><a class="pill" href="'+esc(href)+'">'+esc(label)+' →</a></section>';
}
function closeNavigation(restoreFocus=false){
 const open=document.body.classList.contains("nav-open");
 document.body.classList.remove("nav-open");
 const toggle=$("#sidebar-toggle");
 if(toggle){toggle.setAttribute("aria-expanded","false");if(restoreFocus&&open)toggle.focus()}
}
function applyTheme(dark){document.documentElement.dataset.theme=dark?"dark":"light";document.body.classList.toggle("dark",dark);const t=$("#theme-toggle");if(t)t.setAttribute("aria-pressed",String(dark));const c=$("#dark-setting");if(c)c.checked=dark;localStorage.setItem("dv-theme",dark?"dark":"light")}
function card(v){
 const liked=store.get("liked").includes(v.vid),later=store.get("later").includes(v.vid),watched=store.get("watched").includes(v.vid);
 const duration=Number(v.duration_seconds)>0?'<span class="dur">'+Math.floor(v.duration_seconds/60)+' min</span>':"";
 const thumb="https://i.ytimg.com/vi/"+encodeURIComponent(v.vid)+"/hq2.jpg";
 return '<article class="vcard" data-vid="'+esc(v.vid)+'"><div class="thumb"><a href="/watch/'+encodeURIComponent(v.vid)+'" aria-label="Watch '+esc(v.title)+'"><img src="'+thumb+'" loading="lazy" alt=""></a>'+duration+'<button class="later-btn '+(later?"on":"")+'" data-action="later" data-id="'+esc(v.vid)+'" aria-label="'+(later?"Remove from Watch Later":"Save to Watch Later")+'" aria-pressed="'+later+'">'+(later?"✓":"+ ")+'</button></div><div class="info"><div class="info-main"><a class="vt" href="/watch/'+encodeURIComponent(v.vid)+'">'+esc(v.title)+'</a><div class="sub">'+esc(v.channel||"Unknown channel")+'</div><div class="meta"><strong>'+fmt(v.hn_recommenders)+' HN recommendations</strong><span>· '+esc(v.content_type||"video")+'</span><span>· '+esc(v.shelf_life||"")+'</span></div><div class="via">'+(watched?"✓ Watched":fmt(v.hn_mentions)+" HN mentions")+'</div><div class="card-actions"><button data-action="like" data-id="'+esc(v.vid)+'" aria-pressed="'+liked+'">'+(liked?"♥ Liked":"♡ Like")+'</button><button data-action="watched" data-id="'+esc(v.vid)+'" aria-pressed="'+watched+'">'+(watched?"✓ Watched":"Mark watched")+'</button></div></div></div></article>';
}
function searchCard(v){
 const liked=store.get("liked").includes(v.vid),later=store.get("later").includes(v.vid),watched=store.get("watched").includes(v.vid);
 const thumb="https://i.ytimg.com/vi/"+encodeURIComponent(v.vid)+"/hqdefault.jpg";
 const duration=Number(v.duration_seconds)>0?'<span class="dur">'+Math.floor(v.duration_seconds/60)+' min</span>':"";
 return '<article class="srow"><div class="thumb"><a href="/watch/'+encodeURIComponent(v.vid)+'" aria-label="Watch '+esc(v.title)+'"><img src="'+thumb+'" loading="lazy" alt=""></a>'+duration+'</div><div class="srow-main"><a href="/watch/'+encodeURIComponent(v.vid)+'"><h3 class="vt">'+esc(v.title)+'</h3></a><div class="sub">'+fmt(v.hn_recommenders)+' HN recommendations · '+fmt(v.hn_mentions)+' mentions · '+esc(v.content_type||"video")+'</div><div class="chan">'+esc(v.channel||"Unknown channel")+'</div><p class="snip">'+esc(v.summary||v.why_hn||"Community-curated video.")+'</p><div class="card-actions"><button data-action="like" data-id="'+esc(v.vid)+'" aria-pressed="'+liked+'">'+(liked?"♥ Liked":"♡ Like")+'</button><button data-action="later" data-id="'+esc(v.vid)+'" aria-pressed="'+later+'">'+(later?"✓ Saved":"＋ Watch later")+'</button><button data-action="watched" data-id="'+esc(v.vid)+'" aria-pressed="'+watched+'">'+(watched?"✓ Watched":"Mark watched")+'</button></div></div></article>';
}
function bindCards(root=document){
 root.querySelectorAll("[data-action]").forEach(btn=>btn.addEventListener("click",e=>{
  e.preventDefault();e.stopPropagation();const action=btn.dataset.action,id=btn.dataset.id,key=action==="like"?"liked":action==="watched"?"watched":"later",active=store.toggle(key,id);
  btn.setAttribute("aria-pressed",String(active));
  if(action==="later"){btn.textContent=active?"✓":"+";btn.classList.toggle("on",active);btn.setAttribute("aria-label",active?"Remove from Watch Later":"Save to Watch Later")}
  else btn.textContent=action==="like"?(active?"♥ Liked":"♡ Like"):(active?"✓ Watched":"Mark watched");
  if(["liked","history","later","watched"].includes(page))loadLibrary();
 }));
 root.querySelectorAll("img").forEach(img=>img.addEventListener("error",()=>{img.alt="Thumbnail unavailable";img.style.opacity=".25"},{once:true}));
}
function renderCards(items,root=$("#video-grid")){if(!root)return;root.innerHTML=items.map(card).join("");bindCards(root)}
let offset=0,total=0,busy=false;
async function loadFeed(reset=true){
 if(busy)return;busy=true;const root=$("#video-grid");if(reset){offset=0;if(root)root.innerHTML=""}
 setStatus("Loading videos…");
 try{
  const q=new URLSearchParams(location.search),params=new URLSearchParams({limit:"24",offset:String(offset),sort:$("#sort-select")?.value||(page==="evergreen"?"evergreen":"score")});
  if(q.get("q")){params.set("q",q.get("q"));params.set("sort","relevance");params.set("mode","hybrid");if($("#type-select")?.value)params.set("content_type",$("#type-select").value);if($("#length-select")?.value)params.set("duration_bucket",$("#length-select").value);const d=await api("/api/search?"+params);showFeed(d,reset);return}
  if($("#type-select")?.value)params.set("content_type",$("#type-select").value);
  if($("#length-select")?.value)params.set("duration_bucket",$("#length-select").value);
  if(q.get("category"))params.set("category",q.get("category"));
  if(q.get("area"))params.set("area",q.get("area"));
  let endpoint="/api/feed";
  if(page==="daily"){const now=new Date();params.set("day",now.getFullYear()+"-"+String(now.getMonth()+1).padStart(2,"0")+"-"+String(now.getDate()).padStart(2,"0"));endpoint="/api/daily"}
  if(page==="for-you"){
   const seeds=[...new Set([...store.get("liked"),...store.get("watched"),...store.get("later")])].slice(0,100);
   if(!seeds.length){if(root)root.innerHTML=emptyState("Your recommendations start here","Like, save or mark a few videos as watched. DevVault will use those choices to build a personal discovery feed.","/browse","Browse videos");setStatus("");$("#load-more")&&($("#load-more").hidden=true);return}
   params.set("seeds",seeds.join(","));endpoint="/api/recommendations";
  }
  if(page==="evergreen")params.set("sort","evergreen");
  if(q.get("path")){const d=await api("/api/playlists/"+encodeURIComponent(q.get("path"))+"?limit=60");showFeed({items:d.items,total:d.total},true);return}
  const data=await api(endpoint+"?"+params);showFeed(data,reset);
 }catch(e){setStatus("Could not load videos: "+e.message)}
 finally{busy=false}
}
function showFeed(data,reset){
 total=data.total||0;const items=data.items||[];const root=$("#video-grid"),searchMode=page==="browse"&&new URLSearchParams(location.search).has("q");
 if(root){root.className=searchMode?"results":"grid";root.insertAdjacentHTML("beforeend",items.map(searchMode?searchCard:card).join(""));bindCards(root)}
 offset+=items.length;setStatus(items.length?"": "No videos found. Try another filter.");
 const count=$("#result-count");if(count)count.textContent=videoCount(total);
 const more=$("#load-more");if(more)more.hidden=offset>=total||!items.length;
}
async function loadLibrary(){
 const key=page==="liked"?"liked":page==="later"?"later":page==="watched"?"watched":"history",ids=store.get(key),root=$("#video-grid");
 if(!ids.length){
  const copy=page==="liked"?["Nothing liked yet","Videos you like will be collected here. Like something from any feed to build this list."]:page==="later"?["Your Watch Later queue is empty","Save useful talks and tutorials here, then return whenever you are ready to watch."]:page==="watched"?["No completed videos yet","Mark a video as watched to keep track of what you have learned."]:["Your history is clear","Videos you open will appear here so you can pick up where you left off."];
  if(root)root.innerHTML=emptyState(copy[0],copy[1],"/browse","Discover videos");
  setStatus("");const c=$("#result-count");if(c)c.textContent="0 videos";return
}
 setStatus("Loading your library…");
 const results=[];
 for(let i=0;i<ids.length;i+=12){
  const batch=await Promise.all(ids.slice(i,i+12).map(id=>api("/api/video/"+encodeURIComponent(id)).catch(()=>null)));
  results.push(...batch);
 }
 const items=results.filter(Boolean);renderCards(items,root);
 if(!items.length&&root)root.innerHTML=emptyState("These videos are unavailable","The saved IDs could not be found in the current catalogue.","/browse","Browse catalogue");
 setStatus("");const c=$("#result-count");if(c)c.textContent=videoCount(items.length);
}
async function loadCategories(){
 setStatus("Loading categories…");
 try{const d=await api("/api/categories"),root=$("#categories-root");if(!d.areas?.length){root.innerHTML=emptyState("No topics available","The topic catalogue could not be loaded.","/","Return home");setStatus("");return}
 root.innerHTML='<div class="areas">'+d.areas.map(a=>'<section class="areacard"><a class="areaname" href="/browse?area='+encodeURIComponent(a.id)+'">'+esc(a.name)+'<span class="count">'+a.categories.length+' topics</span></a><div class="cats">'+a.categories.map(c=>'<a href="/browse?category='+encodeURIComponent(c.id)+'">'+esc(c.name)+'</a>').join("")+'</div></section>').join("")+'</div>';setStatus("")}catch(e){setStatus("Could not load categories: "+e.message)}
}
async function loadProgress(){
 try{
  const ids=store.get("watched"),params=new URLSearchParams({completed:ids.join(",")}),d=await api("/api/learning-paths/progress?"+params);
  $("#video-grid").outerHTML='<div id="video-grid" class="pgrid">'+d.items.map(x=>'<article class="plcard"><div class="eyebrow">LEARNING PROGRESS</div><h3>'+esc(x.title)+'</h3><p>'+x.completed+' of '+x.total+' videos completed · '+x.percent+'%</p><div class="progress-track"><span style="width:'+x.percent+'%"></span></div><a class="pill" href="/browse?path='+encodeURIComponent(x.slug)+'">Continue learning →</a></article>').join("")+'</div>';
  if(!d.items?.length){$("#video-grid").innerHTML=emptyState("No learning paths yet","Curated learning paths will appear here when they are available.","/browse","Explore videos")}
  else setStatus("Your progress is stored locally in this browser.");
 }catch(e){setStatus("Could not load learning progress: "+e.message)}
}
async function loadPlaylists(){
 try{const d=await api("/api/playlists");$("#playlists-root").innerHTML=d.items.map(p=>'<article class="plcard"><div class="eyebrow">'+esc(p.level||"LEARNING PATH")+' · '+fmt(p.video_count)+' VIDEOS</div><h3>'+esc(p.title)+'</h3><p>'+esc(p.description)+'</p><a class="pill" href="/browse?path='+encodeURIComponent(p.slug)+'">Explore path →</a></article>').join("");setStatus(d.items.length?"":"No learning paths available.")}catch(e){setStatus("Could not load learning paths: "+e.message)}
}
async function loadWatch(){
 const id=decodeURIComponent(location.pathname.split("/").filter(Boolean).pop()||"");
 try{
  const v=await api("/api/video/"+encodeURIComponent(id));store.add("history",id);
  const hn=v.hn||{},related=v.related_items||[],mentions=v.mentions_detail||[],saved=(()=>{try{return JSON.parse(localStorage.getItem("dv-study-"+id)||'{"notes":"","transcript":""}')}catch{return {notes:"",transcript:""}}})();
  $("#watch-detail").innerHTML='<div class="watch-layout"><section class="watch-primary"><iframe class="watch-player" src="https://www.youtube-nocookie.com/embed/'+encodeURIComponent(v.vid)+'" title="'+esc(v.title)+'" allow="accelerometer; autoplay; encrypted-media; picture-in-picture; web-share" allowfullscreen></iframe><h1 class="watch-title">'+esc(v.title)+'</h1><div class="sub">'+esc(v.channel)+' · '+fmt(hn.recommenders||v.hn_recommenders)+' recommenders · '+fmt(hn.mentions||v.hn_mentions)+' HN mentions</div><div class="watch-actions"><button class="pill" data-action="like" data-id="'+esc(v.vid)+'" aria-pressed="'+store.get("liked").includes(v.vid)+'">'+(store.get("liked").includes(v.vid)?"♥ Liked":"♡ Like")+'</button><button class="pill" data-action="later" data-id="'+esc(v.vid)+'" aria-pressed="'+store.get("later").includes(v.vid)+'">'+(store.get("later").includes(v.vid)?"✓ Saved":"＋ Watch later")+'</button><button class="pill" data-action="watched" data-id="'+esc(v.vid)+'" aria-pressed="'+store.get("watched").includes(v.vid)+'">'+(store.get("watched").includes(v.vid)?"✓ Watched":"✓ Mark watched")+'</button><a class="pill" href="https://www.youtube.com/watch?v='+encodeURIComponent(v.vid)+'" target="_blank" rel="noopener">Open on YouTube ↗</a></div><div class="watch-description"><strong>About this video</strong><p>'+esc(v.summary||"")+'</p><p><strong>Why the community recommends it:</strong> '+esc(v.why_hn||"")+'</p><p>Topics: '+esc((v.tags||[]).join(" · "))+'</p></div><section class="watch-section"><h2>Study notes</h2><p id="notes-help" class="sub">Private notes saved only in this browser.</p><textarea id="study-notes" class="study-editor" rows="5" aria-label="Study notes for this video" aria-describedby="notes-help" placeholder="Write key ideas and questions...">'+esc(saved.notes||"")+'</textarea><button class="pill" id="save-notes">Save notes</button><span id="notes-status" class="sub" role="status" aria-live="polite"></span></section><section class="watch-section"><h2>Transcript & chapters</h2><p id="transcript-help" class="sub">Paste timestamped lines such as 00:01:20 Introduction to create chapter links.</p><textarea id="study-transcript" class="study-editor" rows="6" aria-label="Transcript with timestamps for this video" aria-describedby="transcript-help" placeholder="00:00 Introduction&#10;01:25 First concept">'+esc(saved.transcript||"")+'</textarea><button class="pill" id="save-transcript">Save transcript & build chapters</button><span id="transcript-status" class="sub" role="status"></span><div id="chapter-list" class="chapter-list"></div></section><section class="watch-section"><h2>Hacker News discussion</h2><p class="sub">'+fmt(hn.strong_recs||v.hn_strong_recs)+' strong recommendations · '+esc(hn.first_year||v.hn_first_year||"—")+'–'+esc(hn.last_year||v.hn_last_year||"—")+'</p>'+mentions.slice(0,12).map(m=>'<article class="mention"><div class="sub">'+esc(m.month)+' · '+esc(m.author)+' · '+esc(m.stance)+'</div><p>'+esc(m.quote||m.why||m.text||"")+'</p><a href="'+esc(m.hn_url||"#")+'" target="_blank" rel="noopener">Original HN comment ↗</a></article>').join("")+'</section></section><aside class="watch-secondary"><h2>Related videos</h2>'+related.slice(0,12).map(r=>'<article class="watch-related"><a href="/watch/'+encodeURIComponent(r.vid)+'"><img src="https://i.ytimg.com/vi/'+encodeURIComponent(r.vid)+'/hqdefault.jpg" alt=""></a><div><a href="/watch/'+encodeURIComponent(r.vid)+'">'+esc(r.title)+'</a><p>'+esc(r.channel)+' · '+fmt(r.shared_recommenders)+' shared recommenders</p></div></article>').join("")+'</aside></div>';
  bindCards($("#watch-detail"));
  const chapters=()=>{
   const lines=$("#study-transcript").value.split("\n"),items=[];
   for(const line of lines){const m=line.match(/^\s*((?:\d{1,2}:)?\d{1,2}:\d{2})\s+(.+)$/);if(!m)continue;const parts=m[1].split(":").map(Number),seconds=parts.length===3?parts[0]*3600+parts[1]*60+parts[2]:parts[0]*60+parts[1];if(!items.length||seconds>items[items.length-1].seconds)items.push({seconds,title:m[2].trim()})}
   return items;
  };
  const renderChapters=()=>{
   $("#chapter-list").innerHTML=chapters().map(c=>'<button class="chapter-button" data-seek="'+c.seconds+'">'+Math.floor(c.seconds/60)+':'+String(c.seconds%60).padStart(2,"0")+' · '+esc(c.title)+'</button>').join("")||'<p class="sub">No timestamped chapters yet.</p>';
   $("#chapter-list").querySelectorAll("[data-seek]").forEach(btn=>btn.addEventListener("click",()=>{$(".watch-player").src="https://www.youtube-nocookie.com/embed/"+encodeURIComponent(v.vid)+"?start="+btn.dataset.seek}));
  };
  $("#save-notes").addEventListener("click",()=>{const value=JSON.parse(localStorage.getItem("dv-study-"+id)||'{"notes":"","transcript":""}');value.notes=$("#study-notes").value;localStorage.setItem("dv-study-"+id,JSON.stringify(value));$("#notes-status").textContent=" · Saved locally"});
  $("#save-transcript").addEventListener("click",()=>{const value=JSON.parse(localStorage.getItem("dv-study-"+id)||'{"notes":"","transcript":""}');value.transcript=$("#study-transcript").value;localStorage.setItem("dv-study-"+id,JSON.stringify(value));renderChapters();$("#transcript-status").textContent=" · Saved locally"});
  renderChapters();
 }catch(e){$("#watch-detail").innerHTML='<p class="status">Could not load this video: '+esc(e.message)+'</p>'}
}
function exportLibrary(){
 const data={version:1,exported_at:new Date().toISOString(),library:{},study:{}};
 ["liked","later","history","watched"].forEach(k=>data.library[k]=store.get(k));
 Object.keys(localStorage).filter(k=>k.startsWith("dv-study-")).forEach(k=>data.study[k]=localStorage.getItem(k));
 const blob=new Blob([JSON.stringify(data,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="devvault-library.json";a.click();URL.revokeObjectURL(url);
}
function importLibrary(file){
 const reader=new FileReader();reader.onload=()=>{try{const d=JSON.parse(reader.result);const src=d.library||d;if(!src||typeof src!=="object")throw Error("Invalid backup");["liked","later","history","watched"].forEach(k=>{if(Array.isArray(src[k]))store.set(k,src[k].filter(x=>typeof x==="string").slice(0,500))});if(d.study&&typeof d.study==="object")Object.entries(d.study).forEach(([k,v])=>{if(k.startsWith("dv-study-")&&typeof v==="string")localStorage.setItem(k,v)});$("#settings-status").textContent="Library imported successfully."}catch(e){$("#settings-status").textContent="Import failed: "+e.message}};reader.readAsText(file);
}
function init(){
 const nav=[...$("#side").querySelectorAll("a")].find(a=>a.dataset.nav===page);if(nav){nav.classList.add("on");nav.setAttribute("aria-current","page")}
 applyTheme(localStorage.getItem("dv-theme")==="dark"); const toggle=$("#sidebar-toggle");if(toggle)toggle.setAttribute("aria-expanded",String(innerWidth>850&&!document.body.classList.contains("collapsed")));
 $("#theme-toggle")?.addEventListener("click",()=>applyTheme(document.documentElement.dataset.theme!=="dark"));
 $("#dark-setting")?.addEventListener("change",e=>applyTheme(e.target.checked));
 $("#sidebar-toggle")?.addEventListener("click",()=>{
  if(innerWidth<=850){
   const opening=!document.body.classList.contains("nav-open");
   if(opening){document.body.classList.add("nav-open");$("#sidebar-toggle").setAttribute("aria-expanded","true");$("#side a")?.focus()}
   else closeNavigation(true);
  }else{
   document.body.classList.toggle("collapsed");
   $("#sidebar-toggle").setAttribute("aria-expanded",String(!document.body.classList.contains("collapsed")));
  }
 });
 $("#scrim")?.addEventListener("click",()=>closeNavigation(true));
 $("#global-search")?.addEventListener("submit",e=>{e.preventDefault();const q=$("#search-input").value.trim();location.href="/browse"+(q?"?q="+encodeURIComponent(q):"")});
 $("#load-more")?.addEventListener("click",()=>loadFeed(false));
 ["sort-select","type-select","length-select"].forEach(id=>$("#"+id)?.addEventListener("change",()=>loadFeed()));
 $("#clear-list")?.addEventListener("click",()=>{const k=page==="liked"?"liked":page==="later"?"later":page==="watched"?"watched":"history";if(confirm("Clear this list from this browser?")){store.set(k,[]);loadLibrary()}});
 $("#export-library")?.addEventListener("click",exportLibrary);
 $("#import-library")?.addEventListener("change",e=>{if(e.target.files[0])importLibrary(e.target.files[0])});
 $("#clear-library")?.addEventListener("click",()=>{if(!confirm("Permanently clear all DevVault local library data in this browser?"))return;["liked","later","history","watched"].forEach(k=>localStorage.removeItem("dv-"+k));Object.keys(localStorage).filter(k=>k.startsWith("dv-study-")).forEach(k=>localStorage.removeItem(k));$("#settings-status").textContent="Local library cleared."});
 if(["home","browse","daily","for-you","evergreen"].includes(page)){
  api("/api/stats").then(s=>{if($("#length-select")){$("#length-select").disabled=!(s.duration_count>0);$("#length-select").title=s.duration_count>0?"Duration filters available":"Duration data has not been fetched yet"}if(page==="home")$("#stats").innerHTML=[["Videos",s.videos],["HN mentions",s.mentions],["Evergreen",s.evergreen],["Topics",150]].map(x=>'<div class="stat"><b>'+fmt(x[1])+'</b><span>'+x[0]+'</span></div>').join("")}).catch(()=>{});
  const q=new URLSearchParams(location.search);if(q.get("q")){$("#search-input").value=q.get("q");$("#page-heading")&&($("#page-heading").textContent="Search results for “"+q.get("q")+"”")}
  if(q.get("area")||q.get("category"))$("#page-heading")&&($("#page-heading").textContent="Filtered videos");
  if(q.get("path"))$("#page-heading")&&($("#page-heading").textContent="Learning path");
  loadFeed();
 }else if(page==="categories")loadCategories();
 else if(["liked","history","later","watched"].includes(page))loadLibrary();
 else if(page==="progress")loadProgress();
 else if(page==="playlists")loadPlaylists();
 else if(page==="watch")loadWatch();
}
document.addEventListener("keydown",e=>{if(e.key==="Escape")closeNavigation(true);if(e.key==="/"&&!["INPUT","TEXTAREA"].includes(document.activeElement.tagName)){e.preventDefault();$("#search-input")?.focus()}});
document.addEventListener("DOMContentLoaded",init);
})();
