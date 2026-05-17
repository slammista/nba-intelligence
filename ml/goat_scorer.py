"""
GOAT Score composito — metodologia trasparente e difendibile.
5 dimensioni per 100 punti totali:
1. Peak Performance (25)
2. Sustained Excellence (20)
3. Playoff Impact (25)
4. Individual Accolades (15)
5. Longevity (15)

Usage:
    python -m ml.goat_scorer
    python -m ml.goat_scorer --sensitivity --championship-weight 35 --peak-weight 20
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED = Path("data/processed")

DEFAULT_WEIGHTS = {
    "peak": 25,
    "sustained": 20,
    "playoff": 25,
    "accolades": 15,
    "longevity": 15,
}

AWARD_COLS = {
    "mvp": "MVP",
    "fmvp": "Finals MVP",
    "champion": "Champion",
    "all_nba_first": "All-NBA 1st",
    "dpoy": "DPOY",
    "all_def_first": "All-Defensive 1st",
    "all_star": "All-Star",
}


def _safe(val, default=0.0) -> float:
    try:
        v = float(val)
        return v if np.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def _min_max_norm(series: pd.Series, lo: float = 0, hi: float = 1) -> pd.Series:
    mn, mx = series.min(), series.max()
    if mx == mn:
        return pd.Series(lo, index=series.index)
    return ((series - mn) / (mx - mn)) * (hi - lo) + lo


def compute_peak_score(players: pd.DataFrame, max_pts: int = 25) -> pd.Series:
    """Miglior singola stagione per BPM e WS/48, era-adjusted."""
    bpm_col = "bpm_zscore" if "bpm_zscore" in players.columns else "bpm"
    ws48_col = "ws_per_48_zscore" if "ws_per_48_zscore" in players.columns else "ws_per_48"

    def player_peak(grp: pd.DataFrame) -> float:
        bpm_peak = _safe(grp[bpm_col].max()) if bpm_col in grp.columns else 0.0
        ws48_peak = _safe(grp[ws48_col].max()) if ws48_col in grp.columns else 0.0
        return bpm_peak * 0.6 + ws48_peak * 0.4

    raw = players.groupby("player").apply(player_peak)
    normed = _min_max_norm(raw, 0, max_pts)
    return normed


def compute_sustained_score(players: pd.DataFrame, max_pts: int = 20) -> pd.Series:
    """Anni con BPM > 5 + career VORP."""
    bpm_col = "bpm" if "bpm" in players.columns else None
    vorp_col = "vorp" if "vorp" in players.columns else None

    def player_sustained(grp: pd.DataFrame) -> float:
        elite_seasons = 0
        if bpm_col:
            elite_seasons = int((grp[bpm_col].fillna(0) > 5).sum())
        career_vorp = _safe(grp[vorp_col].sum()) if vorp_col else 0.0
        return elite_seasons * 1.5 + career_vorp * 0.1

    raw = players.groupby("player").apply(player_sustained)
    normed = _min_max_norm(raw, 0, max_pts)
    return normed


def compute_playoff_score(players: pd.DataFrame, awards: pd.DataFrame | None, max_pts: int = 25) -> pd.Series:
    """Campionati, Finals MVP, Playoff BPM."""
    player_names = players["player"].unique()
    scores = pd.Series(0.0, index=player_names)

    if awards is not None and "award" in awards.columns and "player" in awards.columns:
        for player in player_names:
            player_awards = awards[awards["player"].str.contains(player, case=False, na=False)]
            championships = (player_awards["award"] == "Champion").sum()
            fmvp = (player_awards["award"].str.contains("Finals MVP", na=False)).sum()

            champ_pts = min(championships * 5, 15)
            fmvp_pts = min(fmvp * 2.5, 5)

            # Playoff BPM bonus (placeholder se non abbiamo dati playoff separati)
            scores[player] = champ_pts + fmvp_pts

    normed = _min_max_norm(scores, 0, max_pts)
    return normed


def compute_accolades_score(awards: pd.DataFrame | None, players: pd.DataFrame, max_pts: int = 15) -> pd.Series:
    """MVP, All-NBA First Team, All-Defensive First Team."""
    player_names = players["player"].unique()
    scores = pd.Series(0.0, index=player_names)

    if awards is None or "award" not in awards.columns:
        return pd.Series(0.0, index=player_names)

    for player in player_names:
        pa = awards[awards["player"].str.contains(player, case=False, na=False)]
        mvp_count = (pa["award"] == "MVP").sum()
        all_nba = (pa["award"].str.contains("All-NBA", na=False)).sum()
        all_def = (pa["award"].str.contains("All-Defensive", na=False)).sum()

        mvp_pts = min(mvp_count * 3, 8)
        all_nba_pts = min(all_nba * 0.5, 4)
        all_def_pts = min(all_def * 0.5, 3)

        scores[player] = mvp_pts + all_nba_pts + all_def_pts

    normed = _min_max_norm(scores, 0, max_pts)
    return normed


def compute_longevity_score(players: pd.DataFrame, max_pts: int = 15) -> pd.Series:
    """Stagioni al livello All-Star (BPM > 2) + career games pesato."""
    bpm_col = "bpm" if "bpm" in players.columns else None

    def player_longevity(grp: pd.DataFrame) -> float:
        allstar_seasons = 0
        if bpm_col:
            allstar_seasons = int((grp[bpm_col].fillna(0) > 2).sum())
        total_games = _safe(grp.get("g", pd.Series(0)).sum())
        return allstar_seasons * 1.2 + total_games * 0.002

    raw = players.groupby("player").apply(player_longevity)
    normed = _min_max_norm(raw, 0, max_pts)
    return normed


def compute_goat_scores(
    players: pd.DataFrame,
    awards: pd.DataFrame | None,
    weights: dict | None = None,
) -> pd.DataFrame:
    if weights is None:
        weights = DEFAULT_WEIGHTS

    total_weight = sum(weights.values())

    print("  Computing Peak Performance...")
    peak = compute_peak_score(players, weights["peak"])

    print("  Computing Sustained Excellence...")
    sustained = compute_sustained_score(players, weights["sustained"])

    print("  Computing Playoff Impact...")
    playoff = compute_playoff_score(players, awards, weights["playoff"])

    print("  Computing Individual Accolades...")
    accolades = compute_accolades_score(awards, players, weights["accolades"])

    print("  Computing Longevity...")
    longevity = compute_longevity_score(players, weights["longevity"])

    all_players = players["player"].unique()
    result = pd.DataFrame(index=all_players)
    result["peak_score"] = peak.reindex(all_players).fillna(0)
    result["sustained_score"] = sustained.reindex(all_players).fillna(0)
    result["playoff_score"] = playoff.reindex(all_players).fillna(0)
    result["accolades_score"] = accolades.reindex(all_players).fillna(0)
    result["longevity_score"] = longevity.reindex(all_players).fillna(0)
    result["goat_score"] = (
        result["peak_score"]
        + result["sustained_score"]
        + result["playoff_score"]
        + result["accolades_score"]
        + result["longevity_score"]
    ).round(2)

    result = result.sort_values("goat_score", ascending=False).reset_index()
    result.rename(columns={"index": "player"}, inplace=True)
    result["rank"] = range(1, len(result) + 1)

    # Aggiungi era e seasons dal players df
    player_meta = players.sort_values("season").groupby("player").agg(
        seasons_active=("season", "count"),
        first_season=("season", "min"),
        last_season=("season", "max"),
        era=("era", "first"),
    ).reset_index()
    result = result.merge(player_meta, on="player", how="left")

    return result


def run(weights: dict | None = None):
    PROCESSED.mkdir(parents=True, exist_ok=True)

    features_path = PROCESSED / "nba_features.parquet"
    if not features_path.exists():
        print("ERROR: nba_features.parquet non trovato.")
        return

    players = pd.read_parquet(features_path)
    awards = None
    awards_path = PROCESSED / "awards_master.parquet"
    if awards_path.exists():
        awards = pd.read_parquet(awards_path)

    print(f"Computing GOAT scores for {players['player'].nunique()} players...")
    scores = compute_goat_scores(players, awards, weights)

    out = PROCESSED / "goat_scores.parquet"
    scores.to_parquet(out, index=False)
    print(f"  Saved {out} ({len(scores)} players)")

    print("\nTop 10 GOAT scores:")
    cols = ["rank", "player", "goat_score", "peak_score", "playoff_score", "era"]
    print(scores.head(10)[cols].to_string(index=False))

    return scores


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sensitivity", action="store_true")
    parser.add_argument("--championship-weight", type=int, default=25)
    parser.add_argument("--peak-weight", type=int, default=25)
    args = parser.parse_args()

    if args.sensitivity:
        weights = {
            "peak": args.peak_weight,
            "sustained": 20,
            "playoff": args.championship_weight,
            "accolades": 15,
            "longevity": 100 - args.peak_weight - args.championship_weight - 20 - 15,
        }
        print(f"Sensitivity mode: weights = {weights}")
    else:
        weights = None

    run(weights)
