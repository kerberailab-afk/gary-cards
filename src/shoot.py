#!/usr/bin/env python3
"""Preview harness: screenshots each card at phone size, renders link-preview
images (og) and contact photos. Fonts come from local copies, not Google."""
import asyncio
import functools
import http.server
import sys
import threading
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
SHOTS = ROOT / "shots"
WORK = ROOT / "work"
NM = ROOT / "fontpkgs" / "node_modules"
PORT = 8765

FACES = [
    ("Archivo", "@fontsource-variable/archivo/files/archivo-latin-wdth-normal.woff2", "100 900", "62% 125%"),
    ("Manrope", "@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2", "200 800", None),
    ("Inter", "@fontsource-variable/inter/files/inter-latin-wght-normal.woff2", "100 900", None),
    ("Space Grotesk", "@fontsource-variable/space-grotesk/files/space-grotesk-latin-wght-normal.woff2", "300 700", None),
    ("Montserrat", "@fontsource-variable/montserrat/files/montserrat-latin-wght-normal.woff2", "100 900", None),
    ("Public Sans", "@fontsource-variable/public-sans/files/public-sans-latin-wght-normal.woff2", "100 900", None),
]
for w in (400, 500, 600, 700):
    FACES.append(("IBM Plex Sans", f"@fontsource/ibm-plex-sans/files/ibm-plex-sans-latin-{w}-normal.woff2", str(w), None))
for w in (700, 800):
    FACES.append(("Barlow Condensed", f"@fontsource/barlow-condensed/files/barlow-condensed-latin-{w}-normal.woff2", str(w), None))
for w in (400, 500, 600):
    FACES.append(("Barlow", f"@fontsource/barlow/files/barlow-latin-{w}-normal.woff2", str(w), None))

FONT_CSS = "\n".join(
    "@font-face{font-family:'%s';src:url(https://fonts.local/%s) format('woff2');font-weight:%s;%sfont-display:block}"
    % (fam, path, wt, f"font-stretch:{st};" if st else "") for fam, path, wt, st in FACES)

PHOTO = {
    "spire": ("#0B1B33", '<img src="{u}/spire/spire-logo-white.png" style="width:224px">'),
    "mrgc": ("#000", '<div style="text-align:center;color:#fff;font-family:Barlow Condensed"><div style="font:800 96px/.8 Barlow Condensed">MRGC</div>'
                     '<div style="height:2px;background:#B08D57;margin:12px 0 9px"></div><div style="font:700 17px/1 Barlow Condensed;letter-spacing:.6em;margin-right:-.6em">GROUP</div></div>'),
    "sheetrisk": ("#0F2C50", '<img src="{u}/_brand/sheetrisk-icon.png" style="width:262px;image-rendering:auto">'),
    "gclevel": ("#0E1726", '<img src="{u}/gclevel/gc-level-logo@3x.png" style="width:268px">'),
    "surgency": ("#0F1A17", '<div style="font:700 50px/1 Space Grotesk;color:#fff;letter-spacing:-.03em">Surgency</div>'),
    "recon": ("#FBF7EF", '<img src="{u}/recon/recon-logo.png" style="width:236px">'),
    "dealmap": ("#0A8F63", '<img src="{u}/dealmap/idm-icon.png" style="width:320px;height:320px">'),
    "unit561": ("#0B1A1E", '<div style="font-family:Manrope;line-height:1.05;text-align:left"><div style="font:800 54px/1.05 Manrope;color:#EAF4F5;letter-spacing:-.03em">Unit 561</div>'
                           '<div style="font:700 13px/1.2 Manrope;color:#5ED0D9;letter-spacing:.07em;text-transform:uppercase;margin-top:6px">We buy Florida property</div></div>'),
}

FAN = """<g transform="translate(512 560)">
 <g transform="rotate(-17)" filter="url(#sh)"><rect x="-300" y="-185" width="600" height="370" rx="46" fill="#0F7F8C"/></g>
 <g transform="rotate(-7) translate(0 -10)" filter="url(#sh)"><rect x="-300" y="-185" width="600" height="370" rx="46" fill="#0057B8"/></g>
 <g transform="rotate(4) translate(0 -18)" filter="url(#sh)"><rect x="-300" y="-185" width="600" height="370" rx="46" fill="#F7F8FA"/>
  <circle cx="-172" cy="-42" r="62" fill="#E4BC62"/><rect x="-82" y="-80" width="300" height="34" rx="17" fill="#1E2733"/>
  <rect x="-82" y="-20" width="220" height="26" rx="13" fill="#B8C2CE"/><rect x="-234" y="92" width="454" height="22" rx="11" fill="#D5DCE4"/></g>
</g>"""
DEFS = """<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#222C39"/><stop offset="1" stop-color="#0B1016"/></linearGradient>
<filter id="sh" x="-25%" y="-25%" width="150%" height="170%"><feDropShadow dx="0" dy="18" stdDeviation="22" flood-color="#000" flood-opacity=".45"/></filter></defs>"""
HEAD = '<!doctype html><html><head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?x"><style>html,body{margin:0}</style></head><body>'
APP_ART = [
    ("icon-1024", (1024, 1024), HEAD + f'<svg width="1024" height="1024" viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg">{DEFS}'
     f'<rect width="1024" height="1024" fill="url(#bg)"/>{FAN}</svg></body></html>'),
    ("photo-gk-jpg", (320, 320), HEAD + '<div style="width:320px;height:320px;background:linear-gradient(135deg,#222C39,#0B1016);display:grid;place-items:center">'
     '<div style="text-align:center"><div style="font:700 128px/1 Inter;color:#fff;letter-spacing:-.04em">GK</div>'
     '<div style="width:64px;height:6px;border-radius:3px;background:#E4BC62;margin:16px auto 0"></div></div></div></body></html>'),
    ("og-bundle-jpg", (1200, 630), HEAD + '<div style="position:relative;width:1200px;height:630px;background:linear-gradient(135deg,#222C39,#0B1016);overflow:hidden">'
     f'<svg style="position:absolute;left:-40px;top:-10px" width="640" height="640" viewBox="0 0 1024 1024">{DEFS}{FAN}</svg>'
     '<div style="position:absolute;left:600px;top:212px;color:#fff;font-family:Inter"><div style="font:800 92px/1 Inter;letter-spacing:-.035em">Gary Kerber</div>'
     '<div style="font:500 40px/1.3 Inter;color:#B8C2CE;margin-top:18px">Business cards</div></div></div></body></html>'),
]


def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(SITE))
    h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


async def wire_fonts(ctx):
    async def gcss(route):
        await route.fulfill(status=200, content_type="text/css", body=FONT_CSS)

    async def local(route):
        rel = route.request.url.split("https://fonts.local/", 1)[1]
        await route.fulfill(status=200, content_type="font/woff2", body=(NM / rel).read_bytes())

    await ctx.route("https://fonts.googleapis.com/**", gcss)
    await ctx.route("https://fonts.gstatic.com/**", lambda r: r.abort())
    await ctx.route("https://fonts.local/**", local)


async def main(mode):
    SHOTS.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    slugs = [p.name for p in sorted(SITE.iterdir()) if p.is_dir() and not p.name.startswith("_") and p.name != "s"]
    srv = serve()
    base = f"http://127.0.0.1:{PORT}"
    async with async_playwright() as pw:
        br = await pw.chromium.launch()
        if mode in ("all", "assets"):
            ctx = await br.new_context(viewport={"width": 430, "height": 900}, device_scale_factor=1200 / 430)
            await wire_fonts(ctx)
            pg = await ctx.new_page()
            for s in slugs:
                await pg.goto(f"{base}/{s}/", wait_until="networkidle")
                await pg.add_style_tag(content=".cover{height:226px!important}body{padding:0!important}.card{border-radius:0!important}")
                await pg.evaluate("document.fonts.ready")
                tmp = WORK / f"og-{s}.png"
                await pg.locator(".cover").screenshot(path=str(tmp))
                Image.open(tmp).convert("RGB").resize((1200, 630), Image.LANCZOS).save(WORK / f"og-{s}.jpg", "JPEG", quality=84, optimize=True)
                tmp.unlink()
            await ctx.close()
            import shutil
            shutil.copytree(ROOT / "brand", SITE / "_brand", dirs_exist_ok=True)
            ctx = await br.new_context(viewport={"width": 320, "height": 320}, device_scale_factor=1)
            await wire_fonts(ctx)
            pg = await ctx.new_page()
            for s, (bg, inner) in PHOTO.items():
                doc = ('<!doctype html><html><head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?x">'
                       f'<style>html,body{{margin:0;height:100%}}body{{background:{bg};display:grid;place-items:center}}</style>'
                       f'</head><body>{inner.format(u=base)}</body></html>')
                await pg.set_content(doc, wait_until="networkidle")
                await pg.evaluate("document.fonts.ready")
                tmp = WORK / f"photo-{s}.png"
                await pg.screenshot(path=str(tmp))
                Image.open(tmp).convert("RGB").save(WORK / f"photo-{s}.jpg", "JPEG", quality=86, optimize=True)
                tmp.unlink()
            await ctx.close()
            shutil.rmtree(SITE / "_brand", ignore_errors=True)
        if mode in ("all", "cards"):
            ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                       is_mobile=True, has_touch=True)
            await wire_fonts(ctx)
            pg = await ctx.new_page()
            for s in slugs:
                await pg.goto(f"{base}/{s}/", wait_until="networkidle")
                await pg.evaluate("document.fonts.ready")
                await pg.screenshot(path=str(SHOTS / f"card-{s}.png"), full_page=True)
            await ctx.close()
            ctx = await br.new_context(viewport={"width": 1280, "height": 1000}, device_scale_factor=1)
            await wire_fonts(ctx)
            pg = await ctx.new_page()
            for s in slugs:
                await pg.goto(f"{base}/{s}/", wait_until="networkidle")
                await pg.evaluate("document.fonts.ready")
                await pg.screenshot(path=str(SHOTS / f"desk-{s}.png"), full_page=True)
            await ctx.close()
        if mode in ("all", "app"):
            for name, (w, h), doc in APP_ART:
                ctx = await br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
                await wire_fonts(ctx)
                pg = await ctx.new_page()
                await pg.set_content(doc, wait_until="networkidle")
                await pg.evaluate("document.fonts.ready")
                tmp = WORK / f"{name}.png"
                await pg.screenshot(path=str(tmp))
                im = Image.open(tmp).convert("RGB")
                if name.endswith("-jpg"):
                    im.save(WORK / (name[:-4] + ".jpg"), "JPEG", quality=86, optimize=True); tmp.unlink()
                await ctx.close()
        if mode in ("all", "appshots"):
            ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            await wire_fonts(ctx)
            pg = await ctx.new_page()
            await pg.goto(f"{base}/", wait_until="networkidle")
            await pg.evaluate("localStorage.clear()")
            await pg.goto(f"{base}/", wait_until="networkidle")
            await pg.screenshot(path=str(SHOTS / "app-1-empty.png"))
            for c in ("sr", "gl", "dm"):
                await pg.click(f'.tile[data-c="{c}"] button.pick')
            await pg.screenshot(path=str(SHOTS / "app-2-picked.png"))
            await pg.click("#btn-qr"); await pg.wait_for_timeout(400)
            await pg.screenshot(path=str(SHOTS / "app-3-qr.png"))
            await pg.click("#qr-sheet .close"); await pg.wait_for_timeout(300)
            await pg.click('.tile[data-c="u5"] .pv'); await pg.wait_for_timeout(900)
            await pg.screenshot(path=str(SHOTS / "app-4-preview.png"))
            await pg.goto(f"{base}/s/?c=sr.gl.dm", wait_until="networkidle")
            await pg.screenshot(path=str(SHOTS / "app-5-shared.png"), full_page=True)
            await ctx.close()
        await br.close()
    srv.shutdown()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "all"))
