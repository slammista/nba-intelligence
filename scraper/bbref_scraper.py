"""
Basketball-Reference historical scraper.
Raccoglie stats giocatori (per game + advanced), team stats e awards dal 1946 a oggi.

Usage:
    python -m scraper.bbref_scraper          # full scrape 1946 → oggi
    python -m scraper.bbref_scraper --test   # solo 2022, 2023, 2024
    python -m scraper.bbref_scraper --force-refresh  # ignora checkpoint
"""
import argparse
import json
import random
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.basketball-reference.com"
CHECKPOINT_FILE = Path("data/raw/bbref_checkpoint.json")
OUTPUT_DIR = Path("data/processed")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def _delay():
    time.sleep(random.uniform(3.0, 5.0))


def _get_soup(url: str) -> BeautifulSoup | None:
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
        return BeautifulSoup(r.text, "html.parser")
    except requests.RequestException as e:
        print(f"  ERROR fetching {url}: {e}")
        return None


def _load_checkpoint() -> dict:
    if CHECKPOINT_FILE.exists():
        return json.loads(CHECKPOINT_FILE.read_text())
    return {"completed_years": [], "last_updated": None}


def _save_checkpoint(cp: dict):
    CHECKPOINT_FILE.parent.mkdir(parents=True, exist_ok=True)
    cp["last_updated"] = datetime.now().isoformat()
    CHECKPOINT_FILE.write_text(json.dumps(cp, indent=2))


def _parse_per_game_table(soup: BeautifulSoup, year: int) -> list[dict]:
    table = soup.find("table", {"id": "per_game_stats"})
    if not table:
        return []
    rows = []
    for tr in table.find("tbody").find_all("tr"):
        if "thead" in tr.get("class", []):
            continue
        tds = tr.find_all(["td", "th"])
        if not tds:
            continue
        row = {"season": year}
        for td in tds:
            stat = td.get("data-stat")
            if stat:
                row[stat] = td.get_text(strip=True) or None
        if row.get("player"):
            rows.append(row)
    return rows


def _parse_advanced_table(soup: BeautifulSoup, year: int) -> list[dict]:
    table = soup.find("table", {"id": "advanced_stats"})
    if not table:
        return []
    rows = []
    for tr in table.find("tbody").find_all("tr"):
        if "thead" in tr.get("class", []):
            continue
        tds = tr.find_all(["td", "th"])
        if not tds:
            continue
        row = {"season": year}
        for td in tds:
            stat = td.get("data-stat")
            if stat:
                row[stat] = td.get_text(strip=True) or None
        if row.get("player"):
            rows.append(row)
    return rows


def _parse_team_table(soup: BeautifulSoup, year: int) -> list[dict]:
    table = soup.find("table", {"id": "per_game-team"})
    if not table:
        table = soup.find("table", {"id": "team-stats-per_game"})
    if not table:
        return []
    rows = []
    for tr in table.find("tbody").find_all("tr"):
        tds = tr.find_all(["td", "th"])
        if not tds:
            continue
        row = {"season": year}
        for td in tds:
            stat = td.get("data-stat")
            if stat:
                row[stat] = td.get_text(strip=True) or None
        if row.get("team_name_abbr") or row.get("team_id"):
            rows.append(row)
    return rows


def _parse_awards(soup: BeautifulSoup, year: int) -> list[dict]:
    awards = []
    award_map = {
        "mvp_NBA": "MVP",
        "dpoy_NBA": "DPOY",
        "roy_NBA": "ROY",
        "smoy_NBA": "SMOY",
        "mip_NBA": "MIP",
    }
    for table_id, award_name in award_map.items():
        table = soup.find("table", {"id": table_id})
        if not table:
            continue
        for tr in table.find("tbody").find_all("tr"):
            tds = tr.find_all(["td", "th"])
            if not tds:
                continue
            row = {"season": year, "award": award_name}
            for td in tds:
                stat = td.get("data-stat")
                if stat:
                    row[stat] = td.get_text(strip=True) or None
            if row.get("player"):
                awards.append(row)
    return awards


def scrape_season(year: int) -> dict:
    """Scrape una singola stagione da BBRef. Ritorna dict con liste di record."""
    print(f"  Scraping season {year}...")
    result = {"per_game": [], "advanced": [], "teams": [], "awards": []}

    # Per game stats
    url = f"{BASE_URL}/leagues/NBA_{year}_per_game.html"
    soup = _get_soup(url)
    if soup:
        result["per_game"] = _parse_per_game_table(soup, year)
        print(f"    per_game: {len(result['per_game'])} rows")
    _delay()

    # Advanced stats
    url = f"{BASE_URL}/leagues/NBA_{year}_advanced.html"
    soup = _get_soup(url)
    if soup:
        result["advanced"] = _parse_advanced_table(soup, year)
        print(f"    advanced: {len(result['advanced'])} rows")
    _delay()

    # Team stats
    url = f"{BASE_URL}/leagues/NBA_{year}.html"
    soup = _get_soup(url)
    if soup:
        result["teams"] = _parse_team_table(soup, year)
        result["awards"] = _parse_awards(soup, year)
        print(f"    teams: {len(result['teams'])} rows, awards: {len(result['awards'])}")
    _delay()

    return result


def run(years: list[int], force_refresh: bool = False):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    cp = _load_checkpoint() if not force_refresh else {"completed_years": []}

    all_per_game, all_advanced, all_teams, all_awards = [], [], [], []

    for year in years:
        if year in cp["completed_years"]:
            print(f"  Skipping {year} (checkpoint)")
            continue

        data = scrape_season(year)
        all_per_game.extend(data["per_game"])
        all_advanced.extend(data["advanced"])
        all_teams.extend(data["teams"])
        all_awards.extend(data["awards"])

        cp["completed_years"].append(year)
        # Salva checkpoint ogni 5 stagioni
        if len(cp["completed_years"]) % 5 == 0:
            _save_checkpoint(cp)
            print(f"  Checkpoint saved ({len(cp['completed_years'])} seasons done)")

    _save_checkpoint(cp)

    # Salva parquet
    def _save(records: list[dict], name: str):
        if not records:
            print(f"  WARNING: no data for {name}")
            return
        df = pd.DataFrame(records)
        path = OUTPUT_DIR / f"bbref_{name}.parquet"
        df.to_parquet(path, index=False)
        print(f"  Saved {path} ({len(df)} rows)")

    _save(all_per_game, "players_per_game")
    _save(all_advanced, "players_advanced")
    _save(all_teams, "teams")
    _save(all_awards, "awards")

    print("BBRef scraping complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Solo stagioni 2022-2024")
    parser.add_argument("--force-refresh", action="store_true", help="Ignora checkpoint")
    parser.add_argument("--start-year", type=int, default=1946)
    parser.add_argument("--end-year", type=int, default=datetime.now().year)
    args = parser.parse_args()

    if args.test:
        years = [2022, 2023, 2024]
    else:
        years = list(range(args.start_year, args.end_year + 1))

    run(years, force_refresh=args.force_refresh)
