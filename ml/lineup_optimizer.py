"""
Lineup Optimizer — greedy + simulated annealing.
Trova il miglior quintetto teorico nella storia NBA.

Output: data/processed/best_lineups.json

Usage:
    python -m ml.lineup_optimizer
    python -m ml.lineup_optimizer --era "Modern era" --locked "LeBron James"
"""
import argparse
import json
import math
import random
from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED = Path("data/processed")

POSITIONS = ["PG", "SG", "SF", "PF", "C"]

POSITION_OVERLAP_PENALTY = {
    ("PG", "PG"): -2.0, ("C", "C"): -2.5, ("PF", "PF"): -1.5,
    ("SG", "SG"): -1.0, ("SF", "SF"): -1.0,
}

COMPLEMENTARITY_BONUS = {
    ("PG", "C"): 0.5, ("PG", "PF"): 0.3,
    ("SG", "PF"): 0.3, ("SG", "C"): 0.2,
    ("SF", "C"): 0.3, ("SF", "PG"): 0.2,
}

DECADES = {
    "1950s": (1946, 1959),
    "1960s": (1960, 1969),
    "1970s": (1970, 1979),
    "1980s": (1980, 1989),
    "1990s": (1990, 1999),
    "2000s": (2000, 2009),
    "2010s": (2010, 2019),
    "2020s": (2020, 2030),
}


def _get_peak_players(players: pd.DataFrame, era: str | None = None) -> pd.DataFrame:
    df = players.copy()
    if era:
        df = df[df["era"] == era]

    # Peak: stagione con massimo impact_score
    if "impact_score" in df.columns:
        idx = df.groupby("player")["impact_score"].idxmax()
    else:
        idx = df.groupby("player")["season"].idxmax()

    return df.loc[idx].reset_index(drop=True)


def _estimate_net_rating(lineup: list[pd.Series]) -> float:
    """Stima net_rating di un quintetto."""
    vorp_sum = sum(_safe_float(p.get("vorp", 0)) for p in lineup)
    impact_sum = sum(_safe_float(p.get("impact_score", 0)) for p in lineup)
    ws_sum = sum(_safe_float(p.get("ws_per_48", 0)) for p in lineup)

    # Base da VORP + impact
    base = vorp_sum * 0.5 + impact_sum * 0.3 + ws_sum * 10

    # Penalità sovrapposizione ruoli
    positions = [str(p.get("pos", "")) for p in lineup]
    penalty = 0.0
    for i in range(len(positions)):
        for j in range(i + 1, len(positions)):
            key = (positions[i], positions[j])
            penalty += POSITION_OVERLAP_PENALTY.get(key, POSITION_OVERLAP_PENALTY.get((key[1], key[0]), 0.0))

    # Bonus complementarità
    bonus = 0.0
    for i in range(len(positions)):
        for j in range(i + 1, len(positions)):
            key = (positions[i], positions[j])
            bonus += COMPLEMENTARITY_BONUS.get(key, COMPLEMENTARITY_BONUS.get((key[1], key[0]), 0.0))

    # Spacing bonus: % tiri da 3
    if "fg3a_per_g" in lineup[0].index and "fga_per_g" in lineup[0].index:
        total_fga = sum(_safe_float(p.get("fga_per_g", 1)) for p in lineup)
        total_fg3a = sum(_safe_float(p.get("fg3a_per_g", 0)) for p in lineup)
        three_rate = total_fg3a / max(total_fga, 1)
        spacing_bonus = max(0, (three_rate - 0.25) * 5)
    else:
        spacing_bonus = 0.0

    return round(base + penalty + bonus + spacing_bonus, 3)


def _safe_float(val, default=0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _greedy_lineup(candidates: pd.DataFrame) -> list[int]:
    """Greedy: prendi il miglior giocatore disponibile per ogni posizione."""
    selected = []
    used = set()
    impact_col = "impact_score" if "impact_score" in candidates.columns else candidates.columns[0]

    sorted_players = candidates.sort_values(impact_col, ascending=False)
    for _, row in sorted_players.iterrows():
        if len(selected) >= 5:
            break
        if row.name not in used:
            selected.append(row.name)
            used.add(row.name)

    while len(selected) < 5 and len(selected) < len(candidates):
        for idx in sorted_players.index:
            if idx not in used:
                selected.append(idx)
                used.add(idx)
                break

    return selected[:5]


def simulated_annealing(
    candidates: pd.DataFrame,
    locked_players: list[str] | None = None,
    n_restarts: int = 100,
) -> tuple[list[int], float]:
    """Ottimizza lineup con simulated annealing."""
    all_idx = candidates.index.tolist()
    locked_idx = []
    if locked_players:
        for name in locked_players:
            matches = candidates[candidates["player"].str.contains(name, case=False, na=False)]
            if not matches.empty:
                locked_idx.append(matches.index[0])

    free_pool = [i for i in all_idx if i not in locked_idx]
    n_free = 5 - len(locked_idx)

    best_lineup = None
    best_score = -np.inf

    for restart in range(n_restarts):
        if len(free_pool) < n_free:
            current = locked_idx + free_pool
        else:
            current = locked_idx + random.sample(free_pool, n_free)

        rows = [candidates.loc[i] for i in current]
        score = _estimate_net_rating(rows)

        T = 2.0
        for step in range(200):
            T *= 0.97
            if n_free == 0:
                break

            swap_pos = random.randint(len(locked_idx), len(current) - 1)
            new_player = random.choice([i for i in free_pool if i not in current])

            new_lineup = current.copy()
            new_lineup[swap_pos] = new_player

            new_rows = [candidates.loc[i] for i in new_lineup]
            new_score = _estimate_net_rating(new_rows)

            delta = new_score - score
            if delta > 0 or random.random() < math.exp(delta / max(T, 1e-10)):
                current = new_lineup
                score = new_score

        if score > best_score:
            best_score = score
            best_lineup = current

    return best_lineup or all_idx[:5], best_score


def run(
    era: str | None = None,
    locked_players: list[str] | None = None,
    n_restarts: int = 100,
) -> dict:
    features_path = PROCESSED / "nba_features.parquet"
    if not features_path.exists():
        print("ERROR: nba_features.parquet non trovato.")
        return {}

    players = pd.read_parquet(features_path)
    print(f"Loaded {len(players)} player-seasons")

    peak_players = _get_peak_players(players, era)
    print(f"  Peak players (era={era or 'all'}): {len(peak_players)}")

    if len(peak_players) < 5:
        print("  ERROR: non abbastanza giocatori per formare un quintetto")
        return {}

    # All-time top 10 lineups
    print("Optimizing all-time best lineups...")
    top_lineups = []
    used_players: set[str] = set()

    for rank in range(10):
        available = peak_players[~peak_players["player"].isin(used_players)].copy()
        if len(available) < 5:
            break

        best_idx, best_score = simulated_annealing(available, locked_players, n_restarts)
        lineup_players = [available.loc[i] for i in best_idx]

        lineup_names = [str(p.get("player", "?")) for p in lineup_players]
        lineup_dict = {
            "rank": rank + 1,
            "estimated_net_rating": best_score,
            "players": [
                {
                    "player": str(p.get("player", "?")),
                    "position": str(p.get("pos", "?")),
                    "peak_season": int(p.get("season", 0)) if pd.notna(p.get("season")) else None,
                    "era": str(p.get("era", "?")),
                    "impact_score": round(_safe_float(p.get("impact_score", 0)), 2),
                    "vorp": round(_safe_float(p.get("vorp", 0)), 2),
                }
                for p in lineup_players
            ],
        }
        top_lineups.append(lineup_dict)
        for name in lineup_names:
            used_players.add(name)

    # Best lineups per decennio
    decade_lineups = {}
    for decade_name, (start, end) in DECADES.items():
        decade_players = peak_players[
            peak_players["season"].between(start, end)
        ].copy()
        if len(decade_players) < 5:
            continue
        best_idx, best_score = simulated_annealing(decade_players, None, min(n_restarts, 30))
        lineup_players = [decade_players.loc[i] for i in best_idx]
        decade_lineups[decade_name] = {
            "estimated_net_rating": best_score,
            "players": [
                {
                    "player": str(p.get("player", "?")),
                    "peak_season": int(p.get("season", 0)) if pd.notna(p.get("season")) else None,
                    "impact_score": round(_safe_float(p.get("impact_score", 0)), 2),
                }
                for p in lineup_players
            ],
        }

    # Modern (post-2010)
    modern_players = peak_players[peak_players["season"] >= 2010].copy()
    modern_best_idx, modern_score = simulated_annealing(modern_players, None, min(n_restarts, 50)) if len(modern_players) >= 5 else ([], 0)
    modern_lineup = [modern_players.loc[i] for i in modern_best_idx] if modern_best_idx else []

    result = {
        "all_time_top10": top_lineups,
        "decade_best": decade_lineups,
        "modern_best": {
            "estimated_net_rating": modern_score,
            "players": [
                {
                    "player": str(p.get("player", "?")),
                    "peak_season": int(p.get("season", 0)) if pd.notna(p.get("season")) else None,
                    "impact_score": round(_safe_float(p.get("impact_score", 0)), 2),
                }
                for p in modern_lineup
            ],
        },
    }

    out = PROCESSED / "best_lineups.json"
    out.write_text(json.dumps(result, indent=2, default=str))
    print(f"  Saved {out}")

    if top_lineups:
        print(f"\nBest all-time lineup (net_rating: {top_lineups[0]['estimated_net_rating']:.2f}):")
        for p in top_lineups[0]["players"]:
            print(f"  {p['player']} ({p.get('position', '?')}) — {p['peak_season']} — impact: {p['impact_score']}")

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--era", type=str, default=None)
    parser.add_argument("--locked", type=str, nargs="*", default=None)
    parser.add_argument("--restarts", type=int, default=100)
    args = parser.parse_args()

    run(era=args.era, locked_players=args.locked, n_restarts=args.restarts)
