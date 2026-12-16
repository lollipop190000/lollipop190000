"""Regenerate profile SVGs from public GitHub data. Python 3.10+, no dependencies."""
from collections import Counter
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
import json
import os
import re

USER = "lollipop190000"
ASSETS = Path(__file__).resolve().parents[1] / "assets"


def get(url, api=False):
    headers = {"User-Agent": "public-profile-calendar", "Accept-Language": "en-US"}
    if api and os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return response.read().decode("utf-8")


class Calendar(HTMLParser):
    """Join public calendar cells to their accessible labels by ID."""

    def __init__(self):
        super().__init__()
        self.cells, self.labels = {}, {}
        self.target = None

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "td" and "data-date" in attr:
            self.cells[date.fromisoformat(attr["data-date"])] = (
                attr["id"], int(attr["data-level"]))
        if tag == "tool-tip":
            self.target = attr.get("for")

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.target = None

    def handle_data(self, data):
        if self.target:
            self.labels[self.target] = self.labels.get(self.target, "") + data

    def days(self):
        days = []
        for day, (key, level) in sorted(self.cells.items()):
            match = re.match(r"(No|[\d,]+) contributions? on ", self.labels[key].strip())
            if not match or level not in range(5):
                raise ValueError(f"Unexpected calendar label on {day}")
            value = match[1].replace(",", "")
            count = 0 if value == "No" else int(value)
            if bool(count) != bool(level):
                raise ValueError(f"Unexpected calendar level on {day}")
            days.append((day, count, level))
        if not 365 <= len(days) <= 372 or (days[-1][0] - days[0][0]).days != len(days)-1:
            raise ValueError("Incomplete GitHub calendar")
        return days


def public_activity():
    source = get(f"https://github.com/users/{USER}/contributions")
    cal = Calendar()
    cal.feed(source)
    days = cal.days()
    title = re.search(r'js-contribution-activity-description"[^>]*>\s*([\d,]+)\s+contributions?', source)
    if not title or int(title[1].replace(",", "")) != sum(x[1] for x in days):
        raise ValueError("Calendar and headline totals do not match")
    return days


def api(path):
    return json.loads(get("https://api.github.com/" + path, api=True))


def public_code():
    page, repos = 1, []
    while True:
        rows = api(f"users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos.extend(r for r in rows if not r["private"] and not r["fork"])
        if len(rows) < 100:
            break
        page += 1
    if not repos:
        raise ValueError("No public repositories returned")
    languages = Counter()
    for repo in repos:
        # Exclude this repository's artwork and automation from the language mix.
        if repo["name"].lower() != USER.lower():
            languages.update(api(f"repos/{USER}/{quote(repo['name'], safe='')}/languages"))
    if not sum(languages.values()):
        raise ValueError("No language data returned")
    return len(repos), sum(r["stargazers_count"] for r in repos), languages


def records(days):
    total = active = run = longest = 0
    for _, count, _ in days:
        total += count
        active += int(count > 0)
        run = run + 1 if count else 0
        longest = max(longest, run)
    peak, amount, _ = max(days, key=lambda d: d[1])
    return total, active, longest, peak, amount


STYLES = """
:root{--bg:#0b080b;--edge:#372026;--ink:#fff4f2;--text:#d6bec1;--red:#ff484c;--hot:#ff8177;
--c0:#29151b;--c1:#8c1c2b;--c2:#dc2735;--c3:#ff534f;--c4:#ffafa0;--c5:#5b303c}
@media(prefers-color-scheme:light){:root{--bg:#fffbfa;--edge:#f1cfd1;--ink:#370910;--text:#693741;
--red:#c40826;--hot:#b30b20;--c0:#fae4e4;--c1:#ffaea7;--c2:#fa5c59;--c3:#d3122d;--c4:#81051b;--c5:#aa777e}}
text{font-family:Arial,"Liberation Sans",sans-serif}
.m{font-family:SFMono-Regular,Consolas,"Liberation Mono",monospace}
@keyframes build{from{opacity:.12;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
@keyframes flash{0%,9%,100%{opacity:1}4%{opacity:.52}}
@media(prefers-reduced-motion:no-preference){
.build{animation:build .48s var(--t) ease-out backwards}
.week{animation:build .45s var(--t) ease-out backwards,flash 9s calc(2s + var(--t)) ease-in-out infinite}}
"""


def box(x, y, w, h, color, r=2):
    return (f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
            f'rx="{r}" fill="var(--{color})"/>')


def text(x, y, value, size, color="ink", weight=400, anchor="start", mono=False):
    return (f'<text x="{x:.2f}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'class="{"m" if mono else "s"}" text-anchor="{anchor}" '
            f'fill="var(--{color})">{escape(str(value))}</text>')


def animate(content, delay, cls="build"):
    return f'<g class="{cls}" style="--t:{delay:.3f}s">{content}</g>'


def card(w, h, title, detail, body, description):
    small = w == 520
    margin = 23 if small else 37
    header = box(margin, 30 if small else 36, 12 if small else 14, 12 if small else 14, "red")
    header += text(49 if small else 66, 44 if small else 52, title, 24 if small else 26, weight=700)
    header += text(w-margin, 43 if small else 51, detail, 16 if small else 18, "text", 400, "end", True)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img"><title>{escape(description)}</title>'
            f'<style>{STYLES}</style><rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" '
            f'rx="15" fill="var(--bg)" stroke="var(--edge)" stroke-width="1.5"/>'
            f'{header}{body}</svg>\n')


# Hand-drawn pixel icons for commits, calendar days, and streaks.
ICONS = [
    ("000000000", "000111000", "001111100", "011000110", "111000111", "011000110", "001111100", "000111000", "000000000"),
    ("001000100", "011111110", "110000011", "111111111", "100000001", "101010101", "100000001", "101010101", "111111111"),
    ("000010000", "000011000", "000111100", "010111110", "011111110", "111101111", "111000111", "011000110", "001101100"),
]


def activity(days, small):
    total, active, longest, peak, amount = records(days)
    w, margin = (520, 23) if small else (960, 37)
    width = w - 2*margin
    metrics = [(f"{total:,}", "Contributions"), (active, "Active days"), (longest, "Longest streak")]
    body = ""
    for index, (value, label) in enumerate(metrics):
        center = margin + width*(index+.5)/3
        y = 106 if small else 125
        step = 3 if small else 4
        size = 37 if small else 49
        x = center - (len(str(value)) * size * .6 + step*9 + 14)/2
        icon = "".join(box(x+col*step, y-step*9+row*step, step-.35, step-.35, "red", .45)
                       for row, line in enumerate(ICONS[index]) for col, bit in enumerate(line) if bit == "1")
        metric = icon + text(x+step*9+14, y, value, size, weight=700, mono=True)
        metric += text(center, y+28, label, 18 if small else 20, "text", anchor="middle")
        body += animate(metric, .42 + index*.14)
        if index:
            body += box(center-width/6, y-35, 1.3, 64, "edge", 0)

    start = days[0][0] - timedelta(days=(days[0][0].weekday()+1) % 7)
    weeks = (days[-1][0] - start).days//7 + 1
    step = width / weeks
    grid_y = 187 if small else 218
    gap = 1.7 if small else 3
    last_label = -100
    for col in range(weeks):
        x = margin + col*step
        sunday = start + timedelta(days=7*col)
        if sunday.day <= 7 and x-last_label >= (49 if small else 48) and x < w-margin-31:
            body += text(x, grid_y-12, sunday.strftime("%b"), 16 if small else 17, "text", mono=True)
            last_label = x
        column = ""
        for row in range(7):
            i = col*7 + row - (days[0][0]-start).days
            if 0 <= i < len(days):
                column += box(x, grid_y+row*step, step-gap, step-gap, f"c{days[i][2]}", 1.4 if small else 2.6)
        body += animate(column, .4+col*.021, "week")
    y = round(grid_y+7*step)+35
    if amount:
        peak_text = f"Best day · {peak:%b} {peak.day}  ·  {amount:,} contribution{'s' if amount!=1 else ''}"
        if small:
            peak_text = f"Best day  ·  {peak:%b} {peak.day}  ·  {amount:,}"
        body += text(margin, y, peak_text, 17 if small else 18, "hot", 500, mono=True)
    x = w-margin-(178 if small else 201)
    body += text(x, y, "Less", 16, "text", mono=True)
    for i in range(5):
        size = 12 if small else 15
        body += box(x+48+i*(size+4), y-size+2, size, size, f"c{i}")
    body += text(w-margin, y, "More", 16, "text", anchor="end", mono=True)
    end = days[-1][0]
    stamp = f"{end:%b} {end.day}, {end.year}"
    detail = ("1 year · " if small else "Past year · ") + stamp
    desc = (f"GitHub activity through {stamp}. {total} contributions on {active} days. "
            f"Longest streak of {longest} days. Best day of {amount} contributions.")
    return card(w, y+31, "GitHub activity", detail, body, desc)


def language_card(info, small):
    repos, stars, languages = info
    w, margin = (520, 23) if small else (960, 37)
    total = sum(languages.values())
    items = languages.most_common(4)
    other = total - sum(count for _, count in items)
    if other:
        items.append(("Other", other))
    # Round cumulative boundaries to keep the pixel strip exactly 100 cells long.
    step = (w-2*margin)/100
    colors = ["c3", "c4", "c2", "c1", "c5"]
    body, cumulative, start = "", 0, 0
    legend = []
    for index, (name, count) in enumerate(items):
        cumulative += count
        end = round(cumulative*100/total)
        for i in range(start, end):
            body += animate(box(margin+step*i, 73 if small else 87, step*.82, 18 if small else 23,
                                colors[index], .85), .45+i*.012)
        start = end
        pct = f"{100*count/total:.1f}%"
        legend.append(f"{name} {pct}")
        if small:
            x, y = margin+(index%2)*257, 130+(index//2)*39
            label = text(x+20, y, name, 18, "text")
            label += text(x+218, y, pct, 17, "ink", 600, "end", True)
        else:
            x, y = [37, 209, 392, 630, 795][index], 155
            label = text(x+23, y, name, 19, "text")
            label += text(x+23, y+35, pct, 23, "ink", 600, mono=True)
        body += animate(box(x, y-12, 12, 12, colors[index])+label, .83+index*.1)
    detail = f"{repos} public repos · {stars} star{'s' if stars != 1 else ''}"
    return card(w, 238 if small else 224, "Languages", detail, body,
                detail+". Share of code by bytes. "+", ".join(legend))


def main():
    days, info = public_activity(), public_code()
    print("Contributions, days, longest streak, peak date and count:", records(days))
    print("Public repositories, stars and language bytes:", info)
    output = {}
    for small, suffix in ((False, ""), (True, "-small")):
        output[f"activity{suffix}.svg"] = activity(days, small)
        output[f"languages{suffix}.svg"] = language_card(info, small)
    for filename, content in output.items():
        (ASSETS / filename).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
