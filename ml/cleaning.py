"""
Data cleaning e entity resolution cross-sorgente.

Steps:
1. Entity resolution: BBRef slug ↔ NBA API int ↔ HoopsHype name
2. Normalizzazione statistica per stagione (z-score era-adjustment)
3. Merge in players_master, teams_master, contracts_master, awards_master
4. Pulizia: rimozione stagioni con < 10 partite, gestione traded players

Usage:
    python -m ml.cleaning
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process

PROCESSED = Path("data/processed")
RAW = Path("data/raw")

NUMERIC_COLS_PER_GAME = [
    "g", "gs", "mp_per_g", "fg_per_g", "fga_per_g", "fg_pct",
    "fg3_per_g", "fg3a_per_g", "fg3_pct", "fg2_per_g", "fg2a_per_g", "fg2_pct",
    "efg_pct", "ft_per_g", "fta_per_g", "ft_pct",
    "orb_per_g", "drb_per_g", "trb_per_g", "ast_per_g",
    "stl_per_g", "blk_per_g", "tov_per_g", "pf_per_g", "pts_per_g",
]

NUMERIC_COLS_ADVANCED = [
    "per", "ts_pct", "fg3a_per_fga_pct", "fta_per_fga_pct",
    "orb_pct", "drb_pct", "trb_pct", "ast_pct", "stl_pct", "blk_pct",
    "tov_pct", "usg_pct", "ows", "dws", "ws", "ws_per_48",
    "obpm", "dbpm", "bpm", "vorp",
]

FRANCHISE_MAPPING = {
    "SEA": "OKC", "NJN": "BKN", "NJA": "BKN", "NOH": "NOP", "NOK": "NOP",
    "VAN": "MEM", "CHH": "CHA", "WSB": "WAS", "SDC": "LAC",
    "KCK": "SAC", "CIN": "SAC", "ROC": "SAC", "SYR": "PHI",
    "FTW": "DET", "MNL": "LAL", "AND": "PHI", "INO": "PHI",
    "TRI": "ATL", "MLH": "ATL", "STL": "ATL", "NOJ": "UTA",
}


def _to_numeric(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    for col in cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _normalize_team_abbr(abbr: str | None) -> str | None:
    if abbr is None:
        return None
    return FRANCHISE_MAPPING.get(str(abbr).upper(), str(abbr).upper())


def load_bbref_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    per_game = pd.read_parquet(PROCESSED / "bbref_players_per_game.parquet")
    advanced = pd.read_parquet(PROCESSED / "bbref_players_advanced.parquet")
    teams = pd.read_parquet(PROCESSED / "bbref_teams.parquet")
    awards = pd.read_parquet(PROCESSED / "bbref_awards.parquet")
    return per_game, advanced, teams, awards


def load_nba_api_players() -> pd.DataFrame | None:
    path = RAW / "nba_api/players_list.json"
    if not path.exists():
        print("  WARNING: nba_api players_list.json not found, skipping enrichment")
        return None
    return pd.DataFrame(json.loads(path.read_text()))


def load_hoopshype_contracts() -> pd.DataFrame | None:
    path = RAW / "hoopshype_contracts.csv"
    if not path.exists():
        print("  WARNING: hoopshype_contracts.csv not found")
        return None
    return pd.read_csv(path)


def load_cap_history() -> pd.DataFrame | None:
    path = RAW / "hoopshype_cap_history.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path)
    # Normalizza season string → start year int
    df["season_year"] = df["season"].str.extract(r"(\d{4})").astype(float).astype("Int64")
    return df


def entity_resolution(
    per_game: pd.DataFrame, nba_players: pd.DataFrame | None
) -> pd.DataFrame:
    """Aggiunge nba_player_id al dataframe BBRef tramite fuzzy matching."""
    if nba_players is None:
        per_game["nba_player_id"] = None
        return per_game

    nba_names = nba_players["DISPLAY_FIRST_LAST"].tolist()
    nba_ids = nba_players["PERSON_ID"].tolist()
    name_to_id = dict(zip(nba_names, nba_ids))

    unique_players = per_game["player"].dropna().unique()
    matched_map: dict[str, int | None] = {}

    for name in unique_players:
        result = process.extractOne(name, nba_names, scorer=fuzz.token_sort_ratio)
        if result and result[1] >= 85:
            matched_map[name] = name_to_id[result[0]]
        else:
            matched_map[name] = None

    per_game["nba_player_id"] = per_game["player"].map(matched_map)
    n_matched = per_game["nba_player_id"].notna().sum()
    print(f"  Entity resolution: {n_matched}/{len(per_game)} rows matched ({n_matched/len(per_game)*100:.1f}%)")
    return per_game


def compute_era_zscores(df: pd.DataFrame, stat_cols: list[str]) -> pd.DataFrame:
    """Calcola z-score per ogni statistica dentro ogni stagione."""
    df = df.copy()
    for col in stat_cols:
        if col not in df.columns:
            continue
        zscore_col = f"{col}_zscore"
        df[zscore_col] = df.groupby("season")[col].transform(
            lambda x: (x - x.mean()) / x.std(ddof=0) if x.std(ddof=0) > 0 else 0.0
        )
    return df


def build_players_master(
    per_game: pd.DataFrame,
    advanced: pd.DataFrame,
) -> pd.DataFrame:
    # Rimuovi stagioni con < 10 partite (per i giocatori con team=TOT, tieni solo TOT)
    per_game = _to_numeric(per_game, NUMERIC_COLS_PER_GAME)
    advanced = _to_numeric(advanced, NUMERIC_COLS_ADVANCED)

    # Filtra < 10 partite
    if "g" in per_game.columns:
        per_game = per_game[per_game["g"].fillna(0) >= 10]

    # Gestisci traded players: tieni solo la riga TOT (totale stagione)
    if "team_id" in per_game.columns:
        has_tot = per_game[per_game["team_id"] == "TOT"]["player"].unique()
        per_game = per_game[
            ~((per_game["player"].isin(has_tot)) & (per_game["team_id"] != "TOT"))
        ]

    # Normalizza abbreviazioni squadre
    if "team_id" in per_game.columns:
        per_game["team_id"] = per_game["team_id"].apply(_normalize_team_abbr)

    # Merge per_game + advanced on player + season
    merge_keys = ["player", "season"]
    advanced_cols = ["player", "season"] + [c for c in NUMERIC_COLS_ADVANCED if c in advanced.columns]
    if "team_id" in advanced.columns:
        advanced_cols.append("team_id")

    master = per_game.merge(
        advanced[list(set(advanced_cols))].drop_duplicates(subset=merge_keys),
        on=merge_keys,
        how="left",
        suffixes=("", "_adv"),
    )

    # Era z-scores
    zscore_targets = [c for c in NUMERIC_COLS_PER_GAME + NUMERIC_COLS_ADVANCED if c in master.columns]
    master = compute_era_zscores(master, zscore_targets)

    return master


def build_contracts_master(
    contracts: pd.DataFrame | None, cap_history: pd.DataFrame | None, players_master: pd.DataFrame
) -> pd.DataFrame | None:
    if contracts is None:
        return None

    # Risolvi player names nei contratti → usa per_game player list
    player_names = players_master["player"].dropna().unique().tolist()

    def match_contract_player(name: str) -> str | None:
        if not name:
            return None
        result = process.extractOne(name, player_names, scorer=fuzz.token_sort_ratio)
        return result[0] if result and result[1] >= 80 else name

    contracts["player_matched"] = contracts["player"].apply(match_contract_player)

    # Cap-adjusted salary
    if cap_history is not None and "salary_2024_25" in contracts.columns:
        current_cap = cap_history[cap_history["season_year"] == 2024]["salary_cap"].iloc[0] if len(cap_history) else 136_021_000
        contracts["salary_2024_25_num"] = pd.to_numeric(
            contracts["salary_2024_25"], errors="coerce"
        )
        contracts["cap_pct_2024_25"] = (
            contracts["salary_2024_25_num"] / current_cap * 100
        ).round(2)

    return contracts


def run():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    print("Loading data...")
    per_game, advanced, teams, awards = load_bbref_data()
    nba_players = load_nba_api_players()
    contracts = load_hoopshype_contracts()
    cap_history = load_cap_history()

    print(f"  per_game: {len(per_game)} rows | advanced: {len(advanced)} rows")

    # Entity resolution
    print("Entity resolution...")
    per_game = entity_resolution(per_game, nba_players)

    # Build players master
    print("Building players master...")
    players_master = build_players_master(per_game, advanced)
    out = PROCESSED / "players_master.parquet"
    players_master.to_parquet(out, index=False)
    print(f"  Saved {out} ({len(players_master)} rows)")

    # Teams master
    print("Building teams master...")
    if "team_id" in teams.columns:
        teams["team_id"] = teams["team_id"].apply(_normalize_team_abbr)
    teams_out = PROCESSED / "teams_master.parquet"
    teams.to_parquet(teams_out, index=False)
    print(f"  Saved {teams_out} ({len(teams)} rows)")

    # Awards master
    awards_out = PROCESSED / "awards_master.parquet"
    awards.to_parquet(awards_out, index=False)
    print(f"  Saved {awards_out} ({len(awards)} rows)")

    # Contracts master
    if contracts is not None:
        print("Building contracts master...")
        contracts_master = build_contracts_master(contracts, cap_history, players_master)
        if contracts_master is not None:
            contracts_out = PROCESSED / "contracts_master.parquet"
            contracts_master.to_parquet(contracts_out, index=False)
            print(f"  Saved {contracts_out} ({len(contracts_master)} rows)")

    # Summary
    n_players = players_master["player"].nunique() if "player" in players_master.columns else "?"
    n_seasons = players_master["season"].nunique() if "season" in players_master.columns else "?"
    print(f"\nSummary: {n_players} unique players, {n_seasons} seasons covered")
    print("Cleaning complete.")


if __name__ == "__main__":
    run()
