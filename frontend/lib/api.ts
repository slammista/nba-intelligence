const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`API error ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

// Players
export const getPlayers = (params?: Record<string, string | number>) => {
  const qs = params ? "?" + new URLSearchParams(params as Record<string, string>).toString() : "";
  return apiFetch<PlayerSummary[]>(`/api/players${qs}`);
};

export const getPlayer = (id: string) => apiFetch<PlayerProfile>(`/api/players/${id}`);
export const getPlayerSeasons = (id: string) => apiFetch<Record<string, unknown>[]>(`/api/players/${id}/seasons`);
export const getPlayerShotChart = (id: string, season = "2024-25") =>
  apiFetch<ShotData[]>(`/api/players/${id}/shot-chart?season=${season}`);
export const getPlayerSimilar = (id: string, n = 10) =>
  apiFetch<SimilarPlayer[]>(`/api/players/${id}/similar?n=${n}`);
export const getContractValue = (n = 20) => apiFetch<ContractValueData>(`/api/players/contract-value?n=${n}`);

// Teams
export const getTeams = () => apiFetch<TeamSummary[]>("/api/teams");
export const getTeam = (slug: string) => apiFetch<TeamDetail>(`/api/teams/${slug}`);
export const getTeamLineups = (slug: string) => apiFetch<Lineup[]>(`/api/teams/${slug}/lineups`);

// Seasons
export const getSeasons = () => apiFetch<{ season: number }[]>("/api/seasons");
export const getSeason = (year: number) => apiFetch<SeasonDetail>(`/api/seasons/${year}`);

// GOAT
export const getGoatRankings = (limit = 50) => apiFetch<GoatEntry[]>(`/api/goat/rankings?limit=${limit}`);
export const getGoatCompare = (players: string[]) =>
  apiFetch<GoatCompareEntry[]>(`/api/goat/compare?players=${players.join(",")}`);
export const getGoatSensitivity = (weights: GoatWeights) => {
  const qs = new URLSearchParams(weights as unknown as Record<string, string>).toString();
  return apiFetch<{ rank: number; player: string; goat_score: number }[]>(`/api/goat/sensitivity?${qs}`);
};

// Lineup
export const getLineupsAllTime = () => apiFetch<Lineup[]>("/api/lineup/all-time-best");
export const getLineupOptimizer = (era?: string, locked?: string) => {
  const qs = new URLSearchParams({
    ...(era ? { era } : {}),
    ...(locked ? { locked_players: locked } : {}),
  }).toString();
  return apiFetch<Lineup>(`/api/lineup/optimizer?${qs}`);
};

// Predict
export const predictMatch = (body: MatchPredictRequest) =>
  apiFetch<MatchPredictResponse>("/api/predict/match", {
    method: "POST",
    body: JSON.stringify(body),
  });

// Types
export interface PlayerSummary {
  player: string;
  nba_player_id?: number;
  season?: number;
  team?: string;
  pos?: string;
  era?: string;
  pts_per_g?: number;
  trb_per_g?: number;
  ast_per_g?: number;
  bpm?: number;
  ws_per_48?: number;
  impact_score?: number;
  archetype?: string;
}

export interface PlayerProfile extends PlayerSummary {
  seasons: Record<string, unknown>[];
  goat_rank?: number;
  goat_score?: number;
  goat_breakdown?: Record<string, number>;
  similar_players: SimilarPlayer[];
  contract?: ContractInfo;
  awards: Record<string, unknown>[];
}

export interface TeamSummary {
  team_id: string;
  team_name?: string;
  season?: number;
  net_rating?: number;
  pace?: number;
  colors?: { primary: string; secondary: string; accent: string };
}

export interface TeamDetail {
  team_id: string;
  seasons: Record<string, unknown>[];
  current_roster: Record<string, unknown>[];
  latest_season?: number;
}

export interface GoatEntry {
  rank: number;
  player: string;
  goat_score: number;
  peak_score: number;
  sustained_score: number;
  playoff_score: number;
  accolades_score: number;
  longevity_score: number;
  era?: string;
  seasons_active?: number;
}

export interface GoatCompareEntry {
  player: string;
  rank?: number;
  radar: Record<string, number>;
  goat_score?: number;
}

export interface GoatWeights {
  peak_weight: number;
  sustained_weight: number;
  playoff_weight: number;
  accolades_weight: number;
  longevity_weight: number;
}

export interface Lineup {
  rank?: number;
  estimated_net_rating: number;
  players: LineupPlayer[];
}

export interface LineupPlayer {
  player: string;
  position?: string;
  peak_season?: number;
  era?: string;
  impact_score?: number;
  vorp?: number;
}

export interface SimilarPlayer {
  player: string;
  similarity_score: number;
  archetype?: string;
  season?: number;
  impact_score?: number;
}

export interface ShotData {
  LOC_X: number;
  LOC_Y: number;
  SHOT_MADE_FLAG: number;
  SHOT_TYPE: string;
  ACTION_TYPE: string;
  SHOT_ZONE_BASIC: string;
  SHOT_ZONE_AREA: string;
  SHOT_DISTANCE: number;
}

export interface ContractInfo {
  real_salary_m?: number;
  estimated_salary_m?: number;
  contract_surplus_m?: number;
  value_tag?: string;
}

export interface ContractValueData {
  steals: Record<string, unknown>[];
  overpaid: Record<string, unknown>[];
}

export interface SeasonDetail {
  season: number;
  era: string;
  n_players: number;
  n_teams: number;
  top_players: Record<string, unknown>[];
  league_avg_pace?: number;
  league_avg_net_rating?: number;
}

export interface MatchPredictRequest {
  home_team: string;
  away_team: string;
  date?: string;
  is_playoff?: boolean;
  days_rest_home?: number;
  days_rest_away?: number;
}

export interface MatchPredictResponse {
  home_team: string;
  away_team: string;
  prob_home_win: number;
  prob_away_win: number;
  confidence: string;
  key_factors: Record<string, unknown>;
}
