#!/usr/bin/env python3
"""Builds Gary Kerber's digital business cards: one folder per business.

Usage: python3 build.py [--base https://surgency.cloud/cards] [--out site]
Each card folder gets index.html, a .vcf contact file and its assets.
"""
import argparse
import html
import math
import random
import shutil
from pathlib import Path

import segno
from PIL import Image

ROOT = Path(__file__).resolve().parent
BRAND = ROOT / "brand"

FIRST, LAST = "Gary", "Kerber"
CELL = ("(718) 490-0678", "+17184900678")


def esc(s):
    return html.escape(s, quote=True)


# ---------------------------------------------------------------- icons
ICON = {
    "phone": '<path d="M6.6 3.5h2.6l1.6 4.3-2 1.3a10.8 10.8 0 0 0 6.1 6.1l1.3-2 4.3 1.6v2.6a1.9 1.9 0 0 1-2 1.9A16.3 16.3 0 0 1 4.6 5.5a1.9 1.9 0 0 1 2-2z"/>',
    "text": '<path d="M4.5 5.5h15v10.5H9.2L5.6 19.2v-3.2H4.5z"/>',
    "mail": '<rect x="3.5" y="5.5" width="17" height="13" rx="1.5"/><path d="m4 6.5 8 6.2 8-6.2"/>',
    "web": '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.4 2.4 3.6 5.2 3.6 8.5s-1.2 6.1-3.6 8.5c-2.4-2.4-3.6-5.2-3.6-8.5S9.6 5.9 12 3.5z"/>',
    "pin": '<path d="M12 20.5s-6.5-5.8-6.5-11a6.5 6.5 0 0 1 13 0c0 5.2-6.5 11-6.5 11z"/><circle cx="12" cy="9.5" r="2.3"/>',
    "out": '<path d="M13.5 4.5h6v6M19.5 4.5l-8.5 8.5M17.5 13.5v5a1 1 0 0 1-1 1h-11a1 1 0 0 1-1-1v-11a1 1 0 0 1 1-1h5"/>',
    "save": '<circle cx="9.5" cy="8.5" r="3.6"/><path d="M3.5 19.5a6 6 0 0 1 12 0M18.5 8v6M15.5 11h6"/>',
    "share": '<path d="M12 3.5v11M7.8 7.7 12 3.5l4.2 4.2M5.5 12.5v6a1.5 1.5 0 0 0 1.5 1.5h10a1.5 1.5 0 0 0 1.5-1.5v-6"/>',
    "qr": '<rect x="4" y="4" width="6" height="6" rx=".6"/><rect x="14" y="4" width="6" height="6" rx=".6"/><rect x="4" y="14" width="6" height="6" rx=".6"/><path d="M14 14h2.5v2.5H14zM17.5 17.5H20V20h-2.5zM14 18.5v1.5M20 14v1.5"/>',
}


def icon(name, cls="ic"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICON[name]}</svg>')


# ---------------------------------------------------------------- cover motifs
def motif_gclevel():
    rnd = random.Random(7)
    rows = [20 + 26 * i for i in range(9)]
    cols = [150, 222, 294, 366]
    g = []
    for y in rows:
        if y == 124:
            continue
        g.append(f'<line x1="0" y1="{y}" x2="440" y2="{y}"/>')
    for x in cols:
        g.append(f'<line x1="{x}" y1="0" x2="{x}" y2="240"/>')
    bars = []
    for ri, y in enumerate(rows[:-1]):
        lit = False
        if 85 <= y <= 145:
            continue
        for ci, x in enumerate([0] + cols):
            w = rnd.randint(16, 46) if ci else rnd.randint(54, 96)
            x0 = (x + 14) if ci else 26
            op = ".62" if lit else ".13"
            bars.append(f'<rect x="{x0}" y="{y + 11}" width="{w}" height="4" rx="2" fill="#fff" fill-opacity="{op}"/>')
    return ('<svg class="motif" viewBox="0 0 440 240" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            f'<g stroke="#fff" stroke-opacity=".08" stroke-width="1">{"".join(g)}</g>{"".join(bars)}</svg>')


def cloud_path(x0, y0, x1, y1, step=15):
    pts = []
    def edge(ax, ay, bx, by):
        n = max(2, round(math.hypot(bx - ax, by - ay) / step))
        for i in range(n):
            pts.append((ax + (bx - ax) * i / n, ay + (by - ay) * i / n))
    edge(x0, y0, x1, y0); edge(x1, y0, x1, y1); edge(x1, y1, x0, y1); edge(x0, y1, x0, y0)
    d = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(len(pts)):
        ax, ay = pts[i]; bx, by = pts[(i + 1) % len(pts)]
        r = math.hypot(bx - ax, by - ay) * 0.62
        d.append(f"A{r:.1f} {r:.1f} 0 0 1 {bx:.1f} {by:.1f}")
    return "".join(d) + "Z"


def motif_sheetrisk():
    dash = 'stroke-dasharray="6 5"'
    marks = [(196, 108, "A"), (286, 108, "B"), (384, 108, "C"), (162, 170, "1")]
    circles = "".join(f'<circle cx="{x}" cy="{y}" r="9"/>' for x, y, _ in marks)
    letters = "".join(f'<text x="{x}" y="{y + 3.5}">{t}</text>' for x, y, t in marks)
    font = 'font-family="IBM Plex Sans, sans-serif" text-anchor="middle"'
    return ('<svg class="motif" viewBox="0 0 440 240" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            '<g fill="none" stroke="#fff">'
            '<rect x="10" y="10" width="420" height="220" stroke-opacity=".24"/>'
            '<rect x="16" y="16" width="408" height="208" stroke-opacity=".12"/>'
            f'<g stroke-opacity=".14" {dash}><path d="M196 118V224M286 118V224M384 118V224M172 170H414"/></g>'
            '<g stroke-opacity=".3" stroke-width="3"><path d="M196 128H384V224M196 224V128M286 128V158M286 182V224"/></g>'
            f'<g stroke-opacity=".3">{circles}</g>'
            f'<path d="{cloud_path(300, 140, 370, 204)}" stroke="#FF953A" stroke-width="2"/>'
            '<path d="M395 152l9-16 9 16z" stroke="#FF953A" stroke-width="1.6"/>'
            '</g>'
            f'<g fill="#fff" fill-opacity=".42" font-size="10" {font}>{letters}</g>'
            f'<text x="404" y="149" fill="#FF953A" font-size="9" font-weight="600" {font}>1</text>'
            '</svg>')


def motif_surgency():
    pts = [(0, 176), (60, 174), (110, 178), (150, 170), (182, 176), (206, 150), (226, 112),
           (246, 74), (268, 92), (292, 70), (330, 58), (380, 52), (440, 44)]
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    area = d + " L440 240 L0 240Z"
    lines = "".join(f'<line x1="0" y1="{y}" x2="440" y2="{y}"/>' for y in (60, 110, 160, 210))
    return ('<svg class="motif" viewBox="0 0 440 240" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            '<defs><linearGradient id="sg" x1="0" x2="1"><stop offset=".35" stop-color="#19B47F"/>'
            '<stop offset="1" stop-color="#D9B24C"/></linearGradient>'
            '<linearGradient id="sa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#19B47F" stop-opacity=".22"/>'
            '<stop offset="1" stop-color="#19B47F" stop-opacity="0"/></linearGradient></defs>'
            f'<g stroke="#fff" stroke-opacity=".06">{lines}</g>'
            f'<path d="{area}" fill="url(#sa)"/>'
            f'<path d="{d}" fill="none" stroke="url(#sg)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'
            '<circle cx="440" cy="44" r="0"/></svg>')


def motif_dealmap():
    streets = "".join(f'<line x1="{x}" y1="-30" x2="{x + 70}" y2="270"/>' for x in range(-60, 500, 78))
    streets += "".join(f'<line x1="-20" y1="{y}" x2="460" y2="{y - 52}"/>' for y in range(20, 340, 62))
    return ('<svg class="motif" viewBox="0 0 440 240" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            f'<g stroke="#fff" stroke-opacity=".13" stroke-width="2">{streets}</g>'
            '</svg>')


def motif_unit561():
    return ('<svg class="motif" viewBox="0 0 440 240" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            '<defs><linearGradient id="un" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F6C459"/>'
            '<stop offset="1" stop-color="#D98A14"/></linearGradient></defs>'
            '<circle cx="344" cy="168" r="70" fill="url(#un)" fill-opacity=".9"/>'
            '<path d="M0 206H440" stroke="#5ED0D9" stroke-opacity=".35" stroke-width="2"/>'
            '<g fill="#0B1A1E" stroke="#5ED0D9" stroke-width="2.4" stroke-linejoin="round">'
            '<path d="M286 206V150l48-38 50 40v54z"/>'
            '<path d="M276 158l58-50 62 50" fill="none"/>'
            '<path d="M322 206v-34h22v34" fill="none"/>'
            '<rect x="296" y="160" width="18" height="18"/><rect x="356" y="160" width="18" height="18"/></g>'
            '<g stroke="#F6C459" stroke-width="3" stroke-linecap="round"><path d="M293 163l24 12M293 175l24-12"/></g>'
            '<path d="M341 132l14-11" stroke="#11323B" stroke-width="4" stroke-linecap="round"/>'
            '</svg>')


# ---------------------------------------------------------------- the cards
CARDS = [
    dict(
        slug="spire", company="Spire Constructors", title="Co-owner",
        pitch="Commercial buildings, tenant fit-outs, custom homes and ADUs across Florida.",
        phones=[("Office", "(844) SPIRE-GC", "+18447747342")],
        email="gkerber@spireconstructors.com",
        website=("spireconstructors.com", "https://spireconstructors.com"),
        links=[("Portfolio", "See our work", "https://spireconstructors.com/portfolio"),
               ("Free, no obligation", "Book a consultation", "https://spireconstructors.com/portfolio#contact")],
        address=("1555 Palm Beach Lakes Blvd", "West Palm Beach", "FL", "33401"),
        fine="Florida Certified General Contractor, license CGC1539625",
        note="Florida Certified General Contractor, license CGC1539625.",
        fonts="family=Archivo:wdth,wght@100..125,700..800&family=Manrope:wght@400;500;600;700",
        theme="#0B1B33",
        cover="photo", logo="spire-logo-white.png", photo="cover.jpg",
        tagline="Built to a Higher Standard.",
        css="""
.b-spire{--page:#0B1B33;--ink:#0E2A4F;--muted:#56606E;--line:#DFE5EC;--accent:#0057B8;--accent-ink:#fff;
 --soft:#EAF1FA;--r:10px;--display:'Archivo',system-ui,sans-serif;--body:'Manrope',system-ui,sans-serif}
.b-spire .name{font-stretch:112%;font-weight:800;letter-spacing:-.01em}
.b-spire .cover{height:270px;background:#0B1B33}
.b-spire .cover .photo{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:58% 50%}
.b-spire .cover::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(11,27,51,.55) 0%,rgba(11,27,51,.08) 38%,rgba(11,27,51,.88) 100%)}
.b-spire .cover .logo{position:absolute;z-index:1;top:22px;left:24px;width:132px;height:auto}
.b-spire .cover .tag{position:absolute;z-index:1;left:24px;right:24px;bottom:20px;margin:0;color:#fff;
 font:800 26px/1.08 var(--display);font-stretch:118%;letter-spacing:-.01em;text-wrap:balance}
.b-spire .cover .tag i{display:block;width:44px;height:3px;margin:0 0 12px;background:linear-gradient(90deg,#E4BC62,#B9852B);border-radius:2px}
""",
    ),
    dict(
        slug="mrgc", company="MRGC Group", title="",
        pitch="Building trust through quality work. Commercial new construction, renovation and restoration.",
        phones=[("Office", "(844) MRGC-USA", "+18446742872")],
        email="gary@mrgcgroup.com",
        website=("mrgcgroup.com", "https://mrgcgroup.com"),
        links=[], address=None, fine="",
        note="",
        fonts="family=Barlow+Condensed:wght@700;800&family=Barlow:wght@400;500;600",
        theme="#000000",
        cover="mrgc",
        css="""
.b-mrgc{--page:#000;--ink:#000;--muted:#585858;--line:#E6E6E6;--accent:#000;--accent-ink:#fff;--soft:#F2F2F2;
 --r:0px;--display:'Barlow Condensed',system-ui,sans-serif;--body:'Barlow',system-ui,sans-serif}
.b-mrgc .name{font-weight:800;font-size:40px;letter-spacing:.005em}
.b-mrgc .cover{height:236px;background:#000;display:flex;flex-direction:column;justify-content:flex-end;padding:0 24px 26px}
.b-mrgc .wm{margin:0;color:#fff;font:800 118px/.8 var(--display);letter-spacing:-.015em}
.b-mrgc .wm-rule{height:2px;width:100%;margin:16px 0 12px;background:#B08D57}
.b-mrgc .wm-sub{margin:0;color:#fff;font:700 20px/1 var(--display);letter-spacing:.62em}
.b-mrgc .save{border:2px solid #000}
""",
    ),
    dict(
        slug="sheetrisk", company="SheetRisk", title="",
        pitch="Catch the conflicts before the GC does. The leading AI construction drawing reader for the people whose profits depend on it.",
        phones=[("Phone, 24/7", "(855) 55-SHEET", "+18555574338")],
        email="info@sheetrisk.com",
        website=("sheetrisk.com", "https://sheetrisk.com"),
        links=[("No sign-up", "Try an interactive report", "https://sheetrisk.com/demo#try"),
               ("30 minutes", "Book a demo", "https://sheetrisk.com/book-a-demo")],
        address=None,
        fine="Eastbridge Partners LLC d/b/a SheetRisk",
        note="",
        fonts="family=Archivo:wdth,wght@100..125,700..800&family=Manrope:wght@400;500;600;700",
        theme="#0B1B33",
        cover="sheetrisk", mark="sheetrisk-mark-dark.svg",
        css="""
.b-sheetrisk{--page:#0B1B33;--ink:#0E2A4F;--muted:#56606E;--line:#DFE5EC;--accent:#0E2A4F;--accent-ink:#fff;--soft:#EAF1FA;
 --r:999px;--display:'Archivo',system-ui,sans-serif;--body:'Manrope',system-ui,sans-serif}
.b-sheetrisk .name{font-weight:800;font-stretch:112%;letter-spacing:-.005em}
.b-sheetrisk .cover{height:236px;background:#0B1B33}
.b-sheetrisk .lockup{position:absolute;z-index:1;left:24px;top:24px;display:flex;align-items:center;gap:12px;margin:0}
.b-sheetrisk .lockup .mk{width:66px;height:51px;flex:none}
.b-sheetrisk .lockup .lt{display:flex;flex-direction:column;line-height:1}
.b-sheetrisk .lockup .nm{font:800 33px/1 var(--display);font-stretch:112%;letter-spacing:.01em;color:#fff}
.b-sheetrisk .lockup .rk{color:#FF953A}
.b-sheetrisk .lockup .ds{font:700 10.5px/1 var(--display);font-stretch:104%;letter-spacing:.34em;color:#B4C2D4;margin-top:8px}
""",
    ),
    dict(
        slug="gclevel", company="GC Level", title="",
        pitch="The one leveling sheet for every bid on the job, no matter how it arrived, with the scope drafted from the drawings before the job goes out.",
        phones=[],
        email="admin@gclevel.com",
        website=("gclevel.com", "https://gclevel.com"),
        links=[], address=None, fine="", note="",
        fonts="family=Inter:wght@400;500;600;700;800",
        theme="#0E1726",
        cover="gclevel", logo="gc-level-logo@3x.png",
        css="""
.b-gclevel{--page:#0E1726;--ink:#0E1726;--muted:#5B6779;--line:#E3E8F0;--accent:#2563EB;--accent-ink:#fff;--soft:#E8EFFD;
 --r:8px;--display:'Inter',system-ui,sans-serif;--body:'Inter',system-ui,sans-serif}
.b-gclevel .name{font-weight:800;letter-spacing:-.025em}
.b-gclevel .cover{height:236px;background:#0E1726}
.b-gclevel .band{position:absolute;z-index:1;left:0;right:0;top:100px;height:52px;display:flex;align-items:center;
 padding-left:24px;background:rgba(37,99,235,.46);box-shadow:inset 0 1px 0 rgba(147,183,255,.45),inset 0 -1px 0 rgba(147,183,255,.45)}
.b-gclevel .band .logo{width:268px;height:auto}
""",
    ),
    dict(
        slug="surgency", company="Surgency", title="",
        pitch="AI-powered websites, CRM, AI phone assistants and marketing automation for growing businesses.",
        phones=[], email="",
        website=("surgency.ai", "https://surgency.ai"),
        links=[], address=None, fine="", note="",
        fonts="family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600",
        theme="#0F1A17",
        cover="surgency",
        css="""
.b-surgency{--page:#E9EEEB;--ink:#0F1A17;--muted:#56635D;--line:#DCE3DF;--accent:#0B7A55;--accent-ink:#fff;--soft:#E4F2EC;
 --r:14px;--display:'Space Grotesk',system-ui,sans-serif;--body:'Inter',system-ui,sans-serif;--surface:#F7F9F8}
.b-surgency .name{font-weight:700;letter-spacing:-.02em}
.b-surgency .cover{height:236px;background:#0F1A17}
.b-surgency .wm{position:absolute;z-index:1;left:26px;top:26px;margin:0;color:#fff;font:700 42px/1 var(--display);letter-spacing:-.03em}
""",
    ),
    dict(
        slug="recon", company="RECon Group", title="",
        pitch="South Florida Real Estate & Construction Network. Events, news, networking and a members hub.",
        phones=[], email="",
        website=("recon.surgency.cloud", "https://recon.surgency.cloud"),
        site_label="Members hub",
        links=[],
        address=("Mandel Public Library, 411 Clematis St", "West Palm Beach", "FL", ""),
        address_label="Education Series",
        fine="", note="",
        fonts="family=Montserrat:wght@600;700;800&family=Inter:wght@400;500;600",
        theme="#F4EAD7",
        cover="recon", logo="recon-logo.png",
        css="""
.b-recon{--page:linear-gradient(160deg,#F6EAD2 0%,#FBF8F1 46%,#DCEBF7 100%);--ink:#2B2A2D;--muted:#5E5A54;
 --line:rgba(70,55,30,.14);--accent:#8A5F22;--accent-ink:#fff;--soft:rgba(168,116,42,.10);--r:999px;
 --display:'Montserrat',system-ui,sans-serif;--body:'Inter',system-ui,sans-serif;--surface:rgba(255,255,255,.74)}
.b-recon .card{backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}
.b-recon .name{font-weight:800;letter-spacing:-.02em}
.b-recon .cover{height:250px;background:linear-gradient(120deg,#F3E2C2 0%,#FDFBF6 52%,#D6E8F6 100%);display:grid;place-items:center}
.b-recon .cover .logo{width:236px;height:auto;filter:drop-shadow(0 10px 18px rgba(80,60,20,.16))}
.b-recon .save{background:linear-gradient(180deg,#A8742A,#8A5F22)}
.b-recon .row .k{color:#7A6440}
""",
    ),
    dict(
        slug="dealmap", company="InvestorDealMap", title="",
        pitch="Zoning, proposed rezonings, flood zones and the deals that pass your rules, all on one map.",
        phones=[], email="admin@investordealmap.com",
        website=("investordealmap.com", "https://investordealmap.com"),
        links=[], address=None, fine="", note="",
        fonts="",
        theme="#047857",
        cover="dealmap", logo="idm-icon.png",
        css="""
.b-dealmap{--page:#06402F;--ink:#16202B;--muted:#5B6876;--line:#E3E8EC;--accent:#047857;--accent-ink:#fff;--soft:#E6F4EE;
 --r:10px;--display:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;--body:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}
.b-dealmap .name{font-weight:700;letter-spacing:-.02em}
.b-dealmap .cover{height:236px;background:linear-gradient(145deg,#12B07D 0%,#0A8F63 48%,#047857 100%)}
.b-dealmap .lockup{position:absolute;z-index:1;left:24px;bottom:26px;display:flex;align-items:center;gap:14px;margin:0}
.b-dealmap .lockup .logo{width:64px;height:64px;border-radius:15px;box-shadow:0 10px 24px -10px rgba(0,40,25,.7),0 0 0 1px rgba(255,255,255,.22)}
.b-dealmap .lockup .wm{font:650 29px/1.1 var(--display);letter-spacing:-.012em;color:#fff}
""",
    ),
    dict(
        slug="unit561", company="Unit 561", title="",
        pitch="We buy Florida property for cash. Top dollar for the houses nobody else wants, bought as-is with no fees or commissions.",
        phones=[("Phone", "(855) 561-DEAL", "+18555613325")],
        email="deals@unit561.com",
        website=("unit561.com", "https://unit561.com"),
        links=[],  # add ("No obligation", "Get my cash offer", "https://unit561.com/#offer") once the site's form is connected
        address=None,
        fine="Licensed Florida general contractor, CGC1539625. Based in Palm Beach County and buying across Florida.",
        note="Florida cash buyer. We buy property as-is.",
        fonts="family=Manrope:wght@500;600;700;800",
        theme="#0B1A1E",
        cover="unit561",
        css="""
.b-unit561{--page:#0B1A1E;--ink:#11323B;--muted:#54656D;--line:#DCE6E8;--accent:#0F7F8C;--accent-ink:#fff;--soft:#E7F2F3;
 --r:999px;--display:'Manrope',system-ui,sans-serif;--body:'Manrope',system-ui,sans-serif}
.b-unit561 .name{font-weight:800;letter-spacing:-.03em}
.b-unit561 .save{background:linear-gradient(120deg,#0F7F8C,#19A3B0);font-weight:800;box-shadow:0 12px 26px -12px rgba(15,127,140,.75)}
.b-unit561 .trio a:first-child{background:linear-gradient(120deg,#F6C459,#D98A14);color:#2A1D02}
.b-unit561 .cover{height:236px;background:linear-gradient(160deg,#0B1A1E 0%,#11323B 100%)}
.b-unit561 .mark{position:absolute;z-index:1;left:24px;top:24px;display:flex;flex-direction:column;line-height:1.05;margin:0}
.b-unit561 .mark b{color:#EAF4F5;font:800 42px/1.05 var(--display);letter-spacing:-.03em}
.b-unit561 .mark span{margin-top:6px;color:#5ED0D9;font:700 12.5px/1.2 var(--display);letter-spacing:.07em;text-transform:uppercase}
""",
    ),
]

BASE_CSS = """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;background:var(--page);color:var(--ink);font:400 16px/1.5 var(--body);
 -webkit-font-smoothing:antialiased;display:flex;justify-content:center;align-items:flex-start;padding:40px 16px}
.card{position:relative;display:flex;flex-direction:column;width:100%;max-width:430px;background:var(--surface,#fff);border-radius:22px;overflow:hidden;
 box-shadow:0 30px 70px -24px rgba(0,0,0,.45)}
.cover{position:relative;overflow:hidden}
.cover .motif{position:absolute;inset:0;width:100%;height:100%}
.who{padding:24px 24px 4px}
.name{margin:0;font-family:var(--display);font-size:34px;line-height:1.05}
.role{margin:8px 0 0;font-weight:600;font-size:16px}
.pitch{margin:10px 0 0;color:var(--muted);font-size:15px;line-height:1.5;max-width:34em}
.actions{padding:20px 24px 6px;display:grid;gap:10px}
.btn{display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:0 14px;border-radius:var(--r);
 font:600 15px/1 var(--body);text-decoration:none;cursor:pointer;-webkit-tap-highlight-color:transparent}
.save{background:var(--accent);color:var(--accent-ink);min-height:54px;font-size:16px;border:0}
.trio{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:10px}
.trio .btn{background:var(--soft);color:var(--ink)}
.btn .ic{width:20px;height:20px;flex:none}
.ledger{list-style:none;margin:14px 0 22px;padding:0 24px}
.ledger li+li{border-top:1px solid var(--line)}
.row{display:flex;align-items:center;gap:14px;padding:13px 0;color:inherit;text-decoration:none}
.row .ic{width:20px;height:20px;flex:none;color:var(--muted)}
.row .kv{display:flex;flex-direction:column;min-width:0}
.row .k{font-size:12.5px;line-height:1.3;color:var(--muted)}
.row .v{font-size:16px;font-weight:500;line-height:1.35;overflow-wrap:anywhere}
.foot{padding:16px 24px 26px;margin-top:auto;border-top:1px solid var(--line)}
.foot .tools{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.foot .tools .btn{background:transparent;color:var(--ink);border:1px solid var(--line)}
.fine{margin:16px 0 0;color:var(--muted);font-size:12.5px;line-height:1.45}
a:focus-visible,button:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
.toast{position:fixed;left:50%;bottom:28px;transform:translate(-50%,20px);opacity:0;background:#111827;color:#fff;
 padding:10px 16px;border-radius:999px;font-size:14px;transition:.2s ease;pointer-events:none}
.toast.on{opacity:1;transform:translate(-50%,0)}
dialog{border:0;border-radius:20px;padding:26px 24px 20px;width:min(340px,calc(100vw - 32px));text-align:center;color:#111}
dialog::backdrop{background:rgba(10,14,22,.6)}
dialog .qr{width:236px;height:236px;display:block;margin:0 auto}
dialog p{margin:14px 0 16px;font-size:14px;color:#555}
dialog button{min-height:44px;width:100%;border-radius:12px;border:1px solid #ddd;background:#fff;font:600 15px/1 system-ui,sans-serif;cursor:pointer}
@media (max-width:480px){body{padding:0}.card{max-width:none;border-radius:0;box-shadow:none;min-height:100vh;min-height:100dvh}}
@media (prefers-reduced-motion:reduce){.toast{transition:none}}
"""

SCRIPT = """
(function(){
  var t=document.querySelector('.toast');
  function toast(m){t.textContent=m;t.classList.add('on');clearTimeout(t._h);t._h=setTimeout(function(){t.classList.remove('on')},2200)}
  var url=location.href.split('#')[0];
  document.getElementById('share').addEventListener('click',function(){
    var d={title:document.title,url:url};
    if(navigator.share){navigator.share(d).catch(function(){});return}
    if(navigator.clipboard){navigator.clipboard.writeText(url).then(function(){toast('Link copied')},function(){toast(url)})}else{toast(url)}
  });
  var dlg=document.getElementById('qrdlg');
  document.getElementById('showqr').addEventListener('click',function(){if(dlg.showModal){dlg.showModal()}else{dlg.setAttribute('open','')}});
  dlg.querySelector('button').addEventListener('click',function(){dlg.close?dlg.close():dlg.removeAttribute('open')});
  dlg.addEventListener('click',function(e){if(e.target===dlg){dlg.close()}});
})();
"""


def vcf_escape(s):
    return s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def fold(line):
    out, b = [], line.encode()
    while len(b) > 75:
        cut = 75 if not out else 74
        while (b[cut] & 0xC0) == 0x80:
            cut -= 1
        out.append(b[:cut].decode()); b = b[cut:]
    out.append(b.decode())
    return "\r\n ".join(out)


def make_vcf(c, card_url, photo_b64=None):
    lines = ["BEGIN:VCARD", "VERSION:3.0", f"N:{LAST};{FIRST};;;", f"FN:{FIRST} {LAST}",
             f"ORG:{vcf_escape(c['company'])}"]
    if c["title"]:
        lines.append(f"TITLE:{vcf_escape(c['title'])}")
    lines.append(f"TEL;TYPE=CELL,VOICE,pref:{CELL[1]}")
    for label, disp, num in c["phones"]:
        lines.append(f"TEL;TYPE=WORK,VOICE:{num}")
    if c["email"]:
        lines.append(f"EMAIL;TYPE=INTERNET,WORK:{c['email']}")
    if c["website"]:
        lines.append(f"URL;TYPE=WORK:{c['website'][1]}")
    lines.append(f"URL:{card_url}")
    if c["address"]:
        street, city, st, z = c["address"]
        lines.append(f"ADR;TYPE=WORK:;;{vcf_escape(street)};{vcf_escape(city)};{st};{z};USA")
    if c["note"]:
        lines.append(f"NOTE:{vcf_escape(c['note'])}")
    if photo_b64:
        lines.append(f"PHOTO;ENCODING=b;TYPE=JPEG:{photo_b64}")
    lines.append("END:VCARD")
    return "\r\n".join(fold(l) for l in lines) + "\r\n"


def cover_html(c):
    k = c["cover"]
    if k == "photo":
        return (f'<header class="cover"><img class="photo" src="{c["photo"]}" alt="" width="1000" height="563">'
                f'<img class="logo" src="{c["logo"]}" alt="{esc(c["company"])}" width="757" height="328">'
                f'<p class="tag"><i></i>{esc(c["tagline"])}</p></header>')
    if k == "mrgc":
        return ('<header class="cover" role="img" aria-label="MRGC Group"><p class="wm" aria-hidden="true">MRGC</p>'
                '<div class="wm-rule"></div><p class="wm-sub" aria-hidden="true">GROUP</p></header>')
    if k == "sheetrisk":
        mk = (BRAND / c["mark"]).read_text().strip()
        return (f'<header class="cover">{motif_sheetrisk()}<p class="lockup" role="img" aria-label="SheetRisk, AI drawing review">'
                f'{mk}<span class="lt" aria-hidden="true"><span class="nm">Sheet<span class="rk">Risk</span></span>'
                '<span class="ds">AI DRAWING REVIEW</span></span></p></header>')
    if k == "gclevel":
        return (f'<header class="cover">{motif_gclevel()}<div class="band"><img class="logo" src="{c["logo"]}" '
                'alt="GC Level" width="710" height="60"></div></header>')
    if k == "surgency":
        return f'<header class="cover">{motif_surgency()}<p class="wm">Surgency</p></header>'
    if k == "recon":
        return (f'<header class="cover"><img class="logo" src="{c["logo"]}" alt="RECon Group" width="570" '
                'height="400"></header>')
    if k == "dealmap":
        return (f'<header class="cover">{motif_dealmap()}<p class="lockup"><img class="logo" src="{c["logo"]}" alt="" '
                'width="180" height="180"><span class="wm">InvestorDealMap</span></p></header>')
    if k == "unit561":
        return (f'<header class="cover">{motif_unit561()}<p class="mark"><b>Unit 561</b>'
                '<span>We buy Florida property</span></p></header>')
    raise ValueError(k)


def row(href, ic, k, v, ext=False):
    tgt = ' target="_blank" rel="noopener"' if ext else ""
    return (f'<li><a class="row" href="{esc(href)}"{tgt}>{icon(ic)}<span class="kv"><span class="k">{esc(k)}</span>'
            f'<span class="v">{esc(v)}</span></span></a></li>')


def build_card(c, base, out):
    d = out / c["slug"]
    d.mkdir(parents=True, exist_ok=True)
    card_url = f"{base}/{c['slug']}/"
    vcf_name = f"Gary-Kerber-{c['company'].replace(' ', '-')}.vcf"
    photo_b64 = None
    pfile = ROOT / "work" / f"photo-{c['slug']}.jpg"
    if pfile.exists():
        import base64
        photo_b64 = base64.b64encode(pfile.read_bytes()).decode()
    (d / vcf_name).write_text(make_vcf(c, card_url, photo_b64), encoding="utf-8", newline="")

    # assets
    if c["cover"] == "photo":
        im = Image.open(ROOT / "work" / "spire-cover-src.jpg").convert("RGB")
        im.thumbnail((1000, 1000))
        im.save(d / c["photo"], "JPEG", quality=74, optimize=True, progressive=True)
    if c.get("logo"):
        shutil.copy(BRAND / c["logo"], d / c["logo"])
    og = ROOT / "work" / f"og-{c['slug']}.jpg"
    if og.exists():
        shutil.copy(og, d / "og.jpg")

    qr = segno.make(card_url, error="m")
    qr_svg = qr.svg_inline(dark=c["theme"] if c["theme"] not in ("#F4EAD7",) else "#2B2A2D",
                           light="#ffffff", border=2, omitsize=True)
    qr_svg = qr_svg.replace("<svg ", '<svg class="qr" role="img" aria-label="QR code for this card" ', 1)

    role_html = f'<p class="role">{esc(c["title"])}, {esc(c["company"])}</p>' if c["title"] else ""
    trio = [f'<a class="btn" href="tel:{CELL[1]}">{icon("phone")}Call</a>',
            f'<a class="btn" href="sms:{CELL[1]}">{icon("text")}Text</a>']
    if c["email"]:
        trio.append(f'<a class="btn" href="mailto:{c["email"]}">{icon("mail")}Email</a>')

    rows = [row(f"tel:{CELL[1]}", "phone", "Cell", CELL[0])]
    for label, disp, num in c["phones"]:
        rows.append(row(f"tel:{num}", "phone", label, disp))
    if c["email"]:
        rows.append(row(f"mailto:{c['email']}", "mail", "Email", c["email"]))
    if c["website"]:
        rows.append(row(c["website"][1], "web", c.get("site_label", "Website"), c["website"][0], ext=True))
    for label, value, href in c["links"]:
        rows.append(row(href, "out", label, value, ext=True))
    if c["address"]:
        street, city, st, z = c["address"]
        full = f"{street}, {city}, {st} {z}".strip()
        maps = "https://www.google.com/maps/search/?api=1&query=" + full.replace(" ", "+").replace(",", "%2C")
        rows.append(row(maps, "pin", c.get("address_label", "Address"), full, ext=True))

    title = f"Gary Kerber | {c['company']}"
    fonts_html = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
                  '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                  f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{c["fonts"]}&display=swap">') if c["fonts"] else ""
    og_tags = ""
    if og.exists():
        og_tags = (f'<meta property="og:image" content="{card_url}og.jpg">\n<meta property="og:image:width" content="1200">\n'
                   f'<meta property="og:image:height" content="630">\n')
    fine = f'<p class="fine">{esc(c["fine"])}</p>' if c["fine"] else ""

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(c['pitch'])}">
<meta name="robots" content="noindex">
<meta name="theme-color" content="{c['theme']}">
<meta property="og:type" content="profile">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(c['pitch'])}">
<meta property="og:url" content="{card_url}">
{og_tags}{fonts_html}
<style>{BASE_CSS}{c['css']}</style>
</head>
<body class="b-{c['slug']}">
<main class="card">
{cover_html(c)}
<section class="who">
<h1 class="name">Gary Kerber</h1>
{role_html}
<p class="pitch">{esc(c['pitch'])}</p>
</section>
<div class="actions">
<a class="btn save" href="{vcf_name}">{icon('save')}Save contact</a>
<div class="trio">{''.join(trio)}</div>
</div>
<ul class="ledger">
{chr(10).join(rows)}
</ul>
<footer class="foot">
<div class="tools"><button class="btn" id="share" type="button">{icon('share')}Share card</button><button class="btn" id="showqr" type="button">{icon('qr')}QR code</button></div>
{fine}
</footer>
</main>
<dialog id="qrdlg" aria-label="QR code">{qr_svg}<p>Scan to open this card</p><button type="button">Close</button></dialog>
<div class="toast" role="status" aria-live="polite"></div>
<script>{SCRIPT}</script>
</body>
</html>
"""
    (d / "index.html").write_text(page, encoding="utf-8")
    return card_url


def build_index(base, out, urls):
    items = "".join(
        f'<li><a href="{c["slug"]}/"><span class="sw" style="background:{c["theme"]}"></span>'
        f'<span><b>{esc(c["company"])}</b><small>{esc(urls[c["slug"]])}</small></span></a></li>' for c in CARDS)
    (out / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gary Kerber's cards</title><meta name="robots" content="noindex">
<style>body{{margin:0;font:16px/1.5 system-ui,-apple-system,sans-serif;background:#F4F6F8;color:#111;padding:32px 16px}}
main{{max-width:520px;margin:0 auto}}h1{{font-size:26px;margin:0 0 18px}}ul{{list-style:none;margin:0;padding:0;display:grid;gap:10px}}
a{{display:flex;gap:14px;align-items:center;background:#fff;border-radius:14px;padding:14px 16px;color:inherit;text-decoration:none;
box-shadow:0 1px 2px rgba(0,0,0,.06)}}.sw{{width:34px;height:34px;border-radius:9px;flex:none;border:1px solid rgba(0,0,0,.08)}}
small{{display:block;color:#667;font-size:13px;overflow-wrap:anywhere}}</style></head>
<body><main><h1>Gary Kerber's cards</h1><ul>{items}</ul></main></body></html>
""", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://surgency.cloud/cards")
    ap.add_argument("--out", default=str(ROOT / "site"))
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    urls = {c["slug"]: build_card(c, a.base.rstrip("/"), out) for c in CARDS}
    import app_pages
    n = app_pages.build_app(CARDS, a.base.rstrip("/"), out, CELL, ROOT, ROOT / "work")
    print("combined contact files:", n)
    for s, u in urls.items():
        print(s, u)


if __name__ == "__main__":
    main()
