"use client";

import { use, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { getTeam } from "@/lib/api";
import { useTeamTheme } from "@/components/ThemeProvider";
import { getTeamTheme } from "@/lib/team-themes";
import Link from "next/link";

export default function TeamDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  const teamId = slug.toUpperCase();
  const { setTeam } = useTeamTheme();

  useEffect(() => {
    setTeam(teamId);
    return () => setTeam(null);
  }, [teamId, setTeam]);

  const { data: team, isLoading, error } = useQuery({
    queryKey: ["team", slug],
    queryFn: () => getTeam(slug),
  });

  const theme = getTeamTheme(teamId);

  if (isLoading) return <div className="text-center py-32 text-white/50">Loading team...</div>;
  if (error || !team) return (
    <div className="text-center py-32">
      <div className="text-red-400">Team not found or API unavailable.</div>
      <Link href="/teams" className="text-sm text-white/50 hover:text-white underline mt-2 block">
        Back to teams
      </Link>
    </div>
  );

  const latestSeasonData = team.seasons[team.seasons.length - 1] as Record<string, unknown> | undefined;

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 space-y-8">
      {/* Header */}
      <div className="flex items-center gap-4">
        <div
          className="text-6xl font-extrabold"
          style={{ color: theme.primary }}
        >
          {teamId}
        </div>
        <div>
          <div className="text-2xl font-bold">{theme.name}</div>
          <div className="text-white/50 text-sm">Season {team.latest_season}</div>
        </div>
      </div>

      {/* Current season KPIs */}
      {latestSeasonData && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {latestSeasonData.net_rating != null && (
            <KPI
              label="Net Rating"
              value={(latestSeasonData.net_rating as number) > 0
                ? `+${(latestSeasonData.net_rating as number).toFixed(1)}`
                : (latestSeasonData.net_rating as number).toFixed(1)}
              color={theme.primary}
            />
          )}
          {latestSeasonData.pace != null && (
            <KPI label="Pace" value={(latestSeasonData.pace as number).toFixed(1)} color={theme.secondary} />
          )}
        </div>
      )}

      {/* Roster */}
      {team.current_roster.length > 0 && (
        <div className="rounded-xl border border-white/10 bg-white/5 p-4">
          <h2 className="text-lg font-semibold mb-4">Current Roster</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-white/40 text-xs border-b border-white/10">
                  <th className="text-left py-2 pr-4">Player</th>
                  <th className="text-right py-2 px-2">POS</th>
                  <th className="text-right py-2 px-2">PTS</th>
                  <th className="text-right py-2 px-2">BPM</th>
                  <th className="text-right py-2 px-2">Impact</th>
                </tr>
              </thead>
              <tbody>
                {(team.current_roster as Record<string, unknown>[]).slice(0, 15).map((p, i) => {
                  const name = p.player as string;
                  const slug = name?.toLowerCase().replace(/\s+/g, "-").replace(/[^a-z0-9-]/g, "");
                  return (
                    <tr key={i} className="border-b border-white/5 hover:bg-white/5">
                      <td className="py-2 pr-4">
                        <Link href={`/players/${slug}`} className="hover:text-orange-400 transition-colors">
                          {name}
                        </Link>
                      </td>
                      <td className="text-right py-2 px-2 text-white/50">{p.pos as string}</td>
                      <td className="text-right py-2 px-2">{(p.pts_per_g as number)?.toFixed(1) ?? "—"}</td>
                      <td className="text-right py-2 px-2">
                        <span className={(p.bpm as number) > 3 ? "text-green-400" : ""}>
                          {(p.bpm as number)?.toFixed(1) ?? "—"}
                        </span>
                      </td>
                      <td className="text-right py-2 px-2 font-medium" style={{ color: theme.primary }}>
                        {(p.impact_score as number)?.toFixed(0) ?? "—"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

function KPI({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/5 p-4 text-center">
      <div className="text-2xl font-bold" style={{ color }}>{value}</div>
      <div className="text-xs text-white/40 mt-1">{label}</div>
    </div>
  );
}
