import os
import json
import urllib.request
from datetime import datetime, timezone

USERNAME = "mchmddiazz"
TOKEN = os.environ.get("GITHUB_TOKEN")

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    following { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
            }
          }
        }
      }
    }
  }
}
"""

def fetch_github_data():
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN environment variable is missing.")

    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "neofetch-readme-generator",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if "errors" in data:
            raise RuntimeError(f"GraphQL Error: {data['errors']}")
        return data["data"]["user"]

def calculate_uptime(created_at_str):
    created = datetime.strptime(created_at_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    total_months = (now.year - created.year) * 12 + (now.month - created.month)
    if now.day < created.day:
        total_months -= 1
    years, months = divmod(total_months, 12)
    return f"{years} years, {months} months on GitHub"

def pad_right(value, width=7):
    return str(value).ljust(width)

def main():
    user = fetch_github_data()

    # 1. Uptime
    uptime = calculate_uptime(user["createdAt"])

    # 2. Repos, Total Stars, and Languages
    repos = user["repositories"]["nodes"]
    repo_count = user["repositories"]["totalCount"]
    total_stars = sum(r["stargazerCount"] for r in repos)

    top_repo_node = max(repos, key=lambda r: r["stargazerCount"], default=None)
    top_repo_str = f"{top_repo_node['name'][:14]} (★{top_repo_node['stargazerCount']})" if top_repo_node else "N/A"

    lang_sizes = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_sizes[name] = lang_sizes.get(name, 0) + edge["size"]

    total_bytes = sum(lang_sizes.values()) or 1
    sorted_langs = sorted(lang_sizes.items(), key=lambda x: x[1], reverse=True)[:4]
    top_langs_str = ", ".join(f"{name} ({round((size / total_bytes) * 100)}%)" for name, size in sorted_langs)

    # 3. Social & Contributions
    followers = user["followers"]["totalCount"]
    following = user["following"]["totalCount"]
    contributions = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    # 4. Render SVG
    with open("scripts/template.svg", "r", encoding="utf-8") as f:
        svg = f.read()

    replacements = {
        "{{UPTIME}}": uptime,
        "{{LANGUAGES}}": top_langs_str,
        "{{REPOS}}": pad_right(repo_count),
        "{{STARS}}": str(total_stars),
        "{{FOLLOWERS}}": pad_right(followers),
        "{{FOLLOWING}}": str(following),
        "{{CONTRIBUTIONS}}": pad_right(contributions),
        "{{TOP_REPO}}": top_repo_str,
    }

    for placeholder, val in replacements.items():
        svg = svg.replace(placeholder, val)

    with open("neofetch.svg", "w", encoding="utf-8") as f:
        f.write(svg)

    print("Successfully generated animated neofetch.svg")

if __name__ == "__main__":
    main()