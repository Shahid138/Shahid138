#!/usr/bin/env python3
"""Pull the last year of contributions from GitHub's GraphQL API into data/contributions.json.

Needs a token in GH_TOKEN (the workflow passes one). Standard library only.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import profile_data as P  # noqa: E402

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def main():
    token = os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("GH_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": P.LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        sys.exit(f"GraphQL error: {payload['errors']}")
    cal = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    out = {
        "login": P.LOGIN,
        "total": cal["totalContributions"],
        "weeks": [
            [{"date": d["date"], "count": d["contributionCount"]} for d in w["contributionDays"]]
            for w in cal["weeks"]
        ],
    }
    path = Path(__file__).resolve().parent.parent / "data" / "contributions.json"
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(f"{out['total']} contributions over {len(out['weeks'])} weeks")


if __name__ == "__main__":
    main()
