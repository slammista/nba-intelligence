"""
Feature engineering su players_master e teams_master.

Produce nba_features.parquet con:
- Feature performance giocatore (peak, prime, longevity, playoff delta)
- Feature contratto (cap_pct, value_score, contract_surplus)
- Feature squadra (net_rating, luck_adjusted_wins, depth score)
- Feature storica (era label, pace, three_point_revolution_index)

Usage:
    python -m ml.features
"""
from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED = Path("data/processed")

ERA_MAP = [
    (1946, 1954, "Pre-shot clock"),
    (1955, 1969, "Russell era"),
    (1970, 1979, "ABA merger era"),
    (1980, 2003, "Magic-Bird-Jordan era"),
    (2004, 9999, "Modern era"),
]


def assign_era(season: int) -> str:
    for start, end, label in ERA_MAP:
        if start <= season <= end:
            return label
    return "Unknown"


def compute_player_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Era
    df["era"] = df["season"].apply(assign_era)

    # Peak season score: miglior WS/48 + BPM in carriera
    def peak_score(grp: pd.DataFrame) -> pd.Series:
        ws48 = grp["ws_per_48"].fillna(0) if "ws_per_48" in grp.columns else pd.Series(0.0, index=grp.index)
        bpm = grp["bpm"].fillna(0) if "bpm" in grp.columns else pd.Series(0.0, index=grp.index)
        combined = ws48 * 0.5 + bpm * 0.05
        return combined

    if "ws_per_48" in df.columns and "bpm" in df.columns:
        df["peak_season_score"] = df.groupby("player", group_keys=False).apply(
            lambda g: peak_score(g)
        )
    else:
        df["peak_season_score"] = 0.0

    # Prime years: anni consecutivi con BPM > 3
    if "bpm" in df.columns:
        def count_prime_years(grp: pd.DataFrame) -> pd.Series:
            is_prime = grp.sort_values("season")["bpm"].fillna(0) > 3
            # Conta il massimo streak consecutivo
            max_streak = 0
            cur = 0
            for val in is_prime:
                cur = cur + 1 if val else 0
                max_streak = max(max_streak, cur)
            return pd.Series(max_streak, index=grp.index)

        df["prime_years"] = df.groupby("player", group_keys=False).apply(count_prime_years)
    else:
        df["prime_years"] = 0

    # Longevity score: n_stagioni × qualità_media
    if "ws_per_48" in df.columns:
        player_avg_ws = df.groupby("player")["ws_per_48"].transform("mean").fillna(0)
        player_seasons = df.groupby("player")["season"].transform("count")
        df["longevity_score"] = (player_seasons * player_avg_ws).clip(lower=0)
    else:
        df["longevity_score"] = 0.0

    # Efficiency era-adjusted: TS% normalizzato per media stagione
    if "ts_pct" in df.columns:
        season_mean = df.groupby("season")["ts_pct"].transform("mean")
        df["efficiency_era_adjusted"] = (df["ts_pct"].fillna(0) - season_mean.fillna(0)) * 100
    else:
        df["efficiency_era_adjusted"] = 0.0

    # Impact score composito 0-100
    impact_parts = []
    if "ws" in df.columns:
        ws_norm = df["ws"].fillna(0).clip(0, 20) / 20
        impact_parts.append(ws_norm * 0.35)
    if "bpm" in df.columns:
        bpm_norm = (df["bpm"].fillna(0) + 10).clip(0, 20) / 20
        impact_parts.append(bpm_norm * 0.35)
    if "vorp" in df.columns:
        vorp_norm = df["vorp"].fillna(0).clip(0, 10) / 10
        impact_parts.append(vorp_norm * 0.30)

    if impact_parts:
        raw_impact = sum(impact_parts)
        df["impact_score"] = (raw_impact * 100).clip(0, 100).round(2)
    else:
        df["impact_score"] = 0.0

    return df


def compute_team_features(teams: pd.DataFrame) -> pd.DataFrame:
    teams = teams.copy()

    # Net rating
    if "off_rtg" in teams.columns and "def_rtg" in teams.columns:
        teams["off_rtg"] = pd.to_numeric(teams.get("off_rtg"), errors="coerce")
        teams["def_rtg"] = pd.to_numeric(teams.get("def_rtg"), errors="coerce")
        teams["net_rating"] = teams["off_rtg"] - teams["def_rtg"]
    else:
        teams["net_rating"] = np.nan

    # Pace of play
    if "pace" in teams.columns:
        teams["pace"] = pd.to_numeric(teams["pace"], errors="coerce")

    # Three-point revolution index (% di tiri da 3 sul totale della lega)
    if "fg3a_per_g" in teams.columns and "fga_per_g" in teams.columns:
        teams["fg3a_per_g"] = pd.to_numeric(teams["fg3a_per_g"], errors="coerce")
        teams["fga_per_g"] = pd.to_numeric(teams["fga_per_g"], errors="coerce")
        season_totals = teams.groupby("season").agg(
            total_3pa=("fg3a_per_g", "sum"),
            total_fga=("fga_per_g", "sum"),
        ).reset_index()
        season_totals["three_point_revolution_index"] = (
            season_totals["total_3pa"] / season_totals["total_fga"] * 100
        ).round(2)
        teams = teams.merge(season_totals[["season", "three_point_revolution_index"]], on="season", how="left")

    # Era label
    if "season" in teams.columns:
        teams["era"] = pd.to_numeric(teams["season"], errors="coerce").apply(
            lambda x: assign_era(int(x)) if pd.notna(x) else "Unknown"
        )

    return teams


def add_contract_features(
    players: pd.DataFrame, contracts: pd.DataFrame | None, cap_history: pd.DataFrame | None
) -> pd.DataFrame:
    if contracts is None:
        for col in ["cap_pct", "value_score", "is_max"]:
            players[col] = np.nan
        return players

    # Merge contracts con players (solo stagione corrente)
    current = contracts[["player_matched", "salary_2024_25_num", "cap_pct_2024_25"]].rename(
        columns={"player_matched": "player", "cap_pct_2024_25": "cap_pct"}
    )
    players = players.merge(current, on="player", how="left")

    # Value score: impact_score / cap_pct (alto = sottopagato)
    players["value_score"] = np.where(
        players["cap_pct"].fillna(0) > 0,
        (players["impact_score"] / players["cap_pct"]).round(3),
        np.nan,
    )

    # Is max: se cap_pct > 28%
    players["is_max"] = players["cap_pct"].fillna(0) > 28.0

    return players


def run():
    PROCESSED.mkdir(parents=True, exist_ok=True)

    print("Loading players_master...")
    players = pd.read_parquet(PROCESSED / "players_master.parquet")
    print(f"  {len(players)} rows")

    print("Computing player features...")
    players = compute_player_features(players)

    # Optional: contracts
    contracts = None
    cap_history = None
    if (PROCESSED / "contracts_master.parquet").exists():
        contracts = pd.read_parquet(PROCESSED / "contracts_master.parquet")
        print(f"  Contracts: {len(contracts)} rows")
    if Path("data/raw/hoopshype_cap_history.csv").exists():
        import csv
        cap_df = pd.read_csv("data/raw/hoopshype_cap_history.csv")
        cap_df["season_year"] = cap_df["season"].str.extract(r"(\d{4})").astype(float).astype("Int64")
        cap_history = cap_df

    print("Adding contract features...")
    players = add_contract_features(players, contracts, cap_history)

    # Save features
    out = PROCESSED / "nba_features.parquet"
    players.to_parquet(out, index=False)
    print(f"  Saved {out} ({len(players)} rows, {len(players.columns)} columns)")

    # Teams
    teams_path = PROCESSED / "teams_master.parquet"
    if teams_path.exists():
        print("Computing team features...")
        teams = pd.read_parquet(teams_path)
        teams = compute_team_features(teams)
        teams.to_parquet(teams_path, index=False)
        print(f"  Updated teams_master ({len(teams)} rows)")

    print("Feature engineering complete.")


if __name__ == "__main__":
    run()
