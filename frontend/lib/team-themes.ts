export interface TeamTheme {
  primary: string;
  secondary: string;
  accent: string;
  name: string;
}

export const TEAM_THEMES: Record<string, TeamTheme> = {
  ATL: { primary: "#E03A3E", secondary: "#C1D32F", accent: "#26282A", name: "Atlanta Hawks" },
  BOS: { primary: "#007A33", secondary: "#BA9653", accent: "#FFFFFF", name: "Boston Celtics" },
  BKN: { primary: "#000000", secondary: "#FFFFFF", accent: "#777D84", name: "Brooklyn Nets" },
  CHA: { primary: "#1D1160", secondary: "#00788C", accent: "#A1A1A4", name: "Charlotte Hornets" },
  CHI: { primary: "#CE1141", secondary: "#000000", accent: "#FFFFFF", name: "Chicago Bulls" },
  CLE: { primary: "#860038", secondary: "#FDBB30", accent: "#002D62", name: "Cleveland Cavaliers" },
  DAL: { primary: "#00538C", secondary: "#002B5E", accent: "#B8C4CA", name: "Dallas Mavericks" },
  DEN: { primary: "#0E2240", secondary: "#FEC524", accent: "#8B2131", name: "Denver Nuggets" },
  DET: { primary: "#C8102E", secondary: "#1D42BA", accent: "#BEC0C2", name: "Detroit Pistons" },
  GSW: { primary: "#1D428A", secondary: "#FFC72C", accent: "#26282A", name: "Golden State Warriors" },
  HOU: { primary: "#CE1141", secondary: "#000000", accent: "#C4CED4", name: "Houston Rockets" },
  IND: { primary: "#002D62", secondary: "#FDBB30", accent: "#BEC0C2", name: "Indiana Pacers" },
  LAC: { primary: "#C8102E", secondary: "#1D428A", accent: "#BEC0C2", name: "LA Clippers" },
  LAL: { primary: "#552583", secondary: "#FDB927", accent: "#000000", name: "Los Angeles Lakers" },
  MEM: { primary: "#5D76A9", secondary: "#12173F", accent: "#F5B112", name: "Memphis Grizzlies" },
  MIA: { primary: "#98002E", secondary: "#F9A01B", accent: "#000000", name: "Miami Heat" },
  MIL: { primary: "#00471B", secondary: "#EEE1C6", accent: "#0077C0", name: "Milwaukee Bucks" },
  MIN: { primary: "#0C2340", secondary: "#236192", accent: "#9EA2A2", name: "Minnesota Timberwolves" },
  NOP: { primary: "#0C2340", secondary: "#C8102E", accent: "#85714D", name: "New Orleans Pelicans" },
  NYK: { primary: "#006BB6", secondary: "#F58426", accent: "#BEC0C2", name: "New York Knicks" },
  OKC: { primary: "#007AC1", secondary: "#EF3B24", accent: "#002D62", name: "Oklahoma City Thunder" },
  ORL: { primary: "#0077C0", secondary: "#C4CED4", accent: "#000000", name: "Orlando Magic" },
  PHI: { primary: "#006BB6", secondary: "#ED174C", accent: "#002B5C", name: "Philadelphia 76ers" },
  PHX: { primary: "#1D1160", secondary: "#E56020", accent: "#63727A", name: "Phoenix Suns" },
  POR: { primary: "#E03A3E", secondary: "#000000", accent: "#FFFFFF", name: "Portland Trail Blazers" },
  SAC: { primary: "#5A2D81", secondary: "#63727A", accent: "#000000", name: "Sacramento Kings" },
  SAS: { primary: "#C4CED4", secondary: "#000000", accent: "#FFFFFF", name: "San Antonio Spurs" },
  TOR: { primary: "#CE1141", secondary: "#000000", accent: "#A1A1A4", name: "Toronto Raptors" },
  UTA: { primary: "#002B5C", secondary: "#00471B", accent: "#F9A01B", name: "Utah Jazz" },
  WAS: { primary: "#002B5C", secondary: "#E31837", accent: "#C4CED4", name: "Washington Wizards" },
};

export const DEFAULT_THEME: TeamTheme = {
  primary: "#F97316",
  secondary: "#1a1a2e",
  accent: "#FFFFFF",
  name: "NBA Intelligence",
};

export function getTeamTheme(teamId: string): TeamTheme {
  return TEAM_THEMES[teamId?.toUpperCase()] ?? DEFAULT_THEME;
}
