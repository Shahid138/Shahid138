#!/usr/bin/env python3
"""Render every README card as an animated SVG, in a dark and a light theme.

    python scripts/render_cards.py            # animated cards -> cards/{dark,light}/
    STATIC=1 python scripts/render_cards.py   # final frame only (for screenshots)

GitHub shows SVGs through <img>, which means: no JavaScript and no external
requests, but the SVG's own <style> (CSS keyframes) and SMIL animation both
run. Fonts are subset WOFFs embedded as data URIs.
"""
import base64
import datetime as dt
import json
import os
import sys
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import profile_data as P  # noqa: E402

STATIC = os.environ.get("STATIC") == "1"

THEMES = {
    "dark": dict(
        bg="#0b0f14", panel="#0f141b", panel2="#141b24", border="#1e2833",
        ink="#e6edf3", muted="#8794a5", faint="#3a4655",
        a1="#ffb454", a2="#5ccfe6", a3="#f07178", a4="#aad94c",
        grid0="#161d26", shine="#ffffff",
    ),
    "light": dict(
        bg="#f7f5f0", panel="#fffefb", panel2="#f2efe7", border="#e3ded2",
        ink="#1b1f24", muted="#6b7280", faint="#cfc9bb",
        a1="#c46a00", a2="#0b7d99", a3="#c7374a", a4="#4f7a12",
        grid0="#ebe7dc", shine="#e0901f",
    ),
}

FONTS = {
    "serif": ("Instrument Serif", "serif-italic.woff", "italic", 400),
    "sans": ("Space Grotesk", "grotesk-500.woff", "normal", 500),
    "sansb": ("Space Grotesk", "grotesk-700.woff", "normal", 700),
    "mono": ("JetBrains Mono", "mono-400.woff", "normal", 400),
    "monob": ("JetBrains Mono", "mono-700.woff", "normal", 700),
}
_font_cache = {}


def _font(key):
    if key not in _font_cache:
        _font_cache[key] = TTFont(ROOT / "fonts" / FONTS[key][1])
    return _font_cache[key]


def measure(text, key, size):
    f = _font(key)
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap[ord("?")])][0] for c in text) * size / upm


def font_faces(keys):
    out = []
    for k in sorted(set(keys)):
        fam, file, style, weight = FONTS[k]
        data = base64.b64encode((ROOT / "fonts" / file).read_bytes()).decode()
        out.append(
            f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
            f"src:url(data:font/woff;base64,{data}) format('woff')}}"
        )
    return "".join(out)


BASE_CSS = """
.serif{font-family:'Instrument Serif',Georgia,serif;font-style:italic}
.sans{font-family:'Space Grotesk',system-ui,sans-serif;font-weight:500}
.sansb{font-family:'Space Grotesk',system-ui,sans-serif;font-weight:700}
.mono{font-family:'JetBrains Mono',ui-monospace,monospace}
.monob{font-family:'JetBrains Mono',ui-monospace,monospace;font-weight:700}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes pop{0%{opacity:0;transform:scale(.6)}70%{opacity:1;transform:scale(1.06)}100%{opacity:1;transform:scale(1)}}
@keyframes growx{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes growy{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes pulse{0%,100%{opacity:.35}50%{opacity:1}}
.rise{animation:rise .7s cubic-bezier(.2,.7,.2,1) both}
.fade{animation:fade .8s ease-out both}
.pop{animation:pop .5s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:center}
.growx{animation:growx .9s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:left}
.growy{animation:growy .8s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:bottom}
.blink{animation:blink 1.06s steps(1) infinite}
.floaty{animation:floaty 5s ease-in-out infinite}
.pulse{animation:pulse 2.4s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""
STATIC_CSS = "*{animation:none!important}"


def d(sec):
    """Inline animation-delay."""
    return f' style="animation-delay:{sec:.2f}s"'


def svg(w, h, body, t, fonts, extra_css="", title=""):
    css = font_faces(fonts) + BASE_CSS + extra_css + (STATIC_CSS if STATIC else "")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><style>{css}</style>"
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="14" '
        f'fill="{t["panel"]}" stroke="{t["border"]}"/>{body}</svg>'
    )


def smil(el):
    """SMIL is dropped in STATIC mode so the final state shows."""
    return "" if STATIC else el


def shine_gradient(gid, t, base, dur=6, begin=1.6):
    """A highlight band swept across text with gradientTransform."""
    anim = smil(
        f'<animateTransform attributeName="gradientTransform" type="translate" '
        f'from="-1 0" to="1.6 0" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
    )
    return (
        f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="0" gradientUnits="objectBoundingBox">'
        f'<stop offset="0" stop-color="{base}"/><stop offset=".42" stop-color="{base}"/>'
        f'<stop offset=".5" stop-color="{t["shine"]}"/><stop offset=".58" stop-color="{base}"/>'
        f'<stop offset="1" stop-color="{base}"/>{anim}</linearGradient>'
    )


def typed(x, y, text, cls, size, fill, begin, cps=22, cid="t"):
    """Monospace text revealed one character at a time (SMIL clip width)."""
    cw = measure("M", "mono", size)
    n = len(text)
    full = cw * n + 2
    if STATIC:
        return f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="{fill}">{escape(text)}</text>'
    vals = ";".join(f"{cw*i:.1f}" for i in range(n + 1))
    keys = ";".join(f"{i/n:.4f}" for i in range(n + 1))
    dur = n / cps
    return (
        f'<clipPath id="{cid}"><rect x="{x}" y="{y-size}" width="0" height="{size*1.5}">'
        f'<animate attributeName="width" values="{vals}" keyTimes="{keys}" calcMode="discrete" '
        f'begin="{begin}s" dur="{dur:.2f}s" fill="freeze"/></rect></clipPath>'
        f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="{fill}" clip-path="url(#{cid})">'
        f"{escape(text)}</text>"
    ), full, begin + dur


def counter(x, y, target, cls, size, fill, begin, dur=1.2, steps=24, anchor="start", suffix=""):
    """Count up from 0 with a stack of <set> frames (CSS can't change text)."""
    def fmt(v):
        return f"{v:,}{suffix}"
    if STATIC or target == 0:
        return f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{fmt(target)}</text>'
    vals = sorted({round(target * (1 - (1 - i / steps) ** 3)) for i in range(steps + 1)})
    out, step = [], dur / len(vals)
    for i, v in enumerate(vals):
        b = begin + i * step
        last = i == len(vals) - 1
        hide = "" if last else f'<set attributeName="opacity" to="0" begin="{b+step:.3f}s" fill="freeze"/>'
        out.append(
            f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" opacity="0">'
            f'{fmt(v)}<set attributeName="opacity" to="1" begin="{b:.3f}s" fill="freeze"/>{hide}</text>'
        )
    return "".join(out)


def label(x, y, text, t, delay=0.0):
    return (
        f'<g class="fade"{d(delay)}><text x="{x}" y="{y}" class="mono" font-size="11" '
        f'fill="{t["muted"]}" letter-spacing="1.5">{escape(text.upper())}</text></g>'
    )


# ---------------------------------------------------------------- cards

def card_hero(t):
    W, H = 840, 290
    h = P.HERO
    b = []
    b.append(f'<defs>{shine_gradient("nameShine", t, t["ink"], dur=7, begin=3.2)}'
             f'<pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse">'
             f'<circle cx="2" cy="2" r="1.1" fill="{t["faint"]}"/></pattern>'
             f'<linearGradient id="fadeR" x1="0" x2="1"><stop offset="0" stop-color="{t["panel"]}"/>'
             f'<stop offset="1" stop-color="{t["panel"]}" stop-opacity="0"/></linearGradient></defs>')
    # title bar
    b.append(f'<path d="M1 14a13 13 0 0 1 13-13h812a13 13 0 0 1 13 13v24H1z" fill="{t["panel2"]}"/>')
    b.append(f'<line x1="1" y1="38" x2="{W-1}" y2="38" stroke="{t["border"]}"/>')
    for i, c in enumerate((t["a3"], t["a1"], t["a4"])):
        b.append(f'<circle cx="{24+i*18}" cy="20" r="5.5" fill="{c}"/>')
    b.append(f'<text x="{W/2}" y="24" text-anchor="middle" class="mono" font-size="12" fill="{t["muted"]}">'
             f'{escape(h["prompt"])} — zsh</text>')
    # right-side decoration: dotted field with a floating brace mark
    b.append(f'<rect x="520" y="39" width="319" height="250" fill="url(#dots)" opacity=".9"/>')
    b.append(f'<rect x="520" y="39" width="160" height="250" fill="url(#fadeR)"/>')
    b.append(f'<g class="floaty"><g class="pop"{d(0.3)}>'
             f'<circle cx="715" cy="160" r="62" fill="none" stroke="{t["a2"]}" stroke-width="1.5" stroke-dasharray="3 7" opacity=".7"/>'
             f'<text x="715" y="183" text-anchor="middle" class="monob" font-size="64" fill="{t["a1"]}">{{}}</text>'
             f'</g></g>')
    if not STATIC:
        b.append(f'<g style="transform-origin:715px 160px;animation:spin 14s linear infinite">'
                 f'<circle cx="715" cy="88" r="5" fill="{t["a3"]}"/><circle cx="787" cy="160" r="3.5" fill="{t["a4"]}"/></g>')
    # terminal lines
    x0, y = 34, 76
    p1 = f'<text x="{x0}" y="{y}" class="mono" font-size="15" fill="{t["a4"]}">❯</text>'.replace("❯", "&gt;")
    b.append(f'<g class="fade"{d(0.2)}>{p1}</g>')
    r = typed(x0 + 20, y, "whoami", "mono", 15, t["ink"], 0.5, cid="c1")
    b.append(r[0] if isinstance(r, tuple) else r)
    t_name = 0.5 + 6 / 22 + 0.25
    b.append(f'<g class="rise"{d(t_name)}><text x="{x0}" y="{y+70}" class="serif" font-size="64" '
             f'fill="url(#nameShine)">{escape(h["name"])}</text></g>')
    b.append(f'<g class="rise"{d(t_name+0.25)}><text x="{x0+2}" y="{y+104}" class="sansb" font-size="20" fill="{t["a1"]}">'
             f'{escape(h["role"])}<tspan class="sans" fill="{t["muted"]}" font-size="16">&#160;&#160;·&#160;&#160;{escape(h["stack_line"]).replace(" ", "&#160;")}</tspan></text></g>')
    y2 = y + 150
    b.append(f'<g class="fade"{d(t_name+0.7)}><text x="{x0}" y="{y2}" class="mono" font-size="15" fill="{t["a4"]}">&gt;</text></g>')
    cmd = "cat now.txt"
    r = typed(x0 + 20, y2, cmd, "mono", 15, t["ink"], t_name + 0.9, cid="c2")
    b.append(r[0] if isinstance(r, tuple) else r)
    t_out = t_name + 0.9 + len(cmd) / 22 + 0.2
    r = typed(x0, y2 + 26, h["now"], "mono", 15, t["a2"], t_out, cps=40, cid="c3")
    b.append(r[0] if isinstance(r, tuple) else r)
    cur_x = x0 + measure(h["now"], "mono", 15) + 6
    end = t_out + len(h["now"]) / 40
    b.append(f'<g class="fade"{d(end)}><rect class="blink" x="{cur_x:.1f}" y="{y2+13}" width="9" height="17" fill="{t["a1"]}"/></g>')
    return svg(W, H, "".join(b), t, ["serif", "sans", "sansb", "mono", "monob"],
               title=f'{h["name"]} — {h["role"]}')


ICONS = {
    # simple 24x24 line icons, drawn here so nothing is fetched
    "github": '<path d="M12 2a10 10 0 0 0-3.2 19.5c.5.1.7-.2.7-.5v-1.7c-2.8.6-3.4-1.3-3.4-1.3-.4-1.2-1.1-1.5-1.1-1.5-.9-.6.1-.6.1-.6 1 .1 1.6 1 1.6 1 .9 1.5 2.4 1.1 2.9.8.1-.7.4-1.1.6-1.3-2.2-.3-4.6-1.1-4.6-5 0-1.1.4-2 1-2.7-.1-.3-.4-1.3.1-2.7 0 0 .8-.3 2.8 1a9.6 9.6 0 0 1 5 0c1.9-1.3 2.7-1 2.7-1 .6 1.4.2 2.4.1 2.7.7.7 1 1.6 1 2.7 0 3.9-2.3 4.7-4.6 4.9.4.3.7.9.7 1.9V21c0 .3.2.6.7.5A10 10 0 0 0 12 2z"/>',
    "linkedin": '<path d="M4.5 3.5a2 2 0 1 1 0 4 2 2 0 0 1 0-4zM3 9h3v12H3zM9 9h2.9v1.7h.1c.4-.8 1.4-1.9 3.2-1.9 3.4 0 4 2.2 4 5.1V21h-3v-6.2c0-1.5 0-3.4-2.1-3.4s-2.4 1.6-2.4 3.3V21H9z"/>',
    "email": '<path d="M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm1 2.3V17h16V7.3l-8 5.4zM5.4 7l6.6 4.4L18.6 7z"/>',
}


def card_link(t, link, i):
    W, H = 270, 104
    accent = (t["a1"], t["a2"], t["a3"])[i % 3]
    gid = f"ls{i}"
    b = [f'<defs>{shine_gradient(gid, t, t["ink"], dur=5, begin=1.2 + i*0.5)}</defs>']
    b.append(f'<g class="pop"{d(0.1 + i*0.12)}><circle cx="44" cy="52" r="22" fill="{accent}" opacity=".14"/>'
             f'<g transform="translate(32 40)" fill="{accent}">{ICONS[link["id"]]}</g></g>')
    b.append(f'<g class="rise"{d(0.25 + i*0.12)}><text x="80" y="46" class="sansb" font-size="20" fill="url(#{gid})">{escape(link["label"])}</text></g>')
    size = 13 if len(link["value"]) < 20 else 11.5
    b.append(f'<g class="rise"{d(0.4 + i*0.12)}><text x="80" y="70" class="mono" font-size="{size}" fill="{t["muted"]}">{escape(link["value"])}</text></g>')
    b.append(f'<path d="M{W-34} 36 l10 -10 m-7 0 h7 v7" stroke="{t["faint"]}" stroke-width="1.6" fill="none" stroke-linecap="round"/>')
    b.append(f'<rect class="growx" x="80" y="82" width="{measure(link["label"],"sansb",20):.0f}" height="2" rx="1" fill="{accent}"{d(0.6 + i*0.12)}/>')
    return svg(W, H, "".join(b), t, ["sansb", "mono"], title=f'{link["label"]}: {link["value"]}')


def card_stack(t):
    W = 840
    pad, gap, ph, rowgap = 28, 10, 34, 14
    colors = (t["a1"], t["a2"], t["a4"])
    b = [label(pad, 36, "toolkit", t)]
    y = 58
    k = 0
    for gi, (group, items) in enumerate(P.STACK):
        b.append(f'<g class="fade"{d(0.1 + gi*0.25)}><text x="{pad}" y="{y+22}" class="sans" font-size="14" fill="{t["muted"]}">{escape(group)}</text></g>')
        x = pad + 150
        for it in items:
            w = measure(it, "sans", 14) + 40
            if x + w > W - pad:
                x = pad + 150
                y += ph + 8
            c = colors[gi % 3]
            b.append(
                f'<g class="pop"{d(0.25 + k*0.06)}>'
                f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{ph}" rx="{ph/2}" fill="{t["panel2"]}" stroke="{t["border"]}"/>'
                f'<circle cx="{x+16}" cy="{y+ph/2}" r="4" fill="{c}"/>'
                f'<text x="{x+28}" y="{y+22}" class="sans" font-size="14" fill="{t["ink"]}">{escape(it)}</text></g>'
            )
            x += w + gap
            k += 1
        y += ph + rowgap
        if gi < len(P.STACK) - 1:
            b.append(f'<line class="growx" x1="{pad}" x2="{W-pad}" y1="{y-rowgap/2+1}" y2="{y-rowgap/2+1}" stroke="{t["border"]}"{d(0.2+gi*0.25)}/>')
            y += 4
    H = y + 14
    return svg(W, H, "".join(b), t, ["sans", "mono"], title="Toolkit")


def card_timeline(t):
    W, H = 840, 270
    pad = 40
    y0, y1 = P.TIMELINE_RANGE
    ax_y = 160

    def X(v):
        return pad + (v - y0) / (y1 - y0) * (W - 2 * pad)

    b = [label(28, 36, "journey", t)]
    b.append(f'<line class="growx" x1="{pad}" x2="{W-pad}" y1="{ax_y}" y2="{ax_y}" stroke="{t["faint"]}" stroke-width="1.5"{d(0.1)}/>')
    for yr in range(y0, y1 + 1):
        x = X(yr)
        b.append(f'<g class="fade"{d(0.2 + (yr-y0)*0.08)}><line x1="{x}" x2="{x}" y1="{ax_y-5}" y2="{ax_y+5}" stroke="{t["faint"]}" stroke-width="1.5"/>'
                 f'<text x="{x}" y="{ax_y+24}" text-anchor="middle" class="mono" font-size="11" fill="{t["muted"]}">{yr}</text></g>')
    now = dt.date.today()
    nowv = now.year + (now.timetuple().tm_yday - 1) / 365
    if y0 <= nowv <= y1:
        x = X(nowv)
        b.append(f'<g class="fade"{d(1.6)}><line x1="{x:.1f}" x2="{x:.1f}" y1="{ax_y-44}" y2="{ax_y+8}" stroke="{t["a3"]}" stroke-dasharray="2 4"/>'
                 f'<circle class="pulse" cx="{x:.1f}" cy="{ax_y}" r="4.5" fill="{t["a3"]}"/>'
                 f'<text x="{x:.1f}" y="{ax_y-50}" text-anchor="middle" class="mono" font-size="10" fill="{t["a3"]}">now</text></g>')
    by = ax_y - 30
    n = len(P.TIMELINE)
    for i, (s, e, title, org, dates, kind) in enumerate(P.TIMELINE):
        c = t["a2"] if kind == "edu" else (t["a1"] if i % 2 else t["a4"])
        xs, xe = X(s), X(e)
        delay = 0.5 + i * 0.35
        b.append(f'<rect class="growx" x="{xs:.1f}" y="{by}" width="{max(xe-xs, 8):.1f}" height="14" rx="7" fill="{c}"{d(delay)}/>')
        # labels alternate below / above the axis, counted from the newest entry,
        # so the most recent always sits below on the right.
        above = (n - 1 - i) % 2 == 1
        if above:
            anchor, tx = "end", xe
            ty = by - 52
            b.append(f'<line class="fade" x1="{xe:.1f}" x2="{xe:.1f}" y1="{ty+42}" y2="{by}" stroke="{c}" stroke-width="1.5"{d(delay)}/>')
        else:
            anchor, tx = ("end", W - pad) if xe > W - pad - 200 else ("start", xs)
            ty = ax_y + 60 if i == n - 1 else ax_y + 52
            lx = xe if anchor == "end" else xs
            b.append(f'<line class="fade" x1="{lx:.1f}" x2="{lx:.1f}" y1="{by+14}" y2="{ax_y}" stroke="{c}" stroke-width="1.5"{d(delay)}/>')
        b.append(f'<g class="rise"{d(delay+0.2)}>'
                 f'<text x="{tx:.1f}" y="{ty}" text-anchor="{anchor}" class="sansb" font-size="15" fill="{t["ink"]}">{escape(title)}</text>'
                 f'<text x="{tx:.1f}" y="{ty+19}" text-anchor="{anchor}" class="sans" font-size="13" fill="{c}">{escape(org)}</text>'
                 f'<text x="{tx:.1f}" y="{ty+37}" text-anchor="{anchor}" class="mono" font-size="11" fill="{t["muted"]}">{escape(dates)}</text></g>')
    return svg(W, H, "".join(b), t, ["sans", "sansb", "mono"], title="Journey: education and experience")


def _tags(t, tags, x, y, begin):
    out = []
    for i, tg in enumerate(tags):
        w = measure(tg, "mono", 11) + 16
        out.append(f'<g class="pop"{d(begin + i*0.08)}><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="22" rx="6" fill="{t["panel2"]}" stroke="{t["border"]}"/>'
                   f'<text x="{x+8:.1f}" y="{y+15}" class="mono" font-size="11" fill="{t["muted"]}">{escape(tg)}</text></g>')
        x += w + 6
    return "".join(out)


def card_swiftkeys(t):
    W, H = 410, 236
    p = P.PROJECTS["swiftkeys"]
    b = [label(24, 34, "project", t)]
    b.append(f'<g class="rise"{d(0.1)}><text x="24" y="66" class="sansb" font-size="26" fill="{t["ink"]}">{escape(p["title"])}</text></g>')
    b.append(f'<g class="rise"{d(0.2)}><text x="24" y="88" class="sans" font-size="14" fill="{t["muted"]}">{escape(p["tagline"])}</text></g>')
    # typing demo: characters go from faint to ink, wrong one flashes red, loops
    phrase = "the quick brown fox jumps"
    size, x0, y = 15, 24, 124
    cw = measure("M", "mono", size)
    loop = 6.0
    per = 0.11
    spans = []
    for i, ch in enumerate(phrase):
        x = x0 + i * cw
        if STATIC:
            fill = t["ink"]
            spans.append(f'<text x="{x:.1f}" y="{y}" class="mono" font-size="{size}" fill="{fill}">{escape(ch)}</text>')
            continue
        on = 0.8 + i * per
        bad = i == 10
        k1 = on / loop
        col = t["a3"] if bad else t["ink"]
        vals = f'{t["faint"]};{t["faint"]};{col};{t["ink"] if bad else col};{t["ink"]};{t["faint"]}'
        kt = f'0;{k1:.3f};{k1+0.005:.3f};{min(k1+0.06,0.9):.3f};0.92;1'
        spans.append(f'<text x="{x:.1f}" y="{y}" class="mono" font-size="{size}" fill="{t["faint"]}">{escape(ch)}'
                     f'<animate attributeName="fill" values="{vals}" keyTimes="{kt}" dur="{loop}s" begin="0s" repeatCount="indefinite" calcMode="discrete"/></text>')
    b.append("".join(spans))
    if not STATIC:
        n = len(phrase)
        vals = ";".join(f"{x0 + i*cw:.1f}" for i in range(n + 1))
        b.append(f'<rect x="{x0}" y="{y+5}" width="{cw:.1f}" height="2.5" fill="{t["a1"]}">'
                 f'<animate attributeName="x" values="{x0};{vals};{x0+n*cw:.1f}" dur="{loop}s" repeatCount="indefinite" '
                 f'keyTimes="0;' + ";".join(f"{(0.8+i*per)/loop:.4f}" for i in range(n + 1)) + ';1" calcMode="discrete"/></rect>')
    # keyboard row
    keys = "QWERTYUIOP"
    kx, ky, kw = 24, 146, 30
    for i, kk in enumerate(keys):
        x = kx + i * (kw + 6)
        anim = "" if STATIC else (f'<animate attributeName="fill" values="{t["panel2"]};{t["a1"]};{t["panel2"]}" '
                                  f'dur="0.5s" begin="{1.0 + (i*7 % 10)*0.37:.2f}s;k{i}.end+{2.2 + (i%3)*0.9:.1f}s" id="k{i}"/>')
        b.append(f'<g class="pop"{d(0.3+i*0.04)}><rect x="{x}" y="{ky}" width="{kw}" height="26" rx="5" fill="{t["panel2"]}" stroke="{t["border"]}">{anim}</rect>'
                 f'<text x="{x+kw/2}" y="{ky+17}" text-anchor="middle" class="mono" font-size="11" fill="{t["muted"]}">{kk}</text></g>')
    b.append(_tags(t, p["tags"], 24, 192, 0.8))
    return svg(W, H, "".join(b), t, ["sans", "sansb", "mono"], title=f'{p["title"]} — {p["tagline"]}')


def card_curency(t):
    W, H = 410, 236
    p = P.PROJECTS["curency"]
    b = [label(24, 34, "project", t)]
    b.append(f'<g class="rise"{d(0.1)}><text x="24" y="66" class="sansb" font-size="26" fill="{t["ink"]}">{escape(p["title"])}</text></g>')
    b.append(f'<g class="rise"{d(0.2)}><text x="24" y="88" class="sans" font-size="14" fill="{t["muted"]}">{escape(p["tagline"])}</text></g>')
    b.append(counter(24, 150, 160, "sansb", 44, t["a2"], 0.5, suffix="+"))
    b.append(f'<g class="fade"{d(1.6)}><text x="24" y="172" class="mono" font-size="12" fill="{t["muted"]}">currencies supported</text></g>')
    # rotating ring of currency symbols with swap arrows in the middle
    cx, cy, r = 320, 128, 52
    syms = ["$", "€", "£", "¥", "₹", "$", "€", "£"]
    syms = [s.replace("₹", "&#8377;") for s in syms]
    ring = []
    import math
    for i, s in enumerate(syms):
        a = i / len(syms) * 2 * math.pi
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        c = (t["a1"], t["a2"], t["a3"], t["a4"])[i % 4]
        ring.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="14" fill="{t["panel2"]}" stroke="{t["border"]}"/>'
                    f'<text x="{x:.1f}" y="{y+5:.1f}" text-anchor="middle" class="monob" font-size="14" fill="{c}">{s}'
                    + ("" if STATIC else f'<animateTransform attributeName="transform" type="rotate" from="0 {x:.1f} {y:.1f}" to="-360 {x:.1f} {y:.1f}" dur="24s" repeatCount="indefinite"/>')
                    + '</text>')
    spin = "" if STATIC else f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="24s" repeatCount="indefinite"/>'
    b.append(f'<g class="pop"{d(0.4)}><circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["border"]}" stroke-dasharray="2 5"/><g>{"".join(ring)}{spin}</g>'
             f'<g class="pulse"><path d="M{cx-12} {cy-5} h22 l-5 -5 M{cx+12} {cy+5} h-22 l5 5" stroke="{t["a1"]}" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g></g>')
    b.append(_tags(t, p["tags"], 24, 192, 0.8))
    return svg(W, H, "".join(b), t, ["sans", "sansb", "mono", "monob"], title=f'{p["title"]} — {p["tagline"]}')


def _streaks(days):
    longest = cur = run = 0
    for dd in days:
        run = run + 1 if dd["count"] > 0 else 0
        longest = max(longest, run)
    # current streak: allow today to be empty
    for dd in reversed(days):
        if dd["count"] > 0:
            cur += 1
        elif cur == 0 and dd is days[-1]:
            continue
        else:
            break
    return longest, cur


def card_activity(t):
    W, H = 840, 280
    path = ROOT / "data" / "contributions.json"
    data = json.loads(path.read_text()) if path.exists() else {"weeks": [], "total": 0}
    weeks = data.get("weeks", [])[-53:]
    days = [dd for w in weeks for dd in w]
    total = data.get("total", sum(dd["count"] for dd in days))
    longest, cur = _streaks(days) if days else (0, 0)
    wd = [0] * 7
    for dd in days:
        wd[dt.date.fromisoformat(dd["date"]).weekday()] += dd["count"]
    busiest = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][wd.index(max(wd))] if days and max(wd) else "—"
    mx = max([dd["count"] for dd in days] + [1])
    levels = [t["grid0"]] + [t["a4"]] * 4
    opac = [1, .35, .55, .78, 1]

    b = [label(28, 36, "last 12 months", t)]
    if data.get("sample"):
        b.append(f'<text x="{W-28}" y="36" text-anchor="end" class="mono" font-size="10" fill="{t["a3"]}">preview data — the workflow replaces this</text>')
    # stats row
    stats = [("contributions", total, t["a4"]), ("longest streak", longest, t["a1"]),
             ("current streak", cur, t["a2"])]
    for i, (name, val, c) in enumerate(stats):
        x = 28 + i * 170
        b.append(counter(x, 84, val, "sansb", 34, c, 0.3 + i * 0.15))
        b.append(f'<g class="fade"{d(0.5+i*0.15)}><text x="{x}" y="104" class="mono" font-size="11" fill="{t["muted"]}">{name}{" days" if "streak" in name else ""}</text></g>')
    x = 28 + 3 * 170
    b.append(f'<g class="rise"{d(0.75)}><text x="{x}" y="84" class="sansb" font-size="34" fill="{t["a3"]}">{busiest}</text></g>')
    b.append(f'<g class="fade"{d(0.9)}><text x="{x}" y="104" class="mono" font-size="11" fill="{t["muted"]}">busiest weekday</text></g>')
    # grid
    cell, gap = 11, 3
    gx, gy = 28 + (W - 56 - 53 * (cell + gap) + gap) / 2, 142
    last_month, last_wi = None, -9
    for wi, w in enumerate(weeks):
        x = gx + wi * (cell + gap)
        m = dt.date.fromisoformat(w[0]["date"]).strftime("%b")
        if m != last_month and wi < len(weeks) - 2:
            if wi - last_wi >= 3:
                last_wi = wi
                b.append(f'<g class="fade"{d(0.6)}><text x="{x:.1f}" y="{gy-6}" class="mono" font-size="9.5" fill="{t["muted"]}">{m}</text></g>')
            last_month = m
        for dd in w:
            wdx = (dt.date.fromisoformat(dd["date"]).weekday() + 1) % 7  # Sun top
            c = dd["count"]
            lv = 0 if c == 0 else min(4, 1 + int(3 * c / mx + 0.5))
            delay = 0.8 + wi * 0.018 + wdx * 0.01
            b.append(f'<rect class="pop" x="{x:.1f}" y="{gy + 6 + wdx*(cell+gap):.1f}" width="{cell}" height="{cell}" rx="2.5" '
                     f'fill="{levels[lv]}" fill-opacity="{opac[lv]}"{d(delay)}/>')
    if not days:
        b.append(f'<text x="{W/2}" y="190" text-anchor="middle" class="mono" font-size="13" fill="{t["muted"]}">run the workflow to load contributions</text>')
    return svg(W, H, "".join(b), t, ["sansb", "mono"], title=f"{total} contributions in the last year")


def main():
    cards = {
        "hero": card_hero, "stack": card_stack, "journey": card_timeline,
        "swiftkeys": card_swiftkeys, "curency": card_curency, "activity": card_activity,
    }
    for name, th in THEMES.items():
        out = ROOT / "cards" / name
        out.mkdir(parents=True, exist_ok=True)
        for cname, fn in cards.items():
            (out / f"{cname}.svg").write_text(fn(th))
        for i, link in enumerate(P.LINKS):
            (out / f"link-{link['id']}.svg").write_text(card_link(th, link, i))
    print("rendered", "static" if STATIC else "animated", "cards ->", ROOT / "cards")


if __name__ == "__main__":
    main()
