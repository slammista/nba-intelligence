"""
NBA Intelligence — FastAPI backend.
Carica i dati processati in memoria all'avvio via lifespan.
"""
from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from api.schemas import (
    GOATRankEntry,
    LineupResult,
    MatchPredictRequest,
    MatchPredictResponse,
    PlayerProfile,
    PlayerSummary,
    TeamSummary,
)

PROCESSED = Path("data/processed")

# Stato globale caricato all'avvio
_state: dict[str, Any] = {}


def _load_parquet(name: str) -> pd.DataFrame | None:
    path = PROCESSED / f"{name}.parquet"
    if not path.exists():
        return None
    return pd.read_parquet(path)


def _load_json(name: str) -> Any:
    path = PROCESSED / f"{name}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def _safe_val(val) -> Any:
    if val is None:
        return None
    if isinstance(val, float) and np.isnan(val):
        return None
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    return val


def _row_to_dict(row: pd.Series) -> dict[str, Any]:
    return {k: _safe_val(v) for k, v in row.items()}


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Loading NBA data into memory...")

    _state["features"] = _load_parquet("nba_features")
    _state["teams"] = _load_parquet("teams_master")
    _state["awards"] = _load_parquet("awards_master")
    _state["goat_scores"] = _load_parquet("goat_scores")
    _state["contracts"] = _load_parquet("contracts_master")
    _state["lineups"] = _load_json("best_lineups")

    for key, val in _state.items():
        if isinstance(val, pd.DataFrame):
            print(f"  {key}: {len(val)} rows")
        elif val is not None:
            print(f"  {key}: loaded")
        else:
            print(f"  {key}: NOT FOUND (run scraper + ML pipeline first)")

    yield
    _state.clear()


app = FastAPI(
    title="NBA Intelligence API",
    description="Piattaforma analitica NBA dal 1946 a oggi",
    version="1.0.0",
    lifespan=lifespan,
)

ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "https://nba-intelligence.vercel.app,http://localhost:3000",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def _get_features() -> pd.DataFrame:
    df = _state.get("features")
    if df is None:
        raise HTTPException(503, "Data not loaded — run the ML pipeline first")
    return df


def _get_teams() -> pd.DataFrame:
    df = _state.get("teams")
    if df is None:
        raise HTTPException(503, "Team data not loaded")
    return df


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {
        "status": "ok",
        "data_loaded": {k: (v is not None) for k, v in _state.items()},
    }


# ---------------------------------------------------------------------------
# Players
# ---------------------------------------------------------------------------

@app.get("/api/players", response_model=list[PlayerSummary])
def list_players(
    season: Optional[int] = None,
    team: Optional[str] = None,
    position: Optional[str] = None,
    era: Optional[str] = None,
    sort_by: str = "impact_score",
    limit: int = Query(50, le=500),
    offset: int = 0,
):
    df = _get_features()

    # Filtri
    if season:
        df = df[df["season"] == season]
    if team:
        col = "team_id" if "team_id" in df.columns else "team_id_adv"
        if col in df.columns:
            df = df[df[col].str.upper() == team.upper()]
    if position:
        if "pos" in df.columns:
            df = df[df["pos"].str.contains(position, case=False, na=False)]
    if era:
        if "era" in df.columns:
            df = df[df["era"] == era]

    # Sort
    sort_col = sort_by if sort_by in df.columns else "impact_score"
    if sort_col in df.columns:
        df = df.sort_values(sort_col, ascending=False)

    df = df.iloc[offset: offset + limit]

    result = []
    for _, row in df.iterrows():
        result.append(PlayerSummary(
            player=str(row.get("player", "")),
            nba_player_id=_safe_val(row.get("nba_player_id")),
            season=_safe_val(row.get("season")),
            team=_safe_val(row.get("team_id")),
            pos=_safe_val(row.get("pos")),
            era=_safe_val(row.get("era")),
            pts_per_g=_safe_val(row.get("pts_per_g")),
            trb_per_g=_safe_val(row.get("trb_per_g")),
            ast_per_g=_safe_val(row.get("ast_per_g")),
            bpm=_safe_val(row.get("bpm")),
            ws_per_48=_safe_val(row.get("ws_per_48")),
            impact_score=_safe_val(row.get("impact_score")),
        ))
    return result


@app.get("/api/players/contract-value")
def contract_value(n: int = Query(20, le=50)):
    df = _get_features()
    if "contract_surplus_m" not in df.columns:
        raise HTTPException(404, "Contract data not available")

    latest = df.sort_values("season", ascending=False).drop_duplicates("player")
    valid = latest[latest["contract_surplus_m"].notna()]

    steals = valid.nlargest(n, "contract_surplus_m")[
        ["player", "impact_score", "real_salary_m", "estimated_salary_m", "contract_surplus_m", "value_tag"]
    ].apply(lambda row: _row_to_dict(row), axis=1).tolist()

    overpaid = valid.nsmallest(n, "contract_surplus_m")[
        ["player", "impact_score", "real_salary_m", "estimated_salary_m", "contract_surplus_m", "value_tag"]
    ].apply(lambda row: _row_to_dict(row), axis=1).tolist()

    return {"steals": steals, "overpaid": overpaid}


@app.get("/api/players/{player_id}")
def player_profile(player_id: str):
    df = _get_features()
    goat_df = _state.get("goat_scores")
    awards_df = _state.get("awards")

    # Cerca per nome o nba_player_id
    try:
        pid = int(player_id)
        mask = df["nba_player_id"] == pid if "nba_player_id" in df.columns else pd.Series(False, index=df.index)
    except ValueError:
        name = player_id.replace("-", " ").title()
        mask = df["player"].str.contains(name, case=False, na=False)

    player_rows = df[mask]
    if player_rows.empty:
        raise HTTPException(404, f"Player '{player_id}' not found")

    player_name = player_rows["player"].iloc[0]
    seasons = player_rows.sort_values("season").apply(_row_to_dict, axis=1).tolist()

    # GOAT
    goat_rank, goat_score, goat_breakdown = None, None, None
    if goat_df is not None and "player" in goat_df.columns:
        goat_row = goat_df[goat_df["player"] == player_name]
        if not goat_row.empty:
            r = goat_row.iloc[0]
            goat_rank = _safe_val(r.get("rank"))
            goat_score = _safe_val(r.get("goat_score"))
            goat_breakdown = {
                "peak": _safe_val(r.get("peak_score")),
                "sustained": _safe_val(r.get("sustained_score")),
                "playoff": _safe_val(r.get("playoff_score")),
                "accolades": _safe_val(r.get("accolades_score")),
                "longevity": _safe_val(r.get("longevity_score")),
            }

    # Awards
    awards_list = []
    if awards_df is not None and "player" in awards_df.columns:
        player_awards = awards_df[awards_df["player"].str.contains(player_name, case=False, na=False)]
        awards_list = player_awards.apply(_row_to_dict, axis=1).tolist()

    return PlayerProfile(
        player=player_name,
        nba_player_id=_safe_val(player_rows["nba_player_id"].iloc[0]) if "nba_player_id" in player_rows.columns else None,
        seasons=seasons,
        goat_rank=goat_rank,
        goat_score=goat_score,
        goat_breakdown=goat_breakdown,
        awards=awards_list,
    )


@app.get("/api/players/{player_id}/seasons")
def player_seasons(player_id: str):
    profile = player_profile(player_id)
    return profile.seasons


@app.get("/api/players/{player_id}/shot-chart")
def player_shot_chart(player_id: str, season: str = "2024-25"):
    season_slug = season.replace("-", "_")

    # Cerca per nba_player_id
    shot_path = Path(f"data/processed/shot_charts/{player_id}_{season_slug}.json")
    if not shot_path.exists():
        # Prova a trovare l'ID corretto
        df = _get_features()
        try:
            pid = int(player_id)
        except ValueError:
            name = player_id.replace("-", " ").title()
            row = df[df["player"].str.contains(name, case=False, na=False)]
            if row.empty:
                raise HTTPException(404, "Player not found")
            pid = _safe_val(row["nba_player_id"].iloc[0]) if "nba_player_id" in row.columns else None
            if pid is None:
                raise HTTPException(404, "Shot chart data not available (missing NBA player ID)")
        shot_path = Path(f"data/processed/shot_charts/{pid}_{season_slug}.json")

    if not shot_path.exists():
        raise HTTPException(
            404,
            "Shot chart data not found — run scraper/shot_chart_fetcher.py first. "
            "Note: data available from 1996-97 season only."
        )

    return json.loads(shot_path.read_text())


@app.get("/api/players/{player_id}/similar")
def player_similar(player_id: str, n: int = Query(10, le=20)):
    try:
        from ml.similarity_engine import find_similar
    except ImportError:
        raise HTTPException(503, "Similarity engine not available on this deployment — run ml pipeline locally first")

    df = _get_features()
    try:
        pid = int(player_id)
        row = df[df["nba_player_id"] == pid]
        player_name = row["player"].iloc[0] if not row.empty else player_id
    except ValueError:
        player_name = player_id.replace("-", " ").title()

    try:
        return find_similar(player_name, n)
    except (FileNotFoundError, ValueError) as e:
        raise HTTPException(404, str(e))


# ---------------------------------------------------------------------------
# Teams
# ---------------------------------------------------------------------------

@app.get("/api/teams")
def list_teams():
    teams = _get_teams()
    latest_season = teams["season"].max() if "season" in teams.columns else None

    if latest_season:
        current = teams[teams["season"] == latest_season]
    else:
        current = teams

    from api.routes.teams import TEAM_COLORS
    result = []
    team_col = "team_id" if "team_id" in current.columns else current.columns[0]

    for _, row in current.iterrows():
        tid = str(row.get(team_col, ""))
        result.append({
            "team_id": tid,
            "team_name": _safe_val(row.get("team_name_abbr") or row.get("team_name")),
            "season": _safe_val(row.get("season")),
            "net_rating": _safe_val(row.get("net_rating")),
            "pace": _safe_val(row.get("pace")),
            "colors": TEAM_COLORS.get(tid.upper(), {}),
        })
    return result


@app.get("/api/teams/{team_slug}")
def team_detail(team_slug: str):
    teams = _get_teams()
    features = _get_features()
    team_col = "team_id" if "team_id" in teams.columns else teams.columns[0]

    team_rows = teams[teams[team_col].str.upper() == team_slug.upper()]
    if team_rows.empty:
        raise HTTPException(404, f"Team '{team_slug}' not found")

    seasons_data = team_rows.sort_values("season").apply(_row_to_dict, axis=1).tolist()
    latest_season = team_rows["season"].max()

    # Roster corrente
    roster = []
    if "team_id" in features.columns:
        roster_rows = features[
            (features["team_id"].str.upper() == team_slug.upper()) &
            (features["season"] == latest_season)
        ]
        roster = roster_rows.sort_values("impact_score", ascending=False).apply(_row_to_dict, axis=1).tolist()

    return {
        "team_id": team_slug.upper(),
        "seasons": seasons_data,
        "current_roster": roster,
        "latest_season": int(latest_season) if pd.notna(latest_season) else None,
    }


@app.get("/api/teams/{team_slug}/lineups")
def team_lineups(team_slug: str):
    lineups_data = _state.get("lineups")
    if not lineups_data:
        raise HTTPException(404, "Lineup data not available")

    all_lineups = lineups_data.get("all_time_top10", [])
    team_lineups_list = [
        lineup for lineup in all_lineups
        if any(team_slug.upper() in str(p) for p in lineup.get("players", []))
    ]
    return team_lineups_list or all_lineups[:3]


# ---------------------------------------------------------------------------
# Seasons
# ---------------------------------------------------------------------------

@app.get("/api/seasons")
def list_seasons():
    teams = _get_teams()
    seasons = sorted(teams["season"].dropna().unique().tolist(), reverse=True)
    return [{"season": int(s)} for s in seasons]


@app.get("/api/seasons/{year}")
def season_detail(year: int):
    features = _get_features()
    teams = _get_teams()

    season_players = features[features["season"] == year] if "season" in features.columns else pd.DataFrame()
    season_teams = teams[teams["season"] == year] if "season" in teams.columns else pd.DataFrame()

    top_players = season_players.nlargest(10, "impact_score") if not season_players.empty and "impact_score" in season_players.columns else season_players.head(10)

    from ml.features import assign_era
    era = assign_era(year)

    return {
        "season": year,
        "era": era,
        "n_players": int(len(season_players["player"].unique())) if "player" in season_players.columns else 0,
        "n_teams": int(len(season_teams)),
        "top_players": top_players.apply(_row_to_dict, axis=1).tolist(),
        "league_avg_pace": _safe_val(season_teams["pace"].mean()) if "pace" in season_teams.columns else None,
        "league_avg_net_rating": _safe_val(season_teams["net_rating"].mean()) if "net_rating" in season_teams.columns else None,
    }


# ---------------------------------------------------------------------------
# GOAT
# ---------------------------------------------------------------------------

@app.get("/api/goat/rankings", response_model=list[GOATRankEntry])
def goat_rankings(limit: int = Query(50, le=200)):
    goat_df = _state.get("goat_scores")
    if goat_df is None:
        raise HTTPException(503, "GOAT scores not computed — run ml/goat_scorer.py")

    top = goat_df.head(limit)
    result = []
    for _, row in top.iterrows():
        result.append(GOATRankEntry(
            rank=int(row.get("rank", 0)),
            player=str(row.get("player", "")),
            goat_score=_safe_val(row.get("goat_score")) or 0.0,
            peak_score=_safe_val(row.get("peak_score")) or 0.0,
            sustained_score=_safe_val(row.get("sustained_score")) or 0.0,
            playoff_score=_safe_val(row.get("playoff_score")) or 0.0,
            accolades_score=_safe_val(row.get("accolades_score")) or 0.0,
            longevity_score=_safe_val(row.get("longevity_score")) or 0.0,
            era=_safe_val(row.get("era")),
            seasons_active=_safe_val(row.get("seasons_active")),
        ))
    return result


@app.get("/api/goat/compare")
def goat_compare(players: str = Query(..., description="Comma-separated player names or IDs")):
    goat_df = _state.get("goat_scores")
    if goat_df is None:
        raise HTTPException(503, "GOAT scores not computed")

    player_list = [p.strip() for p in players.split(",")]
    result = []

    for name in player_list:
        row = goat_df[goat_df["player"].str.contains(name, case=False, na=False)]
        if row.empty:
            continue
        r = row.iloc[0]
        result.append({
            "player": str(r.get("player")),
            "rank": _safe_val(r.get("rank")),
            "radar": {
                "peak": _safe_val(r.get("peak_score")) or 0.0,
                "sustained": _safe_val(r.get("sustained_score")) or 0.0,
                "playoff": _safe_val(r.get("playoff_score")) or 0.0,
                "accolades": _safe_val(r.get("accolades_score")) or 0.0,
                "longevity": _safe_val(r.get("longevity_score")) or 0.0,
            },
            "goat_score": _safe_val(r.get("goat_score")),
        })

    return result


@app.get("/api/goat/sensitivity")
def goat_sensitivity(
    peak_weight: int = 25,
    sustained_weight: int = 20,
    playoff_weight: int = 25,
    accolades_weight: int = 15,
    longevity_weight: int = 15,
    limit: int = 20,
):
    features = _get_features()
    awards_df = _state.get("awards")

    try:
        from ml.goat_scorer import compute_goat_scores
    except ImportError:
        raise HTTPException(503, "GOAT scorer not available — run ml pipeline locally first")
    weights = {
        "peak": peak_weight,
        "sustained": sustained_weight,
        "playoff": playoff_weight,
        "accolades": accolades_weight,
        "longevity": longevity_weight,
    }
    scores = compute_goat_scores(features, awards_df, weights)
    top = scores.head(limit)

    return [{"rank": i + 1, "player": str(r["player"]), "goat_score": _safe_val(r["goat_score"])}
            for i, r in enumerate(top.to_dict(orient="records"))]


# ---------------------------------------------------------------------------
# Lineup
# ---------------------------------------------------------------------------

@app.get("/api/lineup/all-time-best")
def lineup_all_time():
    lineups = _state.get("lineups")
    if not lineups:
        raise HTTPException(503, "Lineup data not computed — run ml/lineup_optimizer.py")
    return lineups.get("all_time_top10", [])


@app.get("/api/lineup/optimizer")
def lineup_optimizer(
    era: Optional[str] = None,
    locked_players: Optional[str] = None,
):
    from ml.lineup_optimizer import run as optimize
    locked = [p.strip() for p in locked_players.split(",")] if locked_players else None
    result = optimize(era=era, locked_players=locked, n_restarts=50)
    return result.get("all_time_top10", [{}])[0] if result else {}


# ---------------------------------------------------------------------------
# Match Predictor
# ---------------------------------------------------------------------------

@app.post("/api/predict/match", response_model=MatchPredictResponse)
def predict_match(request: MatchPredictRequest):
    try:
        from ml.match_predictor import predict, MODEL_PATH
    except ImportError:
        raise HTTPException(503, "Match predictor not available on this deployment — run ml pipeline locally first")

    teams = _get_teams()
    if teams.empty:
        raise HTTPException(503, "Team data not loaded")

    if not MODEL_PATH.exists():
        raise HTTPException(503, "Match predictor model not trained — run ml/match_predictor.py --train")

    result = predict(
        request.home_team,
        request.away_team,
        teams,
        is_playoff=int(request.is_playoff),
        days_rest_home=request.days_rest_home,
        days_rest_away=request.days_rest_away,
    )
    return MatchPredictResponse(**result)
