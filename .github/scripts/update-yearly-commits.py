import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


QUERY = """
query YearlyCommits($from: DateTime!, $to: DateTime!) {
  viewer {
    login
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
    }
  }
}
"""


def fetch_total(token, profile_login, now):
    start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    payload = json.dumps({
        "query": QUERY,
        "variables": {
            "from": start.isoformat(timespec="seconds"),
            "to": now.isoformat(timespec="seconds"),
        },
    }).encode("utf-8")
    request = Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "github-profile-yearly-commits",
        },
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)

    if result.get("errors"):
        raise ValueError("GitHub GraphQL could not return commit contributions.")

    viewer = result["data"]["viewer"]
    if viewer["login"].casefold() != profile_login.casefold():
        raise ValueError("The profile stats token must belong to the profile owner.")

    total = viewer["contributionsCollection"]["totalCommitContributions"]
    if type(total) is not int or total < 0:
        raise ValueError("GitHub returned an invalid commit total.")
    return total


def render_card(year, total):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="390" height="160" viewBox="0 0 390 160" role="img" aria-labelledby="title desc">
  <title id="title">{total:,} GitHub commit contributions in {year}</title>
  <desc id="desc">Year-to-date commit contributions across public and private repositories.</desc>
  <rect x="0.5" y="0.5" width="389" height="159" rx="8" fill="#0d1117" stroke="#30363d"/>
  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif">
    <text x="24" y="38" fill="#a5d6ff" font-size="17" font-weight="600">{year} commits</text>
    <text x="24" y="97" fill="#e6edf3" font-size="46" font-weight="700">{total:,}</text>
    <text x="25" y="132" fill="#8b949e" font-size="13">Year to date · public and private contributions</text>
  </g>
</svg>
'''


def main():
    now = datetime.now(timezone.utc)
    try:
        total = fetch_total(os.environ["PROFILE_STATS_TOKEN"], os.environ["PROFILE_LOGIN"], now)
    except URLError as error:
        raise SystemExit(f"Could not query GitHub ({error}).") from None
    except (KeyError, TypeError):
        raise SystemExit("Missing configuration or an unexpected GitHub response.") from None
    except ValueError as error:
        raise SystemExit(str(error)) from None

    Path("assets/yearly-commits.svg").write_text(
        render_card(now.year, total), encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
