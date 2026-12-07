
import os
import json
import urllib.request
import datetime as dt
import html
from pathlib import Path

USERNAME = "Varshh-hub"
TOKEN = os.environ["GITHUB_TOKEN"]

OUTPUT = Path("output/contribution-streak.svg")
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

TODAY = dt.datetime.now(dt.timezone.utc).date()
START = TODAY - dt.timedelta(days=364)

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

payload = {
    "query": QUERY,
    "variables": {
        "login": USERNAME,
        "from": f"{START}T00:00:00Z",
        "to": f"{TODAY}T23:59:59Z"
    }
}

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps(payload).encode(),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
)

with urllib.request.urlopen(request) as response:
    result = json.loads(response.read())

if "errors" in result:
    raise RuntimeError(result["errors"])

calendar = result["data"]["user"]["contributionsCollection"][
    "contributionCalendar"
]

days = {}

for week in calendar["weeks"]:
    for day in week["contributionDays"]:
        date = dt.date.fromisoformat(day["date"])
        days[date] = day["contributionCount"]

total = calendar["totalContributions"]
active = sum(1 for count in days.values() if count > 0)

# Calculate current streak.
current = 0
check = TODAY

if days.get(check, 0) == 0:
    check -= dt.timedelta(days=1)

while days.get(check, 0) > 0:
    current += 1
    check -= dt.timedelta(days=1)

# Calculate longest streak in the retrieved year.
longest = 0
running = 0

for date in sorted(days):
    if days[date] > 0:
        running += 1
        longest = max(longest, running)
    else:
        running = 0

# Unlock streak milestones.
milestones = [100, 200, 365]
next_goal = next(
    (goal for goal in milestones if longest < goal),
    None
)

# SVG helpers.
def esc(value):
    return html.escape(str(value))

def rect(x, y, w, h, fill, radius=5):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
        f'rx="{radius}" fill="{fill}"/>'
    )

def text(x, y, value, size=14, color="#FFFFFF",
         weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" fill="{color}" '
        f'font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}" '
        f'font-family="Arial, sans-serif">{esc(value)}</text>'
    )

def card(x, y, label, value, subtitle):
    return (
        rect(x, y, 218, 104, "#151515", 12)
        + text(x + 17, y + 27, label, 12, "#A1A1AA", 600)
        + text(x + 17, y + 68, value, 30, "#FFD700", 700)
        + text(x + 17, y + 89, subtitle, 10, "#858585")
    )

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" '
    'width="1000" height="510" viewBox="0 0 1000 510">',
    '<rect width="1000" height="510" rx="18" fill="#080808"/>',
    text(30, 40, "VARSHA A. / CONTRIBUTION DASHBOARD", 21, "#FFFFFF", 700),
    text(30, 65, "CONSISTENCY IS BUILT ONE DAY AT A TIME.", 11, "#999999"),
    text(970, 40, "LIVE GITHUB DATA", 11, "#FFD700", 700, "end"),
]

# Four stat cards.
svg.append(card(25, 88, "TOTAL CONTRIBUTIONS", total, "LAST 365 DAYS"))
svg.append(card(257, 88, "CURRENT STREAK", f"{current} DAYS", "CONSECUTIVE DAYS"))
svg.append(card(489, 88, "LONGEST STREAK", f"{longest} DAYS", "LAST 365 DAYS"))
svg.append(card(721, 88, "ACTIVE DAYS", active, "DAYS WITH CONTRIBUTIONS"))

# Milestone section.
svg.append(text(30, 232, "THE STREAK MILESTONES", 15, "#FFFFFF", 700))

for i, goal in enumerate(milestones):
    x = 30 + i * 315
    unlocked = longest >= goal

    fill = "#FFD700" if unlocked else "#292929"
    label_color = "#080808" if unlocked else "#888888"
    status = "UNLOCKED" if unlocked else "LOCKED"

    svg.append(rect(x, 249, 290, 53, fill, 9))
    svg.append(text(x + 16, 282, f"{goal} DAY CLUB", 18, label_color, 700))
    svg.append(text(x + 274, 281, status, 10, label_color, 700, "end"))

# Contribution heatmap.
svg.append(text(30, 337, "CONTRIBUTION ACTIVITY", 15, "#FFFFFF", 700))
svg.append(text(970, 337, "LAST 365 DAYS", 10, "#999999", 500, "end"))

heat_start_x = 30
heat_start_y = 357
cell = 11
gap = 4

for date, count in sorted(days.items()):
    # Sunday-based week layout.
    week = (date - START).days // 7
    weekday = (date.weekday() + 1) % 7

    x = heat_start_x + week * (cell + gap)
    y = heat_start_y + weekday * (cell + gap)

    if count == 0:
        color = "#202020"
    elif count <= 2:
        color = "#65500D"
    elif count <= 5:
        color = "#A98212"
    elif count <= 9:
        color = "#D5A900"
    else:
        color = "#FFD700"

    svg.append(rect(x, y, cell, cell, color, 3))

# Legend.
legend_x = 735
svg.append(text(735, 480, "LESS", 9, "#888888"))

for i, color in enumerate(
    ["#202020", "#65500D", "#A98212", "#D5A900", "#FFD700"]
):
    svg.append(rect(772 + i * 22, 466, 14, 14, color, 3))

svg.append(text(900, 480, "MORE", 9, "#888888"))

# Footer.
if next_goal:
    remaining = next_goal - longest
    footer = f"{remaining} DAYS TO THE {next_goal}-DAY CLUB"
else:
    footer = "ALL STREAK MILESTONES UNLOCKED"

svg.append(text(500, 502, footer, 12, "#FFD700", 700, "middle"))
svg.append("</svg>")

OUTPUT.write_text("\n".join(svg), encoding="utf-8")

print(f"Dashboard generated: {OUTPUT}")
print(f"Contributions: {total}")
print(f"Current streak: {current}")
print(f"Longest streak: {longest}")
