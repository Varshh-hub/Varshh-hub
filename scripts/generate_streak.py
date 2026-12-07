
import os
import json
import urllib.request
from datetime import datetime, date, timedelta, timezone
from pathlib import Path

USERNAME = "Varshh-hub"
TOKEN = os.environ["GH_TOKEN"]

OUTPUT = Path("output/contribution-streak.svg")
OUTPUT.parent.mkdir(parents=True, exist_ok=True)


def fetch_contributions():
    today = datetime.now(timezone.utc)
    start = datetime(2000, 1, 1, tzinfo=timezone.utc)

    query = """
    query($username: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $username) {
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
        "query": query,
        "variables": {
            "username": USERNAME,
            "from": start.isoformat(),
            "to": today.isoformat()
        }
    }

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "Contribution-Arcade-Generator"
        }
    )

    with urllib.request.urlopen(request) as response:
        result = json.loads(response.read())

    if result.get("errors"):
        raise RuntimeError(result["errors"])

    calendar = (
        result["data"]["user"]["contributionsCollection"]
        ["contributionCalendar"]
    )

    days = []

    for week in calendar["weeks"]:
        for item in week["contributionDays"]:
            days.append({
                "date": date.fromisoformat(item["date"]),
                "count": item["contributionCount"]
            })

    return calendar["totalContributions"], days


def calculate_streaks(days):
    if not days:
        return 0, 0

    day_map = {item["date"]: item["count"] for item in days}
    today = datetime.now(timezone.utc).date()

    # Current streak can end today or yesterday.
    anchor = today if day_map.get(today, 0) > 0 else today - timedelta(days=1)

    current = 0
    cursor = anchor

    while day_map.get(cursor, 0) > 0:
        current += 1
        cursor -= timedelta(days=1)

    longest = 0
    running = 0
    previous = None

    for item in days:
        current_date = item["date"]

        if previous and current_date != previous + timedelta(days=1):
            running = 0

        if item["count"] > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0

        previous = current_date

    return current, longest


def generate_svg(total, current, longest):
    now = datetime.now(timezone.utc).strftime("%d %b %Y · %H:%M UTC")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg"
        width="1100" height="390" viewBox="0 0 1100 390">

    <defs>
      <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#FFF3A3"/>
        <stop offset="50%" stop-color="#FFD700"/>
        <stop offset="100%" stop-color="#F59E0B"/>
      </linearGradient>

      <filter id="glow">
        <feGaussianBlur stdDeviation="5" result="blur"/>
        <feMerge>
          <feMergeNode in="blur"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>

      <pattern id="grid" width="24" height="24"
          patternUnits="userSpaceOnUse">
        <path d="M24 0H0V24" fill="none"
          stroke="#242424" stroke-width="0.7"/>
      </pattern>
    </defs>

    <!-- ARCADE BACKGROUND -->
    <rect width="1100" height="390" rx="20" fill="#050505"/>
    <rect width="1100" height="390" rx="20"
        fill="url(#grid)" opacity="0.28"/>
    <rect x="2" y="2" width="1096" height="386" rx="19"
        fill="none" stroke="#333333" stroke-width="2"/>

    <!-- HEADER -->
    <text x="45" y="48" fill="#FFD700"
        font-family="monospace" font-size="17"
        font-weight="bold" letter-spacing="3">
        CONTRIBUTION ARCADE
    </text>

    <text x="1055" y="48" text-anchor="end"
        fill="#777777" font-family="monospace" font-size="12">
        PLAYER 01 // VARSHH-HUB
    </text>

    <line x1="45" y1="68" x2="1055" y2="68"
        stroke="#333333"/>

    <!-- LEFT: TOTAL CONTRIBUTIONS -->
    <rect x="45" y="95" width="310" height="220"
        rx="14" fill="#0C0C0C" stroke="#333333"/>

    <text x="200" y="139" text-anchor="middle"
        fill="#999999" font-family="monospace" font-size="13">
        TOTAL CONTRIBUTIONS
    </text>

    <text x="200" y="222" text-anchor="middle"
        fill="url(#gold)" font-family="monospace"
        font-size="66" font-weight="bold" filter="url(#glow)">
        {total:,}
    </text>

    <text x="200" y="270" text-anchor="middle"
        fill="#777777" font-family="monospace" font-size="12">
        ALL-TIME ACTIVITY
    </text>

    <!-- CENTER: CURRENT STREAK -->
    <rect x="395" y="95" width="310" height="220"
        rx="14" fill="#0C0C0C" stroke="#FFD700"
        stroke-width="1.5"/>

    <circle cx="550" cy="190" r="74"
        fill="none" stroke="#333333" stroke-width="9"/>

    <circle cx="550" cy="190" r="74"
        fill="none" stroke="url(#gold)" stroke-width="9"
        stroke-dasharray="8 5" filter="url(#glow)"/>

    <text x="550" y="203" text-anchor="middle"
        fill="#FFD700" font-family="monospace"
        font-size="58" font-weight="bold">
        {current}
    </text>

    <text x="550" y="290" text-anchor="middle"
        fill="#FFD700" font-family="monospace"
        font-size="15" font-weight="bold">
        CURRENT STREAK
    </text>

    <!-- RIGHT: LONGEST STREAK -->
    <rect x="745" y="95" width="310" height="220"
        rx="14" fill="#0C0C0C" stroke="#333333"/>

    <text x="900" y="139" text-anchor="middle"
        fill="#999999" font-family="monospace" font-size="13">
        LONGEST STREAK
    </text>

    <text x="900" y="222" text-anchor="middle"
        fill="url(#gold)" font-family="monospace"
        font-size="66" font-weight="bold" filter="url(#glow)">
        {longest}
    </text>

    <text x="900" y="270" text-anchor="middle"
        fill="#777777" font-family="monospace" font-size="12">
        PERSONAL BEST
    </text>

    <!-- FOOTER -->
    <line x1="45" y1="340" x2="1055" y2="340"
        stroke="#333333"/>

    <text x="45" y="366" fill="#FFD700"
        font-family="monospace" font-size="11">
        INSERT COIN. WRITE CODE. LEVEL UP.
    </text>

    <text x="1055" y="366" text-anchor="end"
        fill="#777777" font-family="monospace" font-size="10">
        UPDATED: {now}
    </text>

    </svg>
    """

    OUTPUT.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    total, days = fetch_contributions()
    current, longest = calculate_streaks(days)

    generate_svg(total, current, longest)

    print("Contribution Arcade updated!")
    print(f"Total contributions: {total}")
    print(f"Current streak: {current}")
    print(f"Longest streak: {longest}")
