"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { type TeamTheme, DEFAULT_THEME, getTeamTheme } from "@/lib/team-themes";

interface ThemeContextValue {
  theme: TeamTheme;
  setTeam: (teamId: string | null) => void;
}

const ThemeContext = createContext<ThemeContextValue>({
  theme: DEFAULT_THEME,
  setTeam: () => {},
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<TeamTheme>(DEFAULT_THEME);

  const setTeam = (teamId: string | null) => {
    setTheme(teamId ? getTeamTheme(teamId) : DEFAULT_THEME);
  };

  useEffect(() => {
    const root = document.documentElement;
    root.style.setProperty("--team-primary", theme.primary);
    root.style.setProperty("--team-secondary", theme.secondary);
    root.style.setProperty("--team-accent", theme.accent);
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme, setTeam }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTeamTheme() {
  return useContext(ThemeContext);
}
