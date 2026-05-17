"""
Contract Value Analyzer — XGBoost regressor.
Stima il 'giusto salario' per ogni giocatore NBA e lo confronta con quello reale.

Output: STEAL / FAIR / OVERPAID per ogni giocatore attivo.

Usage:
    python -m ml.contract_analyzer --train
    python -m ml.contract_analyzer --analyze
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import cross_val_score
from xgboost import XGBRegressor

PROCESSED = Path("data/processed")
MODELS_DIR = Path("ml/models")
MODELS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODELS_DIR / "contract_analyzer.joblib"
META_PATH = MODELS_DIR / "contract_analyzer_meta.json"

FEATURE_COLS = [
    "impact_score", "ws", "bpm", "vorp",
    "ws_per_48", "ts_pct", "usg_pct",
    "age", "season",
    "peak_season_score", "prime_years", "longevity_score",
]

CAP_THRESHOLDS = {"STEAL": -5.0, "FAIR": 5.0}  # $ milioni


def _safe_float(val, default=0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _prepare_features(df: pd.DataFrame, feature_cols: list[str]) -> pd.DataFrame:
    result = pd.DataFrame(index=df.index)
    for col in feature_cols:
        if col in df.columns:
            result[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        else:
            result[col] = 0.0
    return result


def train(features: pd.DataFrame) -> dict:
    print("Building contract training dataset...")

    df = features.copy()

    # Target: log(cap_pct) dove cap_pct è disponibile
    df = df[df["cap_pct"].notna() & (df["cap_pct"] > 0)]

    if len(df) < 50:
        print(f"  WARNING: solo {len(df)} righe con contratto — il modello sarà poco accurato")

    df["log_cap_pct"] = np.log(df["cap_pct"].clip(lower=0.1))

    X = _prepare_features(df, FEATURE_COLS)
    y = df["log_cap_pct"]

    # Split: training 2000-2022, test 2023+
    if "season" in df.columns:
        train_mask = pd.to_numeric(df["season"], errors="coerce") <= 2022
        X_train, X_test = X[train_mask], X[~train_mask]
        y_train, y_test = y[train_mask], y[~train_mask]
    else:
        from sklearn.model_selection import train_test_split
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    if len(X_test) == 0:
        X_test, y_test = X_train.iloc[:10], y_train.iloc[:10]

    print(f"  Train: {len(X_train)}, Test: {len(X_test)}")

    model = XGBRegressor(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=False)

    preds = model.predict(X_test)
    r2 = r2_score(y_test, preds)
    mae = mean_absolute_error(y_test, preds)

    print(f"  R²: {r2:.4f} | MAE (log_cap_pct): {mae:.4f}")

    meta = {
        "r2": round(r2, 4),
        "mae_log_cap_pct": round(mae, 4),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "feature_cols": FEATURE_COLS,
    }

    joblib.dump(model, MODEL_PATH)
    META_PATH.write_text(json.dumps(meta, indent=2))
    print(f"  Saved {MODEL_PATH}")

    return meta


def analyze(features: pd.DataFrame, current_cap: float = 140_588_000) -> pd.DataFrame:
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Modello non trovato. Esegui --train prima.")

    model = joblib.load(MODEL_PATH)
    df = features.copy()

    X = _prepare_features(df, FEATURE_COLS)
    log_cap_pct_pred = model.predict(X)
    cap_pct_pred = np.exp(log_cap_pct_pred)

    df["estimated_cap_pct"] = cap_pct_pred.round(2)
    df["estimated_salary_m"] = (cap_pct_pred / 100 * current_cap / 1_000_000).round(2)

    if "salary_2024_25_num" in df.columns:
        df["real_salary_m"] = (df["salary_2024_25_num"].fillna(0) / 1_000_000).round(2)
        df["contract_surplus_m"] = (df["estimated_salary_m"] - df["real_salary_m"]).round(2)

        def value_tag(surplus: float) -> str:
            if surplus > CAP_THRESHOLDS["FAIR"]:
                return "STEAL"
            elif surplus < CAP_THRESHOLDS["STEAL"]:
                return "OVERPAID"
            return "FAIR"

        df["value_tag"] = df["contract_surplus_m"].apply(value_tag)
    else:
        df["real_salary_m"] = np.nan
        df["contract_surplus_m"] = np.nan
        df["value_tag"] = "UNKNOWN"

    return df


def top_values(analyzed: pd.DataFrame, n: int = 20) -> dict:
    mask = analyzed["contract_surplus_m"].notna()
    valid = analyzed[mask].copy()

    latest = valid.sort_values("season", ascending=False).drop_duplicates("player")

    steals = latest.nlargest(n, "contract_surplus_m")[
        ["player", "real_salary_m", "estimated_salary_m", "contract_surplus_m", "value_tag", "impact_score"]
    ].to_dict(orient="records")

    overpaid = latest.nsmallest(n, "contract_surplus_m")[
        ["player", "real_salary_m", "estimated_salary_m", "contract_surplus_m", "value_tag", "impact_score"]
    ].to_dict(orient="records")

    return {"steals": steals, "overpaid": overpaid}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--analyze", action="store_true")
    args = parser.parse_args()

    features_path = PROCESSED / "nba_features.parquet"
    if not features_path.exists():
        print("ERROR: nba_features.parquet non trovato. Esegui ml/features.py prima.")
    else:
        features = pd.read_parquet(features_path)

        if args.train or not MODEL_PATH.exists():
            train(features)

        if args.analyze:
            result = analyze(features)
            top = top_values(result)
            print("\nTop 5 STEAL:")
            for p in top["steals"][:5]:
                print(f"  {p['player']}: +${p['contract_surplus_m']}M")
            print("\nTop 5 OVERPAID:")
            for p in top["overpaid"][:5]:
                print(f"  {p['player']}: ${p['contract_surplus_m']}M")
