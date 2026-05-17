from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel


class PlayerSummary(BaseModel):
    player: str
    nba_player_id: Optional[int] = None
    season: Optional[int] = None
    team: Optional[str] = None
    pos: Optional[str] = None
    era: Optional[str] = None
    pts_per_g: Optional[float] = None
    trb_per_g: Optional[float] = None
    ast_per_g: Optional[float] = None
    bpm: Optional[float] = None
    ws_per_48: Optional[float] = None
    impact_score: Optional[float] = None
    archetype: Optional[str] = None


class PlayerProfile(BaseModel):
    player: str
    nba_player_id: Optional[int] = None
    seasons: list[dict[str, Any]] = []
    goat_rank: Optional[int] = None
    goat_score: Optional[float] = None
    goat_breakdown: Optional[dict[str, float]] = None
    archetype: Optional[str] = None
    similar_players: list[dict[str, Any]] = []
    contract: Optional[dict[str, Any]] = None
    awards: list[dict[str, Any]] = []


class TeamSummary(BaseModel):
    team_id: str
    team_name: Optional[str] = None
    season: Optional[int] = None
    net_rating: Optional[float] = None
    pace: Optional[float] = None
    colors: Optional[dict[str, str]] = None


class GOATRankEntry(BaseModel):
    rank: int
    player: str
    goat_score: float
    peak_score: float
    sustained_score: float
    playoff_score: float
    accolades_score: float
    longevity_score: float
    era: Optional[str] = None
    seasons_active: Optional[int] = None


class MatchPredictRequest(BaseModel):
    home_team: str
    away_team: str
    date: Optional[str] = None
    is_playoff: bool = False
    days_rest_home: int = 2
    days_rest_away: int = 2


class MatchPredictResponse(BaseModel):
    home_team: str
    away_team: str
    prob_home_win: float
    prob_away_win: float
    confidence: str
    key_factors: dict[str, Any]


class ShotZone(BaseModel):
    zone: str
    fg_pct: Optional[float] = None
    league_avg_fg_pct: Optional[float] = None
    attempts: Optional[int] = None
    color: Optional[str] = None


class LineupPlayer(BaseModel):
    player: str
    position: Optional[str] = None
    peak_season: Optional[int] = None
    era: Optional[str] = None
    impact_score: Optional[float] = None
    vorp: Optional[float] = None


class LineupResult(BaseModel):
    rank: Optional[int] = None
    estimated_net_rating: float
    players: list[LineupPlayer]
