"""
NBA Stats API fetcher usando la libreria nba_api.
Raccoglie giocatori, lineup, shot locations, hustle stats.

Usage:
    python -m scraper.nba_api_fetcher
    python -m scraper.nba_api_fetcher --season 2024-25
"""
import argparse
import json
import time
from pathlib import Path

from nba_api.stats.endpoints import (
    CommonAllPlayers,
    LeagueDashLineups,
    LeagueDashPlayerShotLocations,
    LeagueDashTeamStats,
    LeagueHustleStatsPlayer,
)
from nba_api.stats.static import teams as nba_teams

OUTPUT_DIR = Path("data/raw/nba_api")
DELAY = 1.2  # secondi tra chiamate API


def _save_json(data: list | dict, filename: str):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / filename
    path.write_text(json.dumps(data, indent=2, default=str))
    print(f"  Saved {path} ({len(data) if isinstance(data, list) else 'dict'})")


def fetch_all_players():
    print("Fetching all players (active + historical)...")
    endpoint = CommonAllPlayers(is_only_current_season=0, league_id="00", season="2024-25")
    time.sleep(DELAY)
    df = endpoint.get_data_frames()[0]
    records = df.to_dict(orient="records")
    _save_json(records, "players_list.json")
    return records


def fetch_lineups(season: str = "2024-25", min_minutes: int = 50):
    print(f"Fetching lineups for {season} (min {min_minutes} min)...")
    endpoint = LeagueDashLineups(
        season=season,
        season_type_all_star="Regular Season",
        measure_type_simple="Advanced",
        per_mode_simple="Per100Possessions",
        group_quantity=5,
    )
    time.sleep(DELAY)
    df = endpoint.get_data_frames()[0]
    df = df[df["MIN"] >= min_minutes]
    records = df.to_dict(orient="records")
    _save_json(records, "lineups_current.json")
    return records


def fetch_shot_locations(season: str = "2024-25"):
    print(f"Fetching shot locations for {season}...")
    endpoint = LeagueDashPlayerShotLocations(
        season=season,
        season_type_all_star="Regular Season",
        per_mode_simple="PerGame",
    )
    time.sleep(DELAY)
    df = endpoint.get_data_frames()[0]
    records = df.to_dict(orient="records")
    _save_json(records, "shot_locations.json")
    return records


def fetch_hustle_stats(season: str = "2024-25"):
    print(f"Fetching hustle stats for {season}...")
    endpoint = LeagueHustleStatsPlayer(
        season=season,
        season_type_all_star="Regular Season",
        per_mode_time="PerGame",
    )
    time.sleep(DELAY)
    df = endpoint.get_data_frames()[0]
    records = df.to_dict(orient="records")
    _save_json(records, "hustle_stats.json")
    return records


def fetch_team_stats(season: str = "2024-25"):
    print(f"Fetching team stats for {season}...")
    endpoint = LeagueDashTeamStats(
        season=season,
        season_type_all_star="Regular Season",
        measure_type_simple="Advanced",
        per_mode_simple="PerGame",
    )
    time.sleep(DELAY)
    df = endpoint.get_data_frames()[0]
    records = df.to_dict(orient="records")
    _save_json(records, "team_stats.json")

    # Salva anche lista statica franchigie con metadati
    static_teams = nba_teams.get_teams()
    _save_json(static_teams, "teams_static.json")
    return records


def run(season: str = "2024-25"):
    fetch_all_players()
    fetch_lineups(season)
    fetch_shot_locations(season)
    fetch_hustle_stats(season)
    fetch_team_stats(season)
    print("NBA API fetching complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", default="2024-25", help="Es: 2024-25")
    args = parser.parse_args()
    run(args.season)
