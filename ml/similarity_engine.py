"""
Player Similarity Engine — cosine distance su vettori era-adjusted.
Trova i giocatori più simili storicamente a qualsiasi giocatore NBA.
K-Means k=15 per archetipi (Player DNA).

Usage:
    python -m ml.similarity_engine --train
    python -m ml.similarity_engine --query "LeBron James"
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler

PROCESSED = Path("data/processed")
MODELS_DIR = Path("ml/models")
MODELS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODELS_DIR / "similarity_engine.joblib"

ARCHETYPES = {
    0: "Elite Scorer",
    1: "Playmaking PG",
    2: "Floor Spacer",
    3: "Interior Enforcer",
    4: "Two-Way Wing",
    5: "Stretch Big",
    6: "Defensive Anchor",
    7: "Volume Scorer",
    8: "Facilitating Big",
    9: "3-and-D Wing",
    10: "Combo Guard",
    11: "Physical Big",
    12: "Veteran Presence",
    13: "Athletic Wing",
    14: "Point Forward",
}

SIMILARITY_FEATURES = [
    "pts_per_g_zscore", "trb_per_g_zscore", "ast_per_g_zscore",
    "stl_per_g_zscore", "blk_per_g_zscore",
    "ts_pct_zscore", "bpm_zscore", "ws_per_48_zscore",
    "usg_pct_zscore",
    "fg3a_per_g_zscore",
]

FALLBACK_FEATURES = [
    "pts_per_g", "trb_per_g", "ast_per_g", "stl_per_g", "blk_per_g",
    "ts_pct", "bpm", "ws_per_48", "usg_pct", "fg3a_per_g",
]


def _get_feature_cols(df: pd.DataFrame) -> list[str]:
    available = [c for c in SIMILARITY_FEATURES if c in df.columns]
    if len(available) >= 5:
        return available
    return [c for c in FALLBACK_FEATURES if c in df.columns]


def _get_peak_seasons(df: pd.DataFrame) -> pd.DataFrame:
    """Prendi la stagione peak (massimo impact_score) per ogni giocatore."""
    if "impact_score" in df.columns:
        idx = df.groupby("player")["impact_score"].idxmax()
    elif "ws_per_48" in df.columns:
        idx = df.groupby("player")["ws_per_48"].idxmax()
    else:
        idx = df.groupby("player").apply(lambda g: g.index[-1])
    return df.loc[idx].reset_index(drop=True)


def train(features: pd.DataFrame) -> dict:
    print("Building similarity engine...")
    peak = _get_peak_seasons(features)
    feat_cols = _get_feature_cols(peak)
    print(f"  Using {len(feat_cols)} features: {feat_cols}")

    X = peak[feat_cols].fillna(0.0).values

    # Normalizza
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # K-Means archetipi
    k = min(15, len(peak) // 5)
    kmeans = KMeans(n_clusters=k, random_state=42, n_init=20)
    archetypes = kmeans.fit_predict(X_scaled)
    peak["archetype_id"] = archetypes
    peak["archetype"] = [ARCHETYPES.get(int(a), f"Type {a}") for a in archetypes]

    # Salva matrice similarity pre-calcolata
    sim_matrix = cosine_similarity(X_scaled)

    payload = {
        "players": peak["player"].tolist(),
        "player_ids": peak.get("nba_player_id", pd.Series([None]*len(peak))).tolist(),
        "seasons": peak["season"].tolist() if "season" in peak.columns else [],
        "archetypes": peak["archetype"].tolist(),
        "archetype_ids": peak["archetype_id"].tolist(),
        "feature_cols": feat_cols,
        "X_scaled": X_scaled,
        "sim_matrix": sim_matrix,
        "scaler": scaler,
        "kmeans": kmeans,
        "peak_df": peak,
    }

    joblib.dump(payload, MODEL_PATH)
    print(f"  Saved {MODEL_PATH} ({len(peak)} players)")

    # Archetype summary
    archetype_summary = {}
    for arch_id in range(k):
        mask = peak["archetype_id"] == arch_id
        arch_players = peak[mask].nlargest(10, "impact_score" if "impact_score" in peak.columns else feat_cols[0])
        archetype_summary[ARCHETYPES.get(arch_id, f"Type {arch_id}")] = arch_players["player"].tolist()

    return {"n_players": len(peak), "k": k, "features": feat_cols, "archetypes": archetype_summary}


def find_similar(player_name: str, n: int = 10) -> list[dict]:
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Modello non trovato. Esegui --train prima.")

    payload = joblib.load(MODEL_PATH)
    players = payload["players"]
    sim_matrix = payload["sim_matrix"]
    archetypes = payload["archetypes"]
    peak_df: pd.DataFrame = payload["peak_df"]

    # Trova il giocatore
    from rapidfuzz import fuzz, process
    result = process.extractOne(player_name, players, scorer=fuzz.token_sort_ratio)
    if not result or result[1] < 70:
        raise ValueError(f"Giocatore '{player_name}' non trovato")

    player_idx = players.index(result[0])
    sim_scores = sim_matrix[player_idx]

    # Top N escluso se stesso
    sorted_indices = np.argsort(sim_scores)[::-1]
    similar = []
    for idx in sorted_indices:
        if idx == player_idx:
            continue
        p = players[idx]
        row = peak_df.iloc[idx]
        similar.append({
            "player": p,
            "similarity_score": round(float(sim_scores[idx]), 3),
            "archetype": archetypes[idx],
            "season": int(row.get("season", 0)) if pd.notna(row.get("season")) else None,
            "impact_score": round(float(row.get("impact_score", 0)), 2),
        })
        if len(similar) >= n:
            break

    return similar


def get_player_dna(player_name: str) -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Modello non trovato.")

    payload = joblib.load(MODEL_PATH)
    players = payload["players"]
    peak_df: pd.DataFrame = payload["peak_df"]
    feat_cols = payload["feature_cols"]

    from rapidfuzz import fuzz, process
    result = process.extractOne(player_name, players, scorer=fuzz.token_sort_ratio)
    if not result or result[1] < 70:
        raise ValueError(f"Giocatore '{player_name}' non trovato")

    idx = players.index(result[0])
    row = peak_df.iloc[idx]

    return {
        "player": result[0],
        "archetype": payload["archetypes"][idx],
        "peak_season": int(row.get("season", 0)) if pd.notna(row.get("season")) else None,
        "stats": {col: round(float(row.get(col, 0)), 3) for col in feat_cols if col in row.index},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--query", type=str, default=None)
    parser.add_argument("--n", type=int, default=10)
    args = parser.parse_args()

    features_path = PROCESSED / "nba_features.parquet"
    if not features_path.exists():
        print("ERROR: nba_features.parquet non trovato.")
    else:
        features = pd.read_parquet(features_path)

        if args.train or not MODEL_PATH.exists():
            meta = train(features)
            print(json.dumps({k: v for k, v in meta.items() if k != "archetypes"}, indent=2))

        if args.query:
            similar = find_similar(args.query, args.n)
            print(f"\nTop {args.n} simili a '{args.query}':")
            for s in similar:
                print(f"  {s['player']} ({s['season']}): {s['similarity_score']:.3f} — {s['archetype']}")
