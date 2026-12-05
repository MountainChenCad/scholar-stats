import json, os, re
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup

SCHOLAR_ID = "NCJPhJcAAAAJ"
GITHUB_USER = "MountainChenCad"
OUT_PATH = "metrics.json"


def fetch_scholar(user_id):
    url = f"https://scholar.google.com/citations?user={user_id}&hl=en"
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }
    resp = requests.get(url, headers=headers, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    stats = [el.get_text(strip=True) for el in soup.select("td.gsc_rsb_std")]
    if len(stats) < 3:
        raise ValueError("Scholar stats not found")

    years = [el.get_text(strip=True) for el in soup.select("span.gsc_g_t")]
    counts = [int(el.get_text(strip=True)) for el in soup.select("span.gsc_g_al")]
    return {
        "total_citations": int(stats[0]),
        "h_index": int(stats[2]),
        "cites_per_year": {y: c for y, c in zip(years, counts) if re.fullmatch(r"\d{4}", y)},
    }


def fetch_github_stars(username):
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    total, page = 0, 1
    while True:
        r = requests.get(
            f"https://api.github.com/users/{username}/repos",
            params={"per_page": 100, "type": "owner", "page": page},
            headers=headers,
            timeout=20,
        )
        r.raise_for_status()
        repos = r.json()
        if not repos:
            break
        total += sum(repo.get("stargazers_count", 0) for repo in repos)
        if len(repos) < 100:
            break
        page += 1
    return total


def main():
    data = json.load(open(OUT_PATH, encoding="utf-8")) if os.path.exists(OUT_PATH) else {}
    try:
        data.update(fetch_scholar(SCHOLAR_ID))
    except Exception as e:
        print(f"Scholar skipped: {e}")
    try:
        data["github_stars"] = fetch_github_stars(GITHUB_USER)
    except Exception as e:
        print(f"GitHub skipped: {e}")
    data["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
