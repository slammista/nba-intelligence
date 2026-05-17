"""
NBA Stats API shot chart fetcher.
Dati disponibili dal 1996-97. Salva per giocatore e stagione.

Usage:
    python -m scraper.shot_chart_fetcher --season 2024-25
    python -m scraper.shot_chart_fetcher --player-id 2544 --season 2024-25
"""
import argparse
import json
import time
from pathlib import Path

from nba_api.stats.endpoints import ShotChartDetail, CommonAllPlayers

OUTPUT_DIR = Path("data/processed/shot_charts")
DELAY = 1.5


def _save_json(data: list, player_id: int, season: str):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    season_slug = season.replace("-", "_")
    path = OUTPUT_DIR / f"{player_id}_{season_slug}.json"
    path.write_text(json.dumps(data, indent=2, default=str))
    return path


def fetch_player_shot_chart(player_id: int, season: str) -> list[dict]:
    endpoint = ShotChartDetail(
        team_id=0,
        player_id=player_id,
        season_nullable=season,
        season_type_all_star="Regular Season",
        context_measure_simple="FGA",
    )
    time.sleep(DELAY)
    df = endpoint.get_data_frames()[0]
    return df.to_dict(orient="records")


def get_active_player_ids(season: str = "2024-25") -> list[int]:
    endpoint = CommonAllPlayers(is_only_current_season=1, league_id="00", season=season)
    time.sleep(DELAY)
    df = endpoint.get_data_frames()[0]
    return df["PERSON_ID"].tolist()


def run(season: str = "2024-25", player_id: int | None = None):
    if player_id:
        player_ids = [player_id]
    else:
        print(f"Fetching active player IDs for {season}...")
        player_ids = get_active_player_ids(season)
        print(f"  Found {len(player_ids)} active players")

    for pid in player_ids:
        season_slug = season.replace("-", "_")
        out_path = OUTPUT_DIR / f"{pid}_{season_slug}.json"
        if out_path.exists():
            continue

        try:
            shots = fetch_player_shot_chart(pid, season)
            if shots:
                path = _save_json(shots, pid, season)
                print(f"  Player {pid}: {len(shots)} shots → {path}")
        except Exception as e:
            print(f"  ERROR player {pid}: {e}")

    print("Shot chart fetching complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--season", default="2024-25")
    parser.add_argument("--player-id", type=int, default=None)
    args = parser.parse_args()
    run(args.season, args.player_id)
