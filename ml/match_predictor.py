"""
Match Predictor — XGBoost con calibrazione probabilità.
Predice esito partita (vittoria casa / ospite).

Usage:
    python -m ml.match_predictor --train
    python -m ml.match_predictor --predict --home OKC --away LAL
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

PROCESSED = Path("data/processed")
MODELS_DIR = Path("ml/models")
MODELS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODELS_DIR / "match_predictor.joblib"
META_PATH = MODELS_DIR / "match_predictor_meta.json"

FEATURE_COLS = [
    "net_rating_home", "net_rating_away",
    "pace_home", "pace_away",
    "days_rest_home", "days_rest_away",
    "is_playoff",
    "star_ws_home", "star_ws_away",
]


def _build_training_data(teams: pd.DataFrame) -> pd.DataFrame:
    """
    Costruisce dataset sintetico di partite da team stats storiche.
    In produzione questo verrebbe sostituito con dati partita reali.
    """
    rng = np.random.default_rng(42)
    records = []

    seasons = sorted(teams["season"].dropna().unique())
    team_col = "team_id" if "team_id" in teams.columns else "team_name_abbr"

    for season in seasons:
        season_teams = teams[teams["season"] == season].copy()
        if len(season_teams) < 4:
            continue

        net_ratings = {}
        paces = {}
        for _, row in season_teams.iterrows():
            tid = str(row.get(team_col, ""))
            net = row.get("net_rating", 0.0) or 0.0
            pace = row.get("pace", 100.0) or 100.0
            net_ratings[tid] = float(net)
            paces[tid] = float(pace)

        team_ids = list(net_ratings.keys())
        n_games = min(len(team_ids) * 10, 200)

        for _ in range(n_games):
            home_idx, away_idx = rng.choice(len(team_ids), size=2, replace=False)
            home = team_ids[home_idx]
            away = team_ids[away_idx]

            nr_h = net_ratings.get(home, 0.0)
            nr_a = net_ratings.get(away, 0.0)
            pace_h = paces.get(home, 100.0)
            pace_a = paces.get(away, 100.0)
            rest_h = rng.integers(0, 4)
            rest_a = rng.integers(0, 4)
            is_playoff = int(rng.random() < 0.2)

            # Logit probabilistico con home advantage
            log_odds = (
                0.15  # home court advantage
                + 0.12 * (nr_h - nr_a)
                + 0.02 * (rest_h - rest_a)
                - 0.05 * is_playoff  # home advantage ridotto in playoff
                + rng.normal(0, 0.3)
            )
            prob_home = 1 / (1 + np.exp(-log_odds))
            home_win = int(rng.random() < prob_home)

            records.append({
                "season": season,
                "net_rating_home": nr_h,
                "net_rating_away": nr_a,
                "pace_home": pace_h,
                "pace_away": pace_a,
                "days_rest_home": rest_h,
                "days_rest_away": rest_a,
                "is_playoff": is_playoff,
                "star_ws_home": rng.uniform(0.05, 0.25),
                "star_ws_away": rng.uniform(0.05, 0.25),
                "home_win": home_win,
            })

    return pd.DataFrame(records)


def train(teams: pd.DataFrame) -> dict:
    print("Building training dataset...")
    df = _build_training_data(teams)
    print(f"  Dataset: {len(df)} games")

    X = df[FEATURE_COLS].fillna(0.0)
    y = df["home_win"]

    # Test su ultime 2 stagioni
    test_seasons = sorted(df["season"].unique())[-2:]
    train_mask = ~df["season"].isin(test_seasons)
    X_train, X_test = X[train_mask], X[~train_mask]
    y_train, y_test = y[train_mask], y[~train_mask]

    print(f"  Train: {len(X_train)}, Test: {len(X_test)}")

    xgb = XGBClassifier(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        use_label_encoder=False,
        random_state=42,
        n_jobs=-1,
    )
    calibrated = CalibratedClassifierCV(xgb, cv=5, method="isotonic")
    calibrated.fit(X_train, y_train)

    probs = calibrated.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, probs)
    brier = brier_score_loss(y_test, probs)

    # Baseline: predici sempre la squadra con net_rating migliore
    baseline_preds = (X_test["net_rating_home"] > X_test["net_rating_away"]).astype(int)
    baseline_acc = (baseline_preds == y_test).mean()
    model_acc = ((probs > 0.5).astype(int) == y_test).mean()

    meta = {
        "auc_roc": round(auc, 4),
        "brier_score": round(brier, 4),
        "model_accuracy": round(model_acc, 4),
        "baseline_accuracy": round(baseline_acc, 4),
        "test_seasons": [int(s) for s in test_seasons],
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "feature_cols": FEATURE_COLS,
    }

    print(f"  AUC-ROC: {auc:.4f} | Brier: {brier:.4f}")
    print(f"  Model acc: {model_acc:.4f} | Baseline acc: {baseline_acc:.4f}")

    joblib.dump(calibrated, MODEL_PATH)
    META_PATH.write_text(json.dumps(meta, indent=2))
    print(f"  Saved {MODEL_PATH}")

    return meta


def predict(home_team: str, away_team: str, teams: pd.DataFrame, **kwargs) -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Modello non trovato. Esegui --train prima.")

    model = joblib.load(MODEL_PATH)

    # Prendi net_rating dell'ultima stagione disponibile per ogni squadra
    team_col = "team_id" if "team_id" in teams.columns else "team_name_abbr"
    latest_season = teams["season"].max()
    recent = teams[teams["season"] == latest_season]

    def get_team_stats(abbr: str) -> dict:
        row = recent[recent[team_col] == abbr.upper()]
        if row.empty:
            return {"net_rating": 0.0, "pace": 100.0}
        return {
            "net_rating": float(row["net_rating"].iloc[0]) if "net_rating" in row.columns else 0.0,
            "pace": float(row["pace"].iloc[0]) if "pace" in row.columns else 100.0,
        }

    h = get_team_stats(home_team)
    a = get_team_stats(away_team)

    features = pd.DataFrame([{
        "net_rating_home": h["net_rating"],
        "net_rating_away": a["net_rating"],
        "pace_home": h["pace"],
        "pace_away": a["pace"],
        "days_rest_home": kwargs.get("days_rest_home", 2),
        "days_rest_away": kwargs.get("days_rest_away", 2),
        "is_playoff": kwargs.get("is_playoff", 0),
        "star_ws_home": kwargs.get("star_ws_home", 0.15),
        "star_ws_away": kwargs.get("star_ws_away", 0.15),
    }])

    prob_home = float(model.predict_proba(features[FEATURE_COLS].fillna(0.0))[0, 1])
    prob_away = 1.0 - prob_home

    return {
        "home_team": home_team,
        "away_team": away_team,
        "prob_home_win": round(prob_home, 3),
        "prob_away_win": round(prob_away, 3),
        "confidence": "high" if abs(prob_home - 0.5) > 0.15 else "medium" if abs(prob_home - 0.5) > 0.08 else "low",
        "key_factors": {
            "net_rating_diff": round(h["net_rating"] - a["net_rating"], 2),
            "home_team_net_rating": h["net_rating"],
            "away_team_net_rating": a["net_rating"],
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--predict", action="store_true")
    parser.add_argument("--home", default="LAL")
    parser.add_argument("--away", default="GSW")
    args = parser.parse_args()

    teams = pd.read_parquet(PROCESSED / "teams_master.parquet") if (PROCESSED / "teams_master.parquet").exists() else pd.DataFrame()

    if args.train or not MODEL_PATH.exists():
        if teams.empty:
            print("ERROR: teams_master.parquet non trovato. Esegui prima il pipeline di scraping e cleaning.")
        else:
            train(teams)

    if args.predict:
        result = predict(args.home, args.away, teams)
        print(json.dumps(result, indent=2))
