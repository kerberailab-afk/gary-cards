"""The 'My cards' picker app (Gary's home-screen app) and the shared-cards page
that recipients open from a multi-card QR code or link."""
import base64
import hashlib
import html
import itertools
import json
from pathlib import Path

from PIL import Image

CODES = {"spire": "sp", "mrgc": "mr", "sheetrisk": "sr", "gclevel": "gl",
         "surgency": "su", "recon": "rc", "dealmap": "dm", "unit561": "u5"}


def esc(s):
    return html.escape(s, quote=True)


# ------------------------------------------------------------------ combined contact files
def _vesc(s):
    return s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def _fold(line):
    out, b = [], line.encode()
    while len(b) > 75:
        cut = 75 if not out else 74
        while (b[cut] & 0xC0) == 0x80:
            cut -= 1
        out.append(b[:cut].decode()); b = b[cut:]
    out.append(b.decode())
    return "\r\n ".join(out)


def combined_vcf(cards, cell, bundle_url, photo_b64):
    """One contact for Gary covering every selected business, each line labelled."""
    lines = ["BEGIN:VCARD", "VERSION:3.0", "N:Kerber;Gary;;;", "FN:Gary Kerber",
             "ORG:" + _vesc(", ".join(c["company"] for c in cards)),
             f"TEL;TYPE=CELL,VOICE,pref:{cell}"]
    n = 0
    def item(prop, value, label):
        nonlocal n
        n += 1
        lines.append(f"item{n}.{prop}:{value}")
        lines.append(f"item{n}.X-ABLabel:{_vesc(label)}")
    for c in cards:
        for _label, _disp, num in c["phones"]:
            item("TEL", num, c["company"])
    for c in cards:
        if c["email"]:
            item("EMAIL;TYPE=INTERNET", c["email"], c["company"])
    for c in cards:
        if c["website"]:
            item("URL", c["website"][1], c["company"])
    for c in cards:
        if c["address"]:
            street, city, st, z = c["address"]
            item("ADR", f";;{_vesc(street)};{_vesc(city)};{st};{z};USA", c["company"])
    item("URL", bundle_url, "My cards")
    notes = []
    for c in cards:
        bits = [f"{c['title']}, {c['company']}" if c["title"] else ""]
        if c["note"]:
            bits.append(c["note"] if not c["title"] else c["note"])
        txt = ". ".join(b.rstrip(".") for b in bits if b)
        if txt:
            notes.append(txt + ".")
    if notes:
        lines.append("NOTE:" + _vesc(" ".join(notes)))
    if photo_b64:
        lines.append(f"PHOTO;ENCODING=b;TYPE=JPEG:{photo_b64}")
    lines.append("END:VCARD")
    return "\r\n".join(_fold(l) for l in lines) + "\r\n"


def build_combined(cards_all, base, out, cell, work):
    v = out / "s" / "v"
    v.mkdir(parents=True, exist_ok=True)
    photo = work / "photo-gk.jpg"
    photo_b64 = base64.b64encode(photo.read_bytes()).decode() if photo.exists() else None
    count = 0
    for r in range(2, len(cards_all) + 1):
        for combo in itertools.combinations(cards_all, r):
            codes = [CODES[c["slug"]] for c in combo]
            url = f"{base}/s/?c={'.'.join(codes)}"
            (v / f"{'-'.join(codes)}.vcf").write_text(
                combined_vcf(list(combo), cell, url, photo_b64), encoding="utf-8", newline="")
            count += 1
    return count


# ------------------------------------------------------------------ shared styles
APP_CSS = """
:root{--bg:#F2F4F7;--card:#fff;--ink:#0E1116;--muted:#5F6B7A;--line:#E3E7ED;--pick:#2563EB;--pick-soft:#E8EFFE;
 --font:system-ui,-apple-system,'SF Pro Text','Segoe UI',Roboto,sans-serif}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 16px/1.45 var(--font);-webkit-font-smoothing:antialiased}
button{font:inherit;color:inherit}
a:focus-visible,button:focus-visible{outline:3px solid var(--pick);outline-offset:3px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:50px;padding:0 18px;border-radius:14px;
 border:0;font-weight:600;font-size:16px;text-decoration:none;cursor:pointer;-webkit-tap-highlight-color:transparent}
.btn-main{background:var(--ink);color:#fff}
.btn-soft{background:#fff;color:var(--ink);box-shadow:inset 0 0 0 1px var(--line)}
.btn[disabled]{opacity:.38;cursor:default}
.btn svg{width:20px;height:20px;flex:none}
.toast{position:fixed;left:50%;bottom:calc(110px + env(safe-area-inset-bottom));transform:translate(-50%,16px);opacity:0;
 background:#111827;color:#fff;padding:10px 16px;border-radius:999px;font-size:14px;transition:.2s ease;pointer-events:none;z-index:60}
.toast.on{opacity:1;transform:translate(-50%,0)}
@media (prefers-reduced-motion:reduce){.toast,.tile,.sheet{transition:none!important}}
"""

ICONS = {
    "qr": '<rect x="4" y="4" width="6" height="6" rx=".6"/><rect x="14" y="4" width="6" height="6" rx=".6"/><rect x="4" y="14" width="6" height="6" rx=".6"/><path d="M14 14h2.5v2.5H14zM17.5 17.5H20V20h-2.5zM14 18.5v1.5M20 14v1.5"/>',
    "share": '<path d="M12 3.5v11M7.8 7.7 12 3.5l4.2 4.2M5.5 12.5v6a1.5 1.5 0 0 0 1.5 1.5h10a1.5 1.5 0 0 0 1.5-1.5v-6"/>',
    "save": '<circle cx="9.5" cy="8.5" r="3.6"/><path d="M3.5 19.5a6 6 0 0 1 12 0M18.5 8v6M15.5 11h6"/>',
    "phone": '<path d="M6.6 3.5h2.6l1.6 4.3-2 1.3a10.8 10.8 0 0 0 6.1 6.1l1.3-2 4.3 1.6v2.6a1.9 1.9 0 0 1-2 1.9A16.3 16.3 0 0 1 4.6 5.5a1.9 1.9 0 0 1 2-2z"/>',
    "text": '<path d="M4.5 5.5h15v10.5H9.2L5.6 19.2v-3.2H4.5z"/>',
}


def ic(name):
    return (f'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


# ------------------------------------------------------------------ Gary's picker app
PICKER_CSS = """
.top{padding:calc(18px + env(safe-area-inset-top)) 20px 6px;display:flex;align-items:flex-end;justify-content:space-between;gap:12px}
.top h1{margin:0;font-size:34px;line-height:1.1;font-weight:700;letter-spacing:-.02em}
.top p{margin:6px 0 0;color:var(--muted);font-size:15px}
.all{background:none;border:0;color:var(--pick);font-weight:600;font-size:16px;padding:8px 0;cursor:pointer;white-space:nowrap}
.grid{list-style:none;margin:0;padding:14px 16px calc(130px + env(safe-area-inset-bottom));display:grid;
 grid-template-columns:repeat(auto-fill,minmax(158px,1fr));gap:14px;max-width:820px}
@media (min-width:860px){.grid{margin:0 auto}.top{max-width:820px;margin:0 auto}}
.tile{position:relative;background:var(--card);border-radius:16px;overflow:hidden;box-shadow:0 1px 2px rgba(15,23,42,.06),0 0 0 1px var(--line);
 transition:box-shadow .15s ease,transform .15s ease}
.tile button.pick{display:block;width:100%;padding:0;border:0;background:none;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent}
.tile img{display:block;width:100%;height:auto;aspect-ratio:1200/630;object-fit:cover;background:#dde3ea}
.tile .nm{display:block;padding:10px 12px 2px;font-weight:600;font-size:15px;line-height:1.25}
.tile .pv{display:inline-block;margin:0 0 10px 12px;padding:2px 0;font-size:14px;color:var(--pick);background:none;border:0;cursor:pointer}
.tile .ck{position:absolute;top:8px;right:8px;width:28px;height:28px;border-radius:50%;background:rgba(255,255,255,.92);
 box-shadow:0 0 0 1.5px rgba(14,17,22,.28),0 2px 6px rgba(0,0,0,.18);display:grid;place-items:center;pointer-events:none}
.tile .ck svg{width:16px;height:16px;opacity:0}
.tile[aria-selected=true]{box-shadow:0 0 0 3px var(--pick),0 8px 20px -10px rgba(37,99,235,.55)}
.tile[aria-selected=true] .ck{background:var(--pick);box-shadow:0 2px 6px rgba(0,0,0,.25)}
.tile[aria-selected=true] .ck svg{opacity:1}
.bar{position:fixed;left:0;right:0;bottom:0;z-index:20;background:rgba(255,255,255,.9);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);
 border-top:1px solid var(--line);padding:12px 16px calc(12px + env(safe-area-inset-bottom))}
.bar .in{max-width:820px;margin:0 auto;display:grid;grid-template-columns:1fr 1fr;gap:10px}
.bar .count{grid-column:1/-1;margin:0 0 2px;font-size:14px;color:var(--muted);text-align:center}
.sheet{position:fixed;inset:0;z-index:40;background:#fff;display:flex;flex-direction:column;transform:translateY(100%);
 transition:transform .25s cubic-bezier(.2,.8,.2,1);visibility:hidden}
.sheet.on{transform:none;visibility:visible}
.sheet .head{display:flex;align-items:center;justify-content:space-between;padding:calc(10px + env(safe-area-inset-top)) 12px 10px 20px;border-bottom:1px solid var(--line)}
.sheet .head b{font-size:17px}
.sheet .close{background:none;border:0;color:var(--pick);font-weight:600;font-size:17px;padding:10px 8px;cursor:pointer}
.qrwrap{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:24px 24px 12px;text-align:center}
.qrwrap h2{margin:0 0 6px;font-size:24px;line-height:1.2;letter-spacing:-.01em}
.qrwrap p{margin:0 0 22px;color:var(--muted);font-size:15px;max-width:30em}
.qrbox{width:min(80vw,340px);aspect-ratio:1;display:grid;place-items:center}
.qrbox svg{width:100%;height:100%}
.qrwrap .btn{margin-top:22px;min-width:220px}
.sheet iframe{flex:1;width:100%;border:0;background:var(--bg)}
"""

PICKER_JS = r"""
(function(){
  var CARDS = __CARDS__, BASE = __BASE__;
  var KEY = 'gk-cards-picked';
  var picked = [];
  try { picked = JSON.parse(localStorage.getItem(KEY) || '[]').filter(function(c){ return CARDS.some(function(x){ return x.c === c; }); }); } catch (e) {}
  var grid = document.getElementById('grid'), bar = document.getElementById('bar');
  var count = document.getElementById('count'), btnQR = document.getElementById('btn-qr'), btnShare = document.getElementById('btn-share');
  var allBtn = document.getElementById('all'), toastEl = document.querySelector('.toast');

  function toast(m){ toastEl.textContent = m; toastEl.classList.add('on'); clearTimeout(toastEl._h); toastEl._h = setTimeout(function(){ toastEl.classList.remove('on'); }, 2200); }
  function ordered(){ return CARDS.filter(function(x){ return picked.indexOf(x.c) > -1; }); }
  function link(){
    var sel = ordered();
    if (sel.length === 1) return BASE + '/' + sel[0].s + '/';
    return BASE + '/s/?c=' + sel.map(function(x){ return x.c; }).join('.');
  }
  function names(sel){
    var n = sel.map(function(x){ return x.n; });
    return n.length < 2 ? n.join('') : n.slice(0, -1).join(', ') + ' and ' + n[n.length - 1];
  }
  function render(){
    [].forEach.call(grid.querySelectorAll('.tile'), function(t){ t.setAttribute('aria-selected', picked.indexOf(t.dataset.c) > -1 ? 'true' : 'false'); });
    var n = picked.length;
    count.textContent = n === 0 ? 'Tap the cards you want to share' : n === 1 ? '1 card selected' : n + ' cards selected';
    btnQR.disabled = btnShare.disabled = n === 0;
    allBtn.textContent = n === CARDS.length ? 'Clear' : 'Select all';
    try { localStorage.setItem(KEY, JSON.stringify(picked)); } catch (e) {}
  }
  grid.addEventListener('click', function(e){
    var pv = e.target.closest('.pv');
    if (pv) { openPreview(pv.dataset.s, pv.dataset.n); return; }
    var b = e.target.closest('button.pick'); if (!b) return;
    var c = b.closest('.tile').dataset.c, i = picked.indexOf(c);
    if (i > -1) picked.splice(i, 1); else picked.push(c);
    render();
  });
  allBtn.addEventListener('click', function(){ picked = picked.length === CARDS.length ? [] : CARDS.map(function(x){ return x.c; }); render(); });

  // QR sheet
  var qrSheet = document.getElementById('qr-sheet'), qrBox = document.getElementById('qr-box');
  btnQR.addEventListener('click', function(){
    var sel = ordered(); if (!sel.length) return;
    var url = link();
    var q = qrcode(0, 'M'); q.addData(url); q.make();
    qrBox.innerHTML = q.createSvgTag({ cellSize: 8, margin: 2, scalable: true });
    var svg = qrBox.querySelector('svg'); if (svg) { svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', 'QR code linking to ' + url); }
    document.getElementById('qr-title').textContent = sel.length === 1 ? 'Scan for my ' + sel[0].n + ' card' : 'Scan for my cards';
    document.getElementById('qr-names').textContent = names(sel);
    open(qrSheet);
  });
  document.getElementById('qr-share').addEventListener('click', share);

  // Share
  function share(){
    var sel = ordered(); if (!sel.length) return;
    var url = link(), title = sel.length === 1 ? 'Gary Kerber, ' + sel[0].n : 'Gary Kerber\u2019s cards';
    var text = sel.length === 1 ? 'Here\u2019s my ' + sel[0].n + ' card:' : 'Here are my cards for ' + names(sel) + ':';
    if (navigator.share) { navigator.share({ title: title, text: text, url: url }).catch(function(){}); return; }
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(function(){ toast('Link copied'); }, function(){ toast(url); });
    else toast(url);
  }
  btnShare.addEventListener('click', share);

  // Preview
  var pvSheet = document.getElementById('pv-sheet'), frame = document.getElementById('pv-frame');
  function openPreview(slug, name){ frame.src = slug + '/'; document.getElementById('pv-title').textContent = name; open(pvSheet); }
  function open(s){ s.classList.add('on'); s.setAttribute('aria-hidden', 'false'); var c = s.querySelector('.close'); if (c) c.focus(); }
  function shut(s){ s.classList.remove('on'); s.setAttribute('aria-hidden', 'true'); if (s === pvSheet) setTimeout(function(){ frame.src = 'about:blank'; }, 260); }
  [].forEach.call(document.querySelectorAll('.sheet .close'), function(b){ b.addEventListener('click', function(){ shut(b.closest('.sheet')); }); });
  document.addEventListener('keydown', function(e){ if (e.key === 'Escape') [].forEach.call(document.querySelectorAll('.sheet.on'), shut); });

  render();
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(function(){});
})();
"""

CHECK = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" '
         'stroke-linejoin="round"><path d="m5.5 12.5 4 4 9-9.5"/></svg>')


def build_picker(cards, base, out, qr_js, version):
    data = [{"c": CODES[c["slug"]], "s": c["slug"], "n": c["company"]} for c in cards]
    tiles = "".join(
        f'<li class="tile" data-c="{CODES[c["slug"]]}" aria-selected="false">'
        f'<button class="pick" type="button" aria-label="Select {esc(c["company"])}">'
        f'<img src="{c["slug"]}/thumb.jpg" alt="" width="600" height="315" loading="eager">'
        f'<span class="nm">{esc(c["company"])}</span></button>'
        f'<span class="ck">{CHECK}</span>'
        f'<button class="pv" type="button" data-s="{c["slug"]}" data-n="{esc(c["company"])}">Preview</button></li>'
        for c in cards)
    js = PICKER_JS.replace("__CARDS__", json.dumps(data)).replace("__BASE__", json.dumps(base))
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>My cards</title>
<meta name="robots" content="noindex">
<meta name="theme-color" content="#F2F4F7">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Cards">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="manifest" href="app.webmanifest">
<link rel="apple-touch-icon" href="icon-180.png">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
<style>{APP_CSS}{PICKER_CSS}</style>
</head>
<body>
<header class="top">
<div><h1>My cards</h1><p>Pick one or more to share.</p></div>
<button class="all" id="all" type="button">Select all</button>
</header>
<ul class="grid" id="grid" aria-label="Your cards">{tiles}</ul>
<div class="bar" id="bar"><div class="in">
<p class="count" id="count" aria-live="polite"></p>
<button class="btn btn-soft" id="btn-share" type="button" disabled>{ic('share')}Share</button>
<button class="btn btn-main" id="btn-qr" type="button" disabled>{ic('qr')}QR code</button>
</div></div>
<section class="sheet" id="qr-sheet" aria-hidden="true" role="dialog" aria-labelledby="qr-title">
<div class="head"><b>Show this code</b><button class="close" type="button">Done</button></div>
<div class="qrwrap"><h2 id="qr-title"></h2><p id="qr-names"></p><div class="qrbox" id="qr-box"></div>
<button class="btn btn-soft" id="qr-share" type="button">{ic('share')}Send the link instead</button></div>
</section>
<section class="sheet" id="pv-sheet" aria-hidden="true" role="dialog" aria-labelledby="pv-title">
<div class="head"><b id="pv-title"></b><button class="close" type="button">Close</button></div>
<iframe id="pv-frame" title="Card preview" src="about:blank"></iframe>
</section>
<div class="toast" role="status" aria-live="polite"></div>
<script>{qr_js}</script>
<script>{js}</script>
<!-- build {version} -->
</body>
</html>
"""
    (out / "index.html").write_text(page, encoding="utf-8")

    manifest = {"name": "Gary Kerber's cards", "short_name": "Cards", "start_url": "./", "scope": "./",
                "display": "standalone", "background_color": "#F2F4F7", "theme_color": "#F2F4F7",
                "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                          {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
                          {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}
    (out / "app.webmanifest").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    shell = ["./", "index.html", "app.webmanifest", "icon-180.png", "icon-192.png"] + [f"{c['slug']}/thumb.jpg" for c in cards]
    sw = f"""const CACHE = 'cards-{version}';
const SHELL = {json.dumps(shell)};
self.addEventListener('install', e => {{ e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL))); self.skipWaiting(); }});
self.addEventListener('activate', e => {{ e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))); self.clients.claim(); }});
self.addEventListener('fetch', e => {{
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request).then(r => {{
    if (r.ok) {{ const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }}
    return r;
  }}).catch(() => caches.match(e.request, {{ ignoreSearch: true }})));
}});
"""
    (out / "sw.js").write_text(sw, encoding="utf-8")


# ------------------------------------------------------------------ the page recipients open
BUNDLE_CSS = """
.wrap{max-width:560px;margin:0 auto;padding:calc(14px + env(safe-area-inset-top)) 16px calc(28px + env(safe-area-inset-bottom))}
.me{background:#fff;border-radius:22px;padding:24px 20px 20px;box-shadow:0 1px 2px rgba(15,23,42,.06),0 0 0 1px var(--line)}
.me h1{margin:0;font-size:32px;line-height:1.1;font-weight:700;letter-spacing:-.02em}
.me .sub{margin:6px 0 0;color:var(--muted);font-size:15px}
.me .acts{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:18px}
.me .acts .btn-main{grid-column:1/-1}
.lead{margin:22px 4px 10px;color:var(--muted);font-size:15px}
.list{list-style:none;margin:0;padding:0;display:grid;gap:14px}
.biz a{display:block;background:#fff;border-radius:18px;overflow:hidden;color:inherit;text-decoration:none;
 box-shadow:0 1px 2px rgba(15,23,42,.06),0 0 0 1px var(--line)}
.biz img{display:block;width:100%;height:auto;aspect-ratio:1200/630;object-fit:cover;background:#dde3ea}
.biz .tx{padding:14px 16px 16px}
.biz b{display:block;font-size:17px;line-height:1.3}
.biz span{display:block;margin-top:4px;color:var(--muted);font-size:14.5px;line-height:1.45}
.biz em{display:block;margin-top:8px;font-style:normal;color:var(--pick);font-weight:600;font-size:15px}
.again{margin-top:18px;width:100%}
.empty{background:#fff;border-radius:18px;padding:22px 20px;box-shadow:0 0 0 1px var(--line)}
"""

BUNDLE_JS = r"""
(function(){
  var CARDS = __CARDS__, CELL = __CELL__;
  var raw = (new URLSearchParams(location.search).get('c') || '').toLowerCase().split(/[.,\s-]+/);
  var sel = CARDS.filter(function(x){ return raw.indexOf(x.c) > -1 || raw.indexOf(x.s) > -1; });
  if (sel.length === 1) { location.replace('../' + sel[0].s + '/'); return; }
  var list = document.getElementById('list'), lead = document.getElementById('lead'), save = document.getElementById('save');
  if (!sel.length) {
    lead.textContent = 'This link doesn\u2019t point to any of my cards. You can still save my number or call me.';
    save.href = 'v/' + CARDS.map(function(x){ return x.c; }).join('-') + '.vcf';
    return;
  }
  save.href = 'v/' + sel.map(function(x){ return x.c; }).join('-') + '.vcf';
  lead.textContent = 'Save contact adds one contact with all ' + sel.length + ' businesses. Tap a card to see its details.';
  list.innerHTML = sel.map(function(x){
    return '<li class="biz"><a href="../' + x.s + '/"><img src="../' + x.s + '/thumb.jpg" alt="" width="600" height="315">' +
      '<div class="tx"><b></b><span></span><em>Open card</em></div></a></li>';
  }).join('');
  [].forEach.call(list.querySelectorAll('.biz'), function(li, i){ li.querySelector('b').textContent = sel[i].n; li.querySelector('span').textContent = sel[i].p; });
  document.title = 'Gary Kerber | ' + sel.map(function(x){ return x.n; }).join(', ');
  var t = document.querySelector('.toast');
  document.getElementById('again').addEventListener('click', function(){
    var url = location.href.split('#')[0];
    if (navigator.share) { navigator.share({ title: document.title, url: url }).catch(function(){}); return; }
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(function(){ t.textContent = 'Link copied'; t.classList.add('on'); setTimeout(function(){ t.classList.remove('on'); }, 2200); });
  });
})();
"""


def build_bundle(cards, base, out, cell):
    d = out / "s"
    d.mkdir(parents=True, exist_ok=True)
    data = [{"c": CODES[c["slug"]], "s": c["slug"], "n": c["company"], "p": c["pitch"]} for c in cards]
    js = BUNDLE_JS.replace("__CARDS__", json.dumps(data)).replace("__CELL__", json.dumps(cell[1]))
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Gary Kerber's cards</title>
<meta name="description" content="Gary Kerber's business cards. Save his contact or open each card.">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#F2F4F7">
<meta property="og:type" content="profile">
<meta property="og:title" content="Gary Kerber's cards">
<meta property="og:description" content="Save my contact or open each card.">
<meta property="og:image" content="{base}/s/og.jpg">
<link rel="apple-touch-icon" href="../icon-180.png">
<style>{APP_CSS}{BUNDLE_CSS}</style>
</head>
<body>
<main class="wrap">
<section class="me">
<h1>Gary Kerber</h1>
<p class="sub">Cell {esc(cell[0])}</p>
<div class="acts">
<a class="btn btn-main" id="save" href="#">{ic('save')}Save contact</a>
<a class="btn btn-soft" href="tel:{cell[1]}">{ic('phone')}Call</a>
<a class="btn btn-soft" href="sms:{cell[1]}">{ic('text')}Text</a>
</div>
</section>
<p class="lead" id="lead"></p>
<ul class="list" id="list"></ul>
<button class="btn btn-soft again" id="again" type="button">{ic('share')}Share these cards</button>
</main>
<div class="toast" role="status" aria-live="polite"></div>
<script>{js}</script>
</body>
</html>
"""
    (d / "index.html").write_text(page, encoding="utf-8")


def build_app(cards, base, out, cell, root, work):
    # thumbnails from the link-preview images
    for c in cards:
        og = work / f"og-{c['slug']}.jpg"
        if og.exists():
            im = Image.open(og).convert("RGB").resize((600, 315), Image.LANCZOS)
            im.save(out / c["slug"] / "thumb.jpg", "JPEG", quality=80, optimize=True, progressive=True)
    # icons
    master = work / "icon-1024.png"
    if master.exists():
        im = Image.open(master).convert("RGB")
        for size in (180, 192, 512):
            im.resize((size, size), Image.LANCZOS).save(out / f"icon-{size}.png", optimize=True)
        pad = Image.new("RGB", (512, 512), im.getpixel((8, 8)))
        inner = im.resize((410, 410), Image.LANCZOS)
        pad.paste(inner, (51, 51))
        pad.save(out / "icon-maskable-512.png", optimize=True)
    gog = work / "og-bundle.jpg"
    (out / "s").mkdir(parents=True, exist_ok=True)
    if gog.exists():
        Image.open(gog).convert("RGB").save(out / "s" / "og.jpg", "JPEG", quality=84, optimize=True)
    qr_js = (root / "vendor" / "qrcode.min.js").read_text(encoding="utf-8")
    import time
    version = hashlib.sha1(str(time.time()).encode()).hexdigest()[:8]
    build_picker(cards, base, out, qr_js, version)
    build_bundle(cards, base, out, cell)
    return build_combined(cards, base, out, cell[1], work)
