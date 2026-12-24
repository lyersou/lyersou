"""Draw an animated 'digital rain' SVG from a GitHub contribution calendar.

Usage: python digital_rain.py calendar.json out.svg
calendar.json is the GraphQL response for
user { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } }
"""
import json, random, sys
from datetime import date

GLYPHS = "01アイウエオカキクケコサシスセソ<>{}/=+;"
# show only katakana: each symbol is drawn as its own katakana. Picking from the unchanged
# GLYPHS keeps the random numbers, and so the layout of the rain, the same as before.
KATAKANA = dict(zip("01<>{}/=+;", "タチツテトナニヌネノ"))
COLORS = ["#0e4429", "#006d32", "#26a641", "#39d353"]  # GitHub's green levels
HEAD = "#d7ffe4"
COL_W, LINE, FONT = 16, 13, 12
TOP, RAIN_H, LABEL_H = 0, 140, 20
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def load(path):
    cal = json.load(open(path, encoding="utf-8"))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    return cal["totalContributions"], weeks


def stream(rng, x, length, color, dur, delay, bright):
    """One falling column of glyphs, ending just above the top edge, moved down by CSS."""
    spans = []
    for i in range(length):
        is_head = i == length - 1
        op = 1 if is_head else 0.15 + 0.85 * (i + 1) / length
        fill = HEAD if (is_head and bright) else color
        spans.append(f'<tspan x="{x}" dy="{LINE}" fill="{fill}" fill-opacity="{op:.2f}">{escape(KATAKANA.get(c := rng.choice(GLYPHS), c))}</tspan>')
    y0 = -(length + 1) * LINE
    return f'<text class="s" y="{y0}" style="animation-duration:{dur:.2f}s;animation-delay:-{delay:.2f}s">{"".join(spans)}</text>'


def escape(ch):
    return {"<": "&lt;", ">": "&gt;", "&": "&amp;"}.get(ch, ch)


def build(total, weeks, seed=2026):
    rng = random.Random(seed)
    sums = [sum(d["contributionCount"] for d in w) for w in weeks]
    top = max(sums) or 1
    width = len(weeks) * COL_W + COL_W
    height = RAIN_H + LABEL_H
    out, bright = [], []
    for i, s in enumerate(sums):
        x = COL_W * 0.6 + i * COL_W
        v = s / top
        if s == 0:
            color, length, dur = COLORS[0], rng.randint(3, 5), rng.uniform(16, 22)
        else:
            lvl = 1 + min(2, int(v * 3))
            color, length, dur = COLORS[lvl], 6 + round(v * 12), rng.uniform(10, 13) - v * 3
        (bright if s > 0 else out).append(stream(rng, x, length, color, dur, rng.uniform(0, dur), s > 0))
        if v > 0.4:  # draw and discard the old extra stream: it doubled busy columns, but skipping
            d3 = rng.uniform(9, 12) - v * 1.5  # its random numbers would reshuffle the rest of the rain
            stream(rng, x, 5 + round(v * 8), COLORS[3], d3, rng.uniform(0, d3), True)
        # a second, fainter stream keeps quiet columns moving; in busy columns it would cross the
        # bright stream, so it is drawn (to keep the random numbers) but not shown
        d2 = rng.uniform(15, 22)
        faint = stream(rng, x, rng.randint(3, 6), COLORS[0] if s == 0 else COLORS[1], d2, rng.uniform(0, d2), False)
        if s == 0:
            out.append(faint)

    # one label per month, evenly spaced; skip a leftover month of under 3 weeks at the start
    starts, last = [], None
    for i, w in enumerate(weeks):
        m = date.fromisoformat(w[0]["date"]).month
        if m != last:
            starts.append((i, m))
            last = m
    if len(starts) > 1 and starts[1][0] - starts[0][0] < 3:
        starts = starts[1:]
    starts = starts[:12]
    x0 = COL_W * 0.6 + starts[0][0] * COL_W
    step = (width - COL_W - x0) / len(starts)
    labels = [f'<text x="{x0 + k*step:.0f}" y="{RAIN_H + 15}" class="m">{MONTHS[m-1]}</text>' for k, (_, m) in enumerate(starts)]

    travel = RAIN_H + 20 * LINE
    css = f"""
.s{{font:{FONT}px Consolas,'MS Gothic','Hiragino Kaku Gothic ProN','Noto Sans Mono CJK JP','Noto Sans CJK JP',monospace;animation-name:fall;animation-timing-function:linear;animation-iteration-count:infinite}}
@keyframes fall{{from{{transform:translateY(0)}}to{{transform:translateY({travel}px)}}}}
.m{{font:10px 'Segoe UI',Helvetica,Arial,sans-serif;fill:#3b4261}}
@media (prefers-reduced-motion:reduce){{.s{{animation:none}}.s{{transform:translateY({RAIN_H*0.7:.0f}px)}}}}
"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">'
            f'<title>Digital rain made from {total} GitHub contributions in the last year</title>'
            f'<style>{css}</style><rect width="{width}" height="{height}" fill="#0d1117"/>'
            f'<clipPath id="r"><rect width="{width}" height="{RAIN_H}"/></clipPath>'
            f'<filter id="g" x="-50%" y="-10%" width="200%" height="120%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<g clip-path="url(#r)">{"".join(out)}<g filter="url(#g)">{"".join(bright)}</g></g>{"".join(labels)}</svg>')


if __name__ == "__main__":
    total, weeks = load(sys.argv[1])
    open(sys.argv[2], "w", encoding="utf-8").write(build(total, weeks))
    print("wrote", sys.argv[2])
