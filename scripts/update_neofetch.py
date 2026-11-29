import os
import json
import html
import urllib.request
from datetime import datetime, timezone

USERNAME = "mchmddiazz"
TOKEN = os.environ.get("GITHUB_TOKEN")

PINNED_PROJECTS = [
    "shopify-product-filter",
    "j-ginda",
    "wfx-tamdev",
    "wfx-telegram-bot",
]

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
        description
        stargazerCount
        primaryLanguage {
          name
        }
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

def truncate(text, max_len):
    if not text:
        return "No description"
    text = text.strip()
    return text if len(text) <= max_len else text[: max_len - 3].rstrip() + "..."

def render_neofetch(user):
    uptime = calculate_uptime(user["createdAt"])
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

    followers = user["followers"]["totalCount"]
    following = user["following"]["totalCount"]
    contributions = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    with open("scripts/template.svg", "r", encoding="utf-8") as f:
        svg = f.read()

    replacements = {
        "{{UPTIME}}": html.escape(uptime),
        "{{LANGUAGES}}": html.escape(top_langs_str),
        "{{REPOS}}": pad_right(repo_count),
        "{{STARS}}": str(total_stars),
        "{{FOLLOWERS}}": pad_right(followers),
        "{{FOLLOWING}}": str(following),
        "{{CONTRIBUTIONS}}": pad_right(contributions),
        "{{TOP_REPO}}": html.escape(top_repo_str),
    }

    for placeholder, val in replacements.items():
        svg = svg.replace(placeholder, val)

    with open("neofetch.svg", "w", encoding="utf-8") as f:
        f.write(svg)

def render_projects(user):
    repo_map = {r["name"]: r for r in user["repositories"]["nodes"]}

    with open("scripts/projects_template.svg", "r", encoding="utf-8") as f:
        svg = f.read()

    for idx, repo_name in enumerate(PINNED_PROJECTS, start=1):
        repo = repo_map.get(repo_name, {})
        display_name = truncate(repo_name + "/", 24)
        desc = truncate(repo.get("description"), 40)
        lang = (repo.get("primaryLanguage") or {}).get("name") or "Shell"
        stars = f"★ {repo.get('stargazerCount', 0)}"

        svg = svg.replace(f"{{{{P{idx}_NAME}}}}", html.escape(display_name))
        svg = svg.replace(f"{{{{P{idx}_DESC}}}}", html.escape(desc))
        svg = svg.replace(f"{{{{P{idx}_LANG}}}}", html.escape(lang[:10]))
        svg = svg.replace(f"{{{{P{idx}_STARS}}}}", html.escape(stars))

    with open("projects.svg", "w", encoding="utf-8") as f:
        f.write(svg)

def main():
    user = fetch_github_data()
    render_neofetch(user)
    render_projects(user)
    print("Successfully generated neofetch.svg and projects.svg")

if __name__ == "__main__":
    main()