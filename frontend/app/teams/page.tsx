"use client";

import { useQuery } from "@tanstack/react-query";
import { getTeams, type TeamSummary } from "@/lib/api";
import Link from "next/link";

export default function TeamsPage() {
  const { data: teams, isLoading, error } = useQuery({
    queryKey: ["teams"],
    queryFn: getTeams,
  });

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 space-y-6">
      <h1 className="text-3xl font-bold">Teams</h1>

      {isLoading && <div className="text-white/50 text-center py-20">Loading teams...</div>}
      {error && <div className="text-red-400 text-center py-10">API not available</div>}

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {teams?.map((team) => <TeamCard key={team.team_id} team={team} />)}
      </div>
    </div>
  );
}

function TeamCard({ team }: { team: TeamSummary }) {
  const primary = team.colors?.primary ?? "#F97316";
  const secondary = team.colors?.secondary ?? "#1a1a2e";

  return (
    <Link href={`/teams/${team.team_id.toLowerCase()}`}>
      <div
        className="rounded-xl p-4 hover:scale-105 transition-transform duration-200 cursor-pointer border border-white/10"
        style={{ background: `linear-gradient(135deg, ${primary}22, ${secondary}44)`, borderColor: `${primary}40` }}
      >
        <div
          className="text-2xl font-extrabold mb-2"
          style={{ color: primary }}
        >
          {team.team_id}
        </div>
        <div className="text-xs text-white/60 mb-3">{team.team_name ?? ""}</div>
        <div className="space-y-1">
          {team.net_rating != null && (
            <StatRow
              label="Net Rtg"
              value={team.net_rating > 0 ? `+${team.net_rating.toFixed(1)}` : team.net_rating.toFixed(1)}
              positive={team.net_rating > 0}
            />
          )}
          {team.pace != null && (
            <StatRow label="Pace" value={team.pace.toFixed(1)} />
          )}
        </div>
      </div>
    </Link>
  );
}

function StatRow({ label, value, positive }: { label: string; value: string; positive?: boolean }) {
  return (
    <div className="flex justify-between text-xs">
      <span className="text-white/40">{label}</span>
      <span className={positive === true ? "text-green-400" : positive === false ? "text-red-400" : "text-white"}>
        {value}
      </span>
    </div>
  );
}
