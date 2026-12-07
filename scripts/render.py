"""Render combined activity cards (SVG) from data/activity.json."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "data" / "activity.json").read_text())["days"]
OUT = ROOT / "assets"

BG, PANEL, TEXT, MUTED, ACCENT, WORK, PERSONAL = (
    "#232f3e", "#2c3a4c", "#e6e6e6", "#8b98a9", "#ff9900", "#ff9900", "#4fb3d9",
)
SCALE = ["#2c3a4c", "#5c3d12", "#8f5a0d", "#c77a06", "#ff9900"]
FONT = "font-family='Segoe UI, Ubuntu, Helvetica, Arial, sans-serif'"
TR_MONTHS = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
EN_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def total(d: date) -> tuple[int, int]:
    v = DATA.get(d.isoformat())
    return (v["work"], v["personal"]) if v else (0, 0)


def level(n: int) -> int:
    if n == 0:
        return 0
    return 1 if n <= 2 else 2 if n <= 5 else 3 if n <= 10 else 4


def fmt(n: int) -> str:
    return f"{n:,}"


def streaks(today: date) -> tuple[int, int]:
    days = sorted(date.fromisoformat(k) for k, v in DATA.items() if v["work"] + v["personal"])
    longest = run = 0
    prev = None
    for d in days:
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        longest = max(longest, run)
        prev = d
    current = 0
    d = today if sum(total(today)) else today - timedelta(days=1)
    while sum(total(d)):
        current += 1
        d -= timedelta(days=1)
    return longest, current


def heatmap(today: date) -> str:
    cell, gap, left, top = 13, 3, 40, 88
    start = today - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)  # back to Sunday
    weeks = (today - start).days // 7 + 1
    width = left + weeks * (cell + gap) + 20
    height = top + 7 * (cell + gap) + 50

    work_sum = pers_sum = 0
    rects, months = [], []
    last_month = None
    for w in range(weeks):
        for dow in range(7):
            d = start + timedelta(days=w * 7 + dow)
            if d > today:
                continue
            wk, ps = total(d)
            if d >= today - timedelta(days=364):
                work_sum, pers_sum = work_sum + wk, pers_sum + ps
            x, y = left + w * (cell + gap), top + dow * (cell + gap)
            rects.append(
                f"<rect x='{x}' y='{y}' width='{cell}' height='{cell}' rx='3' fill='{SCALE[level(wk + ps)]}'>"
                f"<title>{d.isoformat()}: {wk + ps} commit (work {wk}, personal {ps})</title></rect>"
            )
            if dow == 0 and d.month != last_month and d.day <= 7:
                months.append(f"<text x='{x}' y='{top - 8}' fill='{MUTED}' font-size='11' {FONT}>{EN_MONTHS[d.month - 1]}</text>")
                last_month = d.month
    labels = "".join(
        f"<text x='{left - 8}' y='{top + i * (cell + gap) + 10}' fill='{MUTED}' font-size='10' text-anchor='end' {FONT}>{t}</text>"
        for i, t in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )
    lx = width - 20 - 5 * (cell + gap) - 70
    legend = (
        f"<text x='{lx}' y='{height - 16}' fill='{MUTED}' font-size='11' {FONT}>Less</text>"
        + "".join(f"<rect x='{lx + 32 + i * (cell + gap)}' y='{height - 27}' width='{cell}' height='{cell}' rx='3' fill='{c}'/>" for i, c in enumerate(SCALE))
        + f"<text x='{lx + 36 + 5 * (cell + gap)}' y='{height - 16}' fill='{MUTED}' font-size='11' {FONT}>More</text>"
    )
    split = (
        f"<circle cx='{left + 4}' cy='{height - 20}' r='4' fill='{WORK}'/>"
        f"<text x='{left + 14}' y='{height - 16}' fill='{MUTED}' font-size='11' {FONT}>Work {fmt(work_sum)}</text>"
        f"<circle cx='{left + 110}' cy='{height - 20}' r='4' fill='{PERSONAL}'/>"
        f"<text x='{left + 120}' y='{height - 16}' fill='{MUTED}' font-size='11' {FONT}>Personal {fmt(pers_sum)}</text>"
    )
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>"
        f"<rect width='100%' height='100%' rx='8' fill='{BG}'/>"
        f"<text x='{left - 20}' y='32' fill='{ACCENT}' font-size='17' font-weight='600' {FONT}>{fmt(work_sum + pers_sum)} commits in the last year</text>"
        f"<text x='{left - 20}' y='50' fill='{MUTED}' font-size='11.5' {FONT}>Work and personal GitHub accounts combined · updated {today.isoformat()}</text>"
        + "".join(months) + labels + "".join(rects) + split + legend + "</svg>"
    )


def stats(today: date) -> str:
    all_work = sum(v["work"] for v in DATA.values())
    all_pers = sum(v["personal"] for v in DATA.values())
    active = sum(1 for v in DATA.values() if v["work"] + v["personal"])
    longest, current = streaks(today)
    years: dict[str, int] = {}
    for k, v in DATA.items():
        years[k[:4]] = years.get(k[:4], 0) + v["work"] + v["personal"]

    width, height = 908, 170
    tiles = [
        (fmt(all_work + all_pers), "total commits"),
        (fmt(active), "active days"),
        (f"{longest} d", "longest streak"),
        (f"{current} d", "current streak"),
    ]
    tw = (width - 40 - 3 * 12) // 4
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>",
           f"<rect width='100%' height='100%' rx='8' fill='{BG}'/>"]
    for i, (big, small) in enumerate(tiles):
        x = 20 + i * (tw + 12)
        out.append(f"<rect x='{x}' y='20' width='{tw}' height='72' rx='6' fill='{PANEL}'/>")
        out.append(f"<text x='{x + 16}' y='55' fill='{ACCENT}' font-size='24' font-weight='700' {FONT}>{big}</text>")
        out.append(f"<text x='{x + 16}' y='77' fill='{MUTED}' font-size='12' {FONT}>{small}</text>")
    # work / personal split bar
    bx, by, bw = 20, 118, width - 40
    wpart = round(bw * all_work / max(1, all_work + all_pers))
    out.append(f"<text x='{bx}' y='{by - 6}' fill='{TEXT}' font-size='12' {FONT}>All-time split</text>")
    out.append(f"<rect x='{bx}' y='{by}' width='{bw}' height='10' rx='5' fill='{PERSONAL}'/>")
    out.append(f"<rect x='{bx}' y='{by}' width='{wpart}' height='10' rx='5' fill='{WORK}'/>")
    out.append(f"<circle cx='{bx + 4}' cy='{by + 30}' r='4' fill='{WORK}'/><text x='{bx + 14}' y='{by + 34}' fill='{MUTED}' font-size='11.5' {FONT}>Work account · {fmt(all_work)}</text>")
    out.append(f"<circle cx='{bx + 200}' cy='{by + 30}' r='4' fill='{PERSONAL}'/><text x='{bx + 210}' y='{by + 34}' fill='{MUTED}' font-size='11.5' {FONT}>Personal account · {fmt(all_pers)}</text>")
    yr = "  ·  ".join(f"{y}: {fmt(n)}" for y, n in sorted(years.items()))
    out.append(f"<text x='{bx + bw}' y='{by + 34}' fill='{MUTED}' font-size='11.5' text-anchor='end' {FONT}>{yr}</text>")
    out.append("</svg>")
    return "".join(out)


LANG_COLORS = ["#ff9900", "#4fb3d9", "#7ccf8a", "#c77dff", "#ff6b6b", "#ffd166", "#5eead4", "#94a3b8"]


def wakatime() -> dict | None:
    """Public WakaTime stats; falls back to the last saved copy."""
    import urllib.request
    cache = ROOT / "data" / "wakatime.json"
    try:
        with urllib.request.urlopen("https://wakatime.com/api/v1/users/serkanyasr/stats", timeout=30) as r:
            d = json.load(r)["data"]
        keep = {"total": d["human_readable_total"],
                "languages": [{"name": l["name"], "percent": l["percent"], "text": l["text"]}
                              for l in d["languages"] if l["name"] != "Other"][:8]}
        cache.write_text(json.dumps(keep, indent=1))
        return keep
    except Exception:
        return json.loads(cache.read_text()) if cache.exists() else None


def languages(w: dict) -> str:
    width, height = 908, 200
    langs = w["languages"]
    shown = sum(l["percent"] for l in langs) or 1
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>",
           f"<rect width='100%' height='100%' rx='8' fill='{BG}'/>",
           f"<text x='20' y='32' fill='{ACCENT}' font-size='17' font-weight='600' {FONT}>{w['total']} of tracked coding time</text>",
           f"<text x='20' y='50' fill='{MUTED}' font-size='11.5' {FONT}>WakaTime across all my editors · top languages</text>"]
    x, bw = 20.0, width - 40
    out.append(f"<clipPath id='bar'><rect x='20' y='68' width='{bw}' height='12' rx='6'/></clipPath><g clip-path='url(#bar)'>")
    for i, l in enumerate(langs):
        seg = bw * l["percent"] / shown
        out.append(f"<rect x='{x:.1f}' y='68' width='{seg + 0.5:.1f}' height='12' fill='{LANG_COLORS[i]}'/>")
        x += seg
    out.append("</g>")
    col = (width - 40) // 2
    for i, l in enumerate(langs):
        cx, cy = 20 + (i % 2) * col, 108 + (i // 2) * 24
        out.append(f"<circle cx='{cx + 5}' cy='{cy - 4}' r='5' fill='{LANG_COLORS[i]}'/>")
        out.append(f"<text x='{cx + 18}' y='{cy}' fill='{TEXT}' font-size='12.5' {FONT}>{l['name']}</text>")
        out.append(f"<text x='{cx + col - 20}' y='{cy}' fill='{MUTED}' font-size='12' text-anchor='end' {FONT}>{l['text']} · {l['percent']:.1f}%</text>")
    out.append("</svg>")
    return "".join(out)


def main() -> None:
    today = date.today()
    OUT.mkdir(exist_ok=True)
    (OUT / "activity-heatmap.svg").write_text(heatmap(today))
    (OUT / "activity-stats.svg").write_text(stats(today))
    w = wakatime()
    if w:
        (OUT / "languages.svg").write_text(languages(w))


if __name__ == "__main__":
    main()
