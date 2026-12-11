"""SVG cards for the profile scoreboard. Pure stdlib; every card ships dark + light."""
import os
from datetime import date
from xml.sax.saxutils import escape

W = 840
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

# Categorical slots validated for both surfaces (dataviz reference palette, slots 1-6).
THEMES = {
    "dark": {
        "bg": "#0d1117", "panel": "#151b23", "border": "#2a313c", "grid": "#1f2630",
        "text": "#e6edf3", "muted": "#8d96a0", "faint": "#5b6470",
        "accent": "#3987e5", "accent2": "#9085e9", "live": "#0ca30c", "glow": 0.22,
        "series": ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#008300"],
        "heat": ["#1b222c", "#184f95", "#2a78d6", "#5598e7", "#9ec5f4"],
        "track": "#1f2630",
    },
    "light": {
        "bg": "#ffffff", "panel": "#f6f8fa", "border": "#d1d9e0", "grid": "#eaeef2",
        "text": "#1f2328", "muted": "#59636e", "faint": "#818b98",
        "accent": "#2a78d6", "accent2": "#6250d6", "live": "#0ca30c", "glow": 0.10,
        "series": ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"],
        "heat": ["#eef1f4", "#b7d3f6", "#6da7ec", "#2a78d6", "#104281"],
        "track": "#eaeef2",
    },
}
AREA_ORDER = ["adops", "reports", "platform", "dam", "sdk", "ai"]  # colour follows the area
LANG_ORDER = ["JavaScript", "TypeScript", "Python"]               # then "Other"
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


# ---------------------------------------------------------------- helpers
def fmt(n):
    return f"{n:,}"


def compact(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1000:.0f}k"
    if n >= 1000:
        return f"{n / 1000:.1f}k"
    return str(n)


def nice_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def hour_label(h):
    return {0: "12 AM", 12: "12 PM"}.get(h, f"{h % 12} {'AM' if h < 12 else 'PM'}")


def text(x, y, s, size=12, fill="text", weight=400, family=SANS, anchor="start",
         spacing=0, extra=""):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" fill="var(--{fill})" text-anchor="{anchor}"{ls} {extra}>'
            f"{escape(str(s))}</text>")


def hbar(x, y, w, h, color, delay=0.0, r=4):
    """Horizontal bar anchored left, rounded data end on the right."""
    w = max(w, r + 1)
    r = min(r, h / 2)
    d = (f"M{x},{y} H{x + w - r} Q{x + w},{y} {x + w},{y + r} V{y + h - r} "
         f"Q{x + w},{y + h} {x + w - r},{y + h} H{x} Z")
    return f'<path class="grow" style="animation-delay:{delay:.2f}s" d="{d}" fill="{color}"/>'


def vbar(x, base, w, h, color, delay=0.0, r=3):
    """Vertical bar anchored to the baseline, rounded data end on top."""
    if h <= 0:
        return ""
    r = min(r, w / 2, h)
    y = base - h
    d = (f"M{x},{base} V{y + r} Q{x},{y} {x + r},{y} H{x + w - r} "
         f"Q{x + w},{y} {x + w},{y + r} V{base} Z")
    return f'<path class="rise-y" style="animation-delay:{delay:.2f}s" d="{d}" fill="{color}"/>'


def frame(t, h, label, right, body, title):
    """Card chrome: themed tokens, background glow, header, animations."""
    tokens = ";".join(f"--{k}:{v}" for k, v in t.items() if isinstance(v, str))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<style>
svg{{{tokens}}}
.rise{{opacity:0;animation:rise .7s cubic-bezier(.2,.8,.2,1) forwards}}
.grow{{transform-box:fill-box;transform-origin:left center;transform:scaleX(0);animation:grow 1.1s cubic-bezier(.2,.8,.2,1) forwards}}
.rise-y{{transform-box:fill-box;transform-origin:center bottom;transform:scaleY(0);animation:growy .9s cubic-bezier(.2,.8,.2,1) forwards}}
.pop{{opacity:0;animation:pop .5s ease-out forwards}}
.pulse{{animation:pulse 1.8s ease-in-out infinite}}
.sweep{{animation:sweep 6s linear infinite}}
@keyframes rise{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
@keyframes grow{{to{{transform:scaleX(1)}}}}
@keyframes growy{{to{{transform:scaleY(1)}}}}
@keyframes pop{{to{{opacity:1}}}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.2}}}}
@keyframes sweep{{from{{transform:translateX(-300px)}}to{{transform:translateX({W + 300}px)}}}}
@media (prefers-reduced-motion:reduce){{.rise,.grow,.rise-y,.pop,.pulse,.sweep{{animation:none;opacity:1;transform:none}}.sweep{{display:none}}}}
</style>
<defs>
<radialGradient id="glow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(80 0) scale(520 260)">
<stop offset="0" stop-color="{t['accent']}" stop-opacity="{t['glow']}"/><stop offset="1" stop-color="{t['accent']}" stop-opacity="0"/></radialGradient>
<radialGradient id="glow2" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate({W - 60} {h}) scale(420 220)">
<stop offset="0" stop-color="{t['accent2']}" stop-opacity="{t['glow'] * 0.8:.2f}"/><stop offset="1" stop-color="{t['accent2']}" stop-opacity="0"/></radialGradient>
<linearGradient id="rule" x1="0" x2="1"><stop offset="0" stop-color="{t['accent']}"/><stop offset="1" stop-color="{t['accent2']}"/></linearGradient>
<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="{t['accent']}" stop-opacity="0"/><stop offset=".5" stop-color="{t['accent']}" stop-opacity=".9"/><stop offset="1" stop-color="{t['accent']}" stop-opacity="0"/></linearGradient>
<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{t['grid']}"/></pattern>
<clipPath id="card"><rect width="{W}" height="{h}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{h}" fill="{t['bg']}"/>
<rect width="{W}" height="{h}" fill="url(#dots)"/>
<rect width="{W}" height="{h}" fill="url(#glow)"/>
<rect width="{W}" height="{h}" fill="url(#glow2)"/>
<rect x="0" y="0" width="{W}" height="2" fill="url(#rule)"/>
<rect class="sweep" x="0" y="0" width="240" height="2" fill="url(#shine)"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="14" fill="none" stroke="{t['border']}"/>
<circle cx="30" cy="34" r="4" fill="{t['accent']}"/>
{text(42, 38, label, 11.5, "muted", 600, MONO, spacing=2.2)}
{right}
{body}
</svg>
"""


def live_badge(t, updated):
    label = f"updated {nice_date(updated)}"
    x = W - 24 - len(label) * 6.7 - 52
    return (f'<circle class="pulse" cx="{x}" cy="34" r="4" fill="{t["live"]}"/>'
            + text(x + 10, 38, "LIVE", 11, "text", 700, MONO, spacing=1.5)
            + text(x + 46, 38, "·", 11, "faint", 400, MONO)
            + text(W - 24, 38, label, 11, "muted", 400, MONO, "end"))


# ---------------------------------------------------------------- cards
def card_scoreboard(s, t):
    ty, tm = s["tenure"]
    span = f"{ty} yr{'s' * (ty != 1)}" + (f" {tm} mo{'s' * (tm != 1)}" if tm else "")
    joined = date.fromisoformat(s["joined"]).strftime("%b %Y")
    weekday_share = round(100 * sum(s["weekdays"][:5]) / max(1, sum(s["weekdays"])))
    peak_hour = max(range(24), key=lambda h: s["hours"][h])
    busiest = WEEKDAYS[max(range(7), key=lambda d: s["weekdays"][d])]
    net = s["added"] - s["deleted"]

    tiles = [
        ("CONTRIBUTIONS", fmt(s["contributions"]), "", f"{fmt(s['last_year'])} in the last 12 months"),
        ("COMMITS", fmt(s["commits"]), "", f"across {s['repos']} repositories"),
        ("LINES SHIPPED", compact(s["added"]), "", f"+{fmt(s['added'])} / −{fmt(s['deleted'])}"),
        ("PULL REQUESTS", fmt(s["prs"]), "", f"+ {fmt(s['reviews'])} code reviews"),
        ("ACTIVE DAYS", fmt(s["active_days"]), "", f"of {fmt(s['calendar_days'])} days on the clock"),
        ("WORKDAY STREAK", fmt(s["longest_workday_streak"]), "days",
         f"current: {s['current_workday_streak']} · weekends excused"),
        ("PRODUCTS", str(s["products"]), "", "from ad ops to agentic AI"),
        ("PEAK HOUR", hour_label(peak_hour), "", f"busiest: {busiest} · {weekday_share}% on weekdays"),
    ]
    tw, th, gap, x0, y0 = 189, 92, 12, 24, 120
    out = []
    for i, (label, value, unit, sub) in enumerate(tiles):
        col, row = i % 4, i // 4
        x, y = x0 + col * (tw + gap), y0 + row * (th + gap)
        val_w = len(value) * 18.2
        unit_svg = text(16 + val_w + 6, 60, unit, 13, "muted", 500, MONO) if unit else ""
        out.append(
            f'<g transform="translate({x},{y})"><g class="rise" style="animation-delay:{0.08 * i + 0.1:.2f}s">'
            f'<rect width="{tw}" height="{th}" rx="10" fill="{t["panel"]}" stroke="{t["border"]}"/>'
            f'<rect x="16" y="0" width="28" height="2" fill="url(#rule)"/>'
            + text(16, 26, label, 10, "muted", 600, MONO, spacing=1.4)
            + text(16, 60, value, 30, "text", 700, MONO, spacing=-0.5)
            + unit_svg
            + text(16, 80, sub, 10.5, "muted")
            + "</g></g>")

    # Languages: one stacked bar, 2px surface gaps, legend with direct shares.
    langs = s["languages"]
    total = sum(langs.values()) or 1
    parts = [(name, langs.get(name, 0)) for name in LANG_ORDER]
    parts.append(("Other", total - sum(v for _, v in parts)))
    parts = [(n, v) for n, v in parts if v > 0]
    bx, by, bw, bh = 24, 346, W - 48, 10
    x = bx
    segs, legend = [], []
    lx = bx
    for i, (name, v) in enumerate(parts):
        w = bw * v / total - (2 if i < len(parts) - 1 else 0)
        color = t["series"][i] if name != "Other" else t["faint"]
        rx = 3
        segs.append(f'<rect x="{x:.1f}" y="{by}" width="{max(w, 1):.1f}" height="{bh}" rx="{rx}" '
                    f'fill="{color}"><title>{name}: {v * 100 / total:.0f}% of lines</title></rect>')
        x += w + 2
        pct = f"{v * 100 / total:.0f}%" if v * 100 / total >= 1 else "<1%"
        legend.append(f'<rect x="{lx}" y="{by + 22}" width="10" height="10" rx="2" fill="{color}"/>'
                      + text(lx + 16, by + 31, name, 11.5, "text", 500)
                      + text(lx + 16 + len(name) * 6.6 + 6, by + 31, pct, 11.5, "muted", 400, MONO))
        lx += 16 + len(name) * 6.6 + 6 + len(pct) * 7.2 + 22

    body = (
        f'<g class="rise">'
        + text(24, 80, f"{span} of shipping at {s['company']}", 22, "text", 700)
        + text(24, 102, f"{s['role']} · {joined} → present · {s['products']} products · "
                        f"{s['repos']} repositories", 13, "muted")
        + "</g>"
        + "".join(out)
        + f'<g class="rise" style="animation-delay:.8s">'
        + text(24, by - 10, "LANGUAGES · BY LINES WRITTEN", 10, "muted", 600, MONO, spacing=1.4)
        + f'<g class="grow" style="animation-delay:.9s">{"".join(segs)}</g>'
        + "".join(legend) + "</g>"
    )
    h = 400
    title = (f"{s['company']} career scoreboard: {fmt(s['contributions'])} contributions, "
             f"{fmt(s['commits'])} commits, {fmt(s['prs'])} pull requests")
    return frame(t, h, f"{s['company'].upper()} · CAREER SCOREBOARD", live_badge(t, s["updated"]),
                 body, title)


def card_seasons(s, t):
    seasons = s["seasons"]
    best = max(seasons, key=lambda r: r["contributions"])
    top = max(r["contributions"] for r in seasons) or 1
    cols = [("COMMITS", 556), ("PRS", 622), ("REVIEWS", 704), ("ACTIVE DAYS", 816)]
    y0, rh = 104, 46
    out = [text(24, 84, "SEASON", 10, "muted", 600, MONO, spacing=1.4),
           text(128, 84, "CONTRIBUTIONS", 10, "muted", 600, MONO, spacing=1.4)]
    out += [text(x, 84, c, 10, "muted", 600, MONO, "end", 1.4) for c, x in cols]
    track_x, track_w = 196, 270
    for i, r in enumerate(seasons):
        y = y0 + i * rh
        cy = y + rh / 2
        tag = ""
        if r["live"]:
            tag = (f'<rect x="72" y="{cy - 9}" width="48" height="18" rx="9" fill="none" stroke="{t["live"]}"/>'
                   f'<circle class="pulse" cx="83" cy="{cy}" r="3" fill="{t["live"]}"/>'
                   + text(90, cy + 3.5, "LIVE", 9, "text", 700, MONO, spacing=1))
        elif r is best:
            tag = (f'<rect x="72" y="{cy - 9}" width="48" height="18" rx="9" fill="none" stroke="{t["accent"]}"/>'
                   + text(96, cy + 3.5, "BEST", 9, "text", 700, MONO, "middle", 1))
        w = track_w * r["contributions"] / top
        out.append(
            f'<g class="rise" style="animation-delay:{0.1 + 0.1 * i:.2f}s">'
            + (f'<line x1="24" x2="{W - 24}" y1="{y}" y2="{y}" stroke="{t["grid"]}"/>' if i else "")
            + text(24, cy + 5.5, r["year"], 16, "text", 700, MONO) + tag
            + text(128, cy + 5, fmt(r["contributions"]), 14, "text", 700, MONO)
            + f'<rect x="{track_x}" y="{cy - 4}" width="{track_w}" height="8" rx="4" fill="{t["track"]}"/>'
            + hbar(track_x, cy - 4, w, 8, t["accent"], 0.3 + 0.1 * i)
            + "".join(text(x, cy + 5, fmt(r[k]), 13.5, "text", 500, MONO, "end")
                      for (c, x), k in zip(cols, ["commits", "prs", "reviews", "active_days"]))
            + f"<title>{r['year']}: {fmt(r['contributions'])} contributions</title></g>")
    h = y0 + len(seasons) * rh + 18
    return frame(t, h, "SEASON BY SEASON", text(W - 24, 38, "a season = a calendar year", 11, "muted",
                                                 400, MONO, "end"),
                 "".join(out), "Contributions per year")


def card_areas(s, t):
    areas = [(k, s["areas"][k]) for k in AREA_ORDER if k in s["areas"]]
    ranked = sorted(areas, key=lambda kv: -kv[1]["commits"])
    total = sum(a["commits"] for _, a in areas) or 1
    top = max(a["commits"] for _, a in areas) or 1
    y0, rh = 72, 54
    out = []
    track_x, track_w = 470, 220
    for i, (key, a) in enumerate(ranked):
        color = t["series"][AREA_ORDER.index(key)]
        y = y0 + i * rh
        cy = y + rh / 2
        first = a["first"][:4]
        last = "now" if a["last"][:4] == s["updated"][:4] else a["last"][:4]
        years = first if first == last else f"{first} – {last}"
        share = 100 * a["commits"] / total
        out.append(
            f'<g class="rise" style="animation-delay:{0.1 + 0.08 * i:.2f}s">'
            + (f'<line x1="24" x2="{W - 24}" y1="{y}" y2="{y}" stroke="{t["grid"]}"/>' if i else "")
            + f'<rect x="24" y="{cy - 14}" width="4" height="28" rx="2" fill="{color}"/>'
            + text(40, cy - 3, a["name"], 14.5, "text", 650)
            + text(40, cy + 14, a["tag"], 11, "muted")
            + text(352, cy + 4, years, 11.5, "muted", 500, MONO)
            + f'<rect x="{track_x}" y="{cy - 4}" width="{track_w}" height="8" rx="4" fill="{t["track"]}"/>'
            + hbar(track_x, cy - 4, track_w * a["commits"] / top, 8, color, 0.3 + 0.08 * i)
            + text(W - 24, cy - 2, f"{fmt(a['commits'])} commits", 13, "text", 700, MONO, "end")
            + text(W - 24, cy + 14, f"{share:.0f}% · +{compact(a['added'])} lines", 11, "muted", 400, MONO, "end")
            + f"<title>{escape(a['name'])}: {fmt(a['commits'])} commits, {a['repos']} repos</title></g>")
    h = y0 + len(ranked) * rh + 14
    return frame(t, h, "WHAT I'VE BUILT",
                 text(W - 24, 38, f"{len(areas)} products · ranked by commits", 11, "muted", 400, MONO, "end"),
                 "".join(out), "Product areas by commits")


def card_rhythm(s, t):
    heat = s["heatmap"]
    counts = sorted(v for _, v in heat if v)
    # Quartile buckets of non-zero days so one outlier doesn't wash out the map.
    q = [counts[int(len(counts) * f)] for f in (0.25, 0.5, 0.75)] if counts else [1, 2, 3]

    def level(v):
        if not v:
            return 0
        return 1 + sum(v > x for x in q)

    step, cell, gx, gy = 14, 11, 58, 92
    first = date.fromisoformat(heat[0][0])
    out = []
    months_seen = set()
    for k, v in heat:
        d = date.fromisoformat(k)
        wk = ((d - first).days + (first.weekday() + 1) % 7) // 7
        row = (d.weekday() + 1) % 7  # Sunday on top, like GitHub
        x, y = gx + wk * step, gy + row * step
        if d.day <= 7 and row == 0 or (d == first):
            m = d.strftime("%b")
            if (m, d.year) not in months_seen and wk < 52:
                months_seen.add((m, d.year))
                out.append(text(x, gy - 8, m, 10, "muted", 400, MONO))
        out.append(f'<rect class="pop" style="animation-delay:{0.15 + wk * 0.018:.2f}s" x="{x}" y="{y}" '
                   f'width="{cell}" height="{cell}" rx="2.5" fill="{t["heat"][level(v)]}">'
                   f"<title>{d.strftime('%a %d %b %Y')}: {v} contribution{'s' * (v != 1)}</title></rect>")
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(text(24, gy + row * step + 9.5, name, 10, "muted", 400, MONO))
    ly = gy + 7 * step + 18
    lx = W - 24 - 5 * 14 - 34
    out.append(text(lx - 8, ly + 9.5, "Less", 10, "muted", 400, MONO, "end"))
    for i, c in enumerate(t["heat"]):
        out.append(f'<rect x="{lx + i * 14}" y="{ly}" width="{cell}" height="{cell}" rx="2.5" fill="{c}"/>')
    out.append(text(lx + 5 * 14 + 4, ly + 9.5, "More", 10, "muted", 400, MONO))
    bd = s["best_day"]
    out.append(text(24, ly + 9.5, f"best day: {bd['count']} on {nice_date(bd['date'])} · "
                                  f"longest run: {s['longest_streak']} days straight", 10.5, "muted", 400, MONO))

    # Rhythm: hour-of-day and day-of-week, one series each (title names it, no legend).
    base = ly + 128
    hx, hw = 24, 372
    hs = s["hours"]
    hmax = max(hs) or 1
    peak = max(range(24), key=lambda h: hs[h])
    out.append(text(hx, ly + 46, "WHEN I COMMIT · HOUR OF DAY (IST)", 10, "muted", 600, MONO, spacing=1.4))
    bwid = hw / 24
    for h, v in enumerate(hs):
        bh = 56 * v / hmax
        color = t["accent"] if h == peak else t["heat"][2] if v else t["track"]
        out.append(vbar(hx + h * bwid + 2, base, bwid - 4, bh, color, 0.4 + h * 0.02))
    out.append(f'<line x1="{hx}" x2="{hx + hw}" y1="{base + .5}" y2="{base + .5}" stroke="{t["border"]}"/>')
    for h, lab in ((0, "12a"), (6, "6a"), (12, "12p"), (18, "6p")):
        out.append(text(hx + h * bwid + 2, base + 16, lab, 10, "muted", 400, MONO))
    out.append(text(hx + peak * bwid + bwid / 2, base - 56 * hs[peak] / hmax - 6,
                    hour_label(peak), 10, "text", 700, MONO, "middle"))

    wx, ww = 444, W - 24 - 444
    ws = s["weekdays"]
    wmax = max(ws) or 1
    wpeak = max(range(7), key=lambda d: ws[d])
    out.append(text(wx, ly + 46, "DAY OF WEEK · COMMITS", 10, "muted", 600, MONO, spacing=1.4))
    slot = ww / 7
    for d, v in enumerate(ws):
        bh = 56 * v / wmax
        color = t["accent"] if d == wpeak else t["heat"][2]
        out.append(vbar(wx + d * slot + slot * 0.2, base, slot * 0.6, bh, color, 0.5 + d * 0.05))
        out.append(text(wx + d * slot + slot / 2, base + 16, WEEKDAYS[d][:3], 10,
                        "text" if d == wpeak else "muted", 700 if d == wpeak else 400, MONO, "middle"))
    out.append(text(wx + wpeak * slot + slot / 2, base - 62, fmt(ws[wpeak]), 10, "text", 700, MONO, "middle"))
    out.append(f'<line x1="{wx}" x2="{wx + ww}" y1="{base + .5}" y2="{base + .5}" stroke="{t["border"]}"/>')

    h = base + 34
    return frame(t, h, "THE LAST 12 MONTHS",
                 text(W - 24, 38, f"{fmt(s['last_year'])} contributions", 11, "muted", 400, MONO, "end"),
                 "".join(out), "Contribution heatmap and working rhythm")


CARDS = {"scoreboard": card_scoreboard, "seasons": card_seasons,
         "areas": card_areas, "rhythm": card_rhythm}


def render_all(stats, outdir):
    os.makedirs(outdir, exist_ok=True)
    for name, fn in CARDS.items():
        for mode, theme in THEMES.items():
            with open(os.path.join(outdir, f"{name}-{mode}.svg"), "w") as f:
                f.write(fn(stats, theme))
