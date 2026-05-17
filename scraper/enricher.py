"""
Arricchisce i dati BBRef con quelli NBA API.
Aggiunge player_id NBA ai record BBRef dove disponibile.
"""
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process


def load_nba_api_players() -> pd.DataFrame:
    import json
    path = Path("data/raw/nba_api/players_list.json")
    if not path.exists():
        raise FileNotFoundError("Esegui prima nba_api_fetcher.py")
    data = json.loads(path.read_text())
    return pd.DataFrame(data)


def enrich_per_game_with_nba_ids(per_game_df: pd.DataFrame) -> pd.DataFrame:
    """Aggiunge colonna nba_player_id al dataframe BBRef per game."""
    try:
        nba_players = load_nba_api_players()
        nba_names = nba_players["DISPLAY_FIRST_LAST"].tolist()
        nba_ids = nba_players["PERSON_ID"].tolist()
    except FileNotFoundError:
        per_game_df["nba_player_id"] = None
        return per_game_df

    def match_id(name: str) -> int | None:
        if not name:
            return None
        result = process.extractOne(name, nba_names, scorer=fuzz.token_sort_ratio)
        if result and result[1] >= 85:
            idx = nba_names.index(result[0])
            return nba_ids[idx]
        return None

    per_game_df["nba_player_id"] = per_game_df["player"].apply(match_id)
    matched = per_game_df["nba_player_id"].notna().sum()
    total = len(per_game_df)
    print(f"  Enricher: matched {matched}/{total} ({matched/total*100:.1f}%)")
    return per_game_df
