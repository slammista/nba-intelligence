"""
HoopsHype scraper per contratti e salary cap history.

Usage:
    python -m scraper.hoopshype_scraper
"""
import random
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = Path("data/raw")

TEAM_SLUGS = [
    "atlanta-hawks", "boston-celtics", "brooklyn-nets", "charlotte-hornets",
    "chicago-bulls", "cleveland-cavaliers", "dallas-mavericks", "denver-nuggets",
    "detroit-pistons", "golden-state-warriors", "houston-rockets", "indiana-pacers",
    "los-angeles-clippers", "los-angeles-lakers", "memphis-grizzlies", "miami-heat",
    "milwaukee-bucks", "minnesota-timberwolves", "new-orleans-pelicans", "new-york-knicks",
    "oklahoma-city-thunder", "orlando-magic", "philadelphia-76ers", "phoenix-suns",
    "portland-trail-blazers", "sacramento-kings", "san-antonio-spurs", "toronto-raptors",
    "utah-jazz", "washington-wizards",
]


def _get_headers() -> dict:
    try:
        from fake_useragent import UserAgent
        ua = UserAgent()
        return {"User-Agent": ua.random}
    except Exception:
        return {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
            )
        }


def _delay():
    time.sleep(random.uniform(2.0, 3.5))


def _get_soup(url: str, headers: dict) -> BeautifulSoup | None:
    try:
        r = requests.get(url, headers=headers, timeout=30)
        r.raise_for_status()
        return BeautifulSoup(r.text, "html.parser")
    except requests.RequestException as e:
        print(f"  ERROR {url}: {e}")
        return None


def scrape_team_contracts(team_slug: str, headers: dict) -> list[dict]:
    url = f"https://hoopshype.com/salaries/{team_slug}/"
    soup = _get_soup(url, headers)
    if not soup:
        return []

    records = []
    table = soup.find("table", {"class": lambda c: c and "hh-salaries" in c})
    if not table:
        return []

    rows = table.find_all("tr")[1:]  # skip header
    for row in rows:
        cols = row.find_all("td")
        if len(cols) < 2:
            continue
        player_name = cols[0].get_text(strip=True)
        if not player_name or player_name.lower() in ("player", "total"):
            continue

        salaries = []
        for col in cols[1:]:
            text = col.get_text(strip=True).replace("$", "").replace(",", "")
            salaries.append(text if text else None)

        records.append({
            "team": team_slug,
            "player": player_name,
            "salary_2024_25": salaries[0] if len(salaries) > 0 else None,
            "salary_2025_26": salaries[1] if len(salaries) > 1 else None,
            "salary_2026_27": salaries[2] if len(salaries) > 2 else None,
            "salary_2027_28": salaries[3] if len(salaries) > 3 else None,
            "salary_2028_29": salaries[4] if len(salaries) > 4 else None,
        })
    return records


def scrape_cap_history(headers: dict) -> list[dict]:
    url = "https://hoopshype.com/nba-salary-cap-history/"
    soup = _get_soup(url, headers)
    if not soup:
        return []

    records = []
    table = soup.find("table")
    if not table:
        return []

    for row in table.find_all("tr")[1:]:
        cols = row.find_all("td")
        if len(cols) < 2:
            continue
        season = cols[0].get_text(strip=True)
        cap_str = cols[1].get_text(strip=True).replace("$", "").replace(",", "")
        try:
            cap = int(cap_str)
        except ValueError:
            continue
        records.append({"season": season, "salary_cap": cap})

    return records


def run():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    headers = _get_headers()
    all_contracts = []

    for slug in TEAM_SLUGS:
        print(f"  Scraping {slug}...")
        contracts = scrape_team_contracts(slug, headers)
        all_contracts.extend(contracts)
        print(f"    {len(contracts)} players found")
        _delay()
        headers = _get_headers()  # rotate UA

    contracts_df = pd.DataFrame(all_contracts)
    contracts_path = OUTPUT_DIR / "hoopshype_contracts.csv"
    contracts_df.to_csv(contracts_path, index=False)
    print(f"  Saved {contracts_path} ({len(contracts_df)} rows)")

    print("  Scraping cap history...")
    cap_records = scrape_cap_history(headers)
    _delay()
    cap_df = pd.DataFrame(cap_records)
    cap_path = OUTPUT_DIR / "hoopshype_cap_history.csv"
    cap_df.to_csv(cap_path, index=False)
    print(f"  Saved {cap_path} ({len(cap_df)} rows)")

    print("HoopsHype scraping complete.")


if __name__ == "__main__":
    run()
