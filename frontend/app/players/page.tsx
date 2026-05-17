"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getPlayers, type PlayerSummary } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import Link from "next/link";

const ERAS = ["", "Pre-shot clock", "Russell era", "ABA merger era", "Magic-Bird-Jordan era", "Modern era"];
const POSITIONS = ["", "PG", "SG", "SF", "PF", "C"];
const SORT_OPTIONS = [
  { value: "impact_score", label: "Impact Score" },
  { value: "pts_per_g", label: "Points" },
  { value: "bpm", label: "BPM" },
  { value: "ws_per_48", label: "WS/48" },
];

export default function PlayersPage() {
  const [season, setSeason] = useState<string>("");
  const [position, setPosition] = useState<string>("");
  const [era, setEra] = useState<string>("");
  const [sortBy, setSortBy] = useState<string>("impact_score");
  const [search, setSearch] = useState<string>("");

  const params: Record<string, string | number> = { sort_by: sortBy, limit: 100 };
  if (season) params.season = parseInt(season);
  if (position) params.position = position;
  if (era) params.era = era;

  const { data: players, isLoading, error } = useQuery({
    queryKey: ["players", params],
    queryFn: () => getPlayers(params),
  });

  const filtered = players?.filter((p) =>
    !search || p.player.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 space-y-6">
      <h1 className="text-3xl font-bold">Players</h1>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        <input
          type="text"
          placeholder="Search player..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm focus:outline-none focus:border-orange-500 text-white placeholder-white/30"
        />
        <input
          type="number"
          placeholder="Season (e.g. 2024)"
          value={season}
          onChange={(e) => setSeason(e.target.value)}
          className="px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm focus:outline-none focus:border-orange-500 text-white placeholder-white/30 w-40"
        />
        <select
          value={position}
          onChange={(e) => setPosition(e.target.value)}
          className="px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm focus:outline-none focus:border-orange-500 text-white"
        >
          {POSITIONS.map((p) => (
            <option key={p} value={p} className="bg-zinc-900">{p || "All Positions"}</option>
          ))}
        </select>
        <select
          value={era}
          onChange={(e) => setEra(e.target.value)}
          className="px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm focus:outline-none focus:border-orange-500 text-white"
        >
          {ERAS.map((e) => (
            <option key={e} value={e} className="bg-zinc-900">{e || "All Eras"}</option>
          ))}
        </select>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm focus:outline-none focus:border-orange-500 text-white"
        >
          {SORT_OPTIONS.map((o) => (
            <option key={o.value} value={o.value} className="bg-zinc-900">{o.label}</option>
          ))}
        </select>
      </div>

      {/* Results */}
      {isLoading && (
        <div className="text-white/50 text-center py-20">Loading players...</div>
      )}
      {error && (
        <div className="text-red-400 text-center py-10">
          API not available — run the backend first.
        </div>
      )}

      {filtered && (
        <div className="text-sm text-white/40 mb-2">{filtered.length} players</div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered?.map((player, i) => (
          <PlayerCard key={`${player.player}-${i}`} player={player} />
        ))}
      </div>
    </div>
  );
}

function PlayerCard({ player }: { player: PlayerSummary }) {
  const slug = player.player.toLowerCase().replace(/\s+/g, "-").replace(/[^a-z0-9-]/g, "");
  return (
    <Link href={`/players/${slug}`}>
      <div className="p-4 rounded-xl border border-white/10 bg-white/5 hover:bg-white/10 hover:border-white/20 transition-all cursor-pointer">
        <div className="flex items-start justify-between mb-2">
          <div>
            <div className="font-semibold text-sm">{player.player}</div>
            <div className="text-xs text-white/40 mt-0.5">
              {player.team} · {player.pos} · {player.season}
            </div>
          </div>
          {player.era && (
            <Badge variant="outline" className="text-xs border-white/20 text-white/50">
              {player.era?.split(" ")[0]}
            </Badge>
          )}
        </div>
        <div className="grid grid-cols-3 gap-2 mt-3">
          {player.pts_per_g != null && (
            <Stat label="PTS" value={player.pts_per_g.toFixed(1)} />
          )}
          {player.bpm != null && (
            <Stat label="BPM" value={player.bpm.toFixed(1)} highlight={player.bpm > 5} />
          )}
          {player.impact_score != null && (
            <Stat label="Impact" value={player.impact_score.toFixed(0)} highlight={player.impact_score > 60} />
          )}
        </div>
      </div>
    </Link>
  );
}

function Stat({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
  return (
    <div className="text-center">
      <div className={`text-sm font-bold ${highlight ? "text-orange-400" : "text-white"}`}>{value}</div>
      <div className="text-xs text-white/30">{label}</div>
    </div>
  );
}
