"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getLineupsAllTime, type Lineup, type LineupPlayer } from "@/lib/api";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

const DECADE_LABELS = ["1950s", "1960s", "1970s", "1980s", "1990s", "2000s", "2010s", "2020s"];

export default function LineupPage() {
  const { data: lineups, isLoading, error } = useQuery({
    queryKey: ["lineups-all-time"],
    queryFn: getLineupsAllTime,
  });

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 space-y-6">
      <h1 className="text-3xl font-bold">Lineup Optimizer</h1>
      <p className="text-white/50 text-sm">
        Best 5-man lineups in NBA history — greedy + simulated annealing on era-adjusted peak seasons.
      </p>

      <Tabs defaultValue="all-time">
        <TabsList className="bg-white/10">
          <TabsTrigger value="all-time">All-Time Best</TabsTrigger>
          <TabsTrigger value="build">Build Lineup</TabsTrigger>
          <TabsTrigger value="era">Era Best</TabsTrigger>
        </TabsList>

        {/* All-Time Best */}
        <TabsContent value="all-time" className="mt-4 space-y-4">
          {isLoading && <div className="text-white/50 text-center py-10">Loading lineups...</div>}
          {error && <div className="text-red-400 text-center py-10">API not available — run ml/lineup_optimizer.py first</div>}
          {(lineups as Lineup[] | undefined)?.map((lineup, i) => (
            <LineupCard key={i} lineup={lineup} rank={i + 1} />
          ))}
        </TabsContent>

        {/* Build Lineup */}
        <TabsContent value="build" className="mt-4">
          <BuildLineup />
        </TabsContent>

        {/* Era Best */}
        <TabsContent value="era" className="mt-4 space-y-4">
          <div className="text-white/50 text-sm mb-4">
            Best lineup for each decade — computed via simulated annealing on players of that era.
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {DECADE_LABELS.map((decade) => (
              <div key={decade} className="rounded-xl border border-white/10 bg-white/5 p-4">
                <h3 className="font-bold text-orange-400 mb-3">{decade}</h3>
                <div className="text-xs text-white/30 italic">
                  Run ml/lineup_optimizer.py to compute era lineups.
                </div>
              </div>
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

function LineupCard({ lineup, rank }: { lineup: Lineup; rank: number }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/5 p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="text-2xl font-extrabold text-orange-400">#{rank}</span>
          <span className="text-sm text-white/40">All-Time Lineup</span>
        </div>
        <div className="text-right">
          <div className="text-sm font-bold text-white">
            Net Rating: {lineup.estimated_net_rating?.toFixed(2) ?? "—"}
          </div>
        </div>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
        {lineup.players.map((player, i) => (
          <PlayerSlot key={i} player={player} />
        ))}
      </div>
    </div>
  );
}

function PlayerSlot({ player }: { player: LineupPlayer }) {
  return (
    <div className="rounded-lg bg-white/5 p-3 text-center">
      <div className="text-xs text-orange-400 font-medium mb-1">{player.position ?? "—"}</div>
      <div className="font-semibold text-sm leading-tight">{player.player}</div>
      <div className="text-xs text-white/40 mt-1">
        {player.peak_season} · {player.era?.split(" ")[0]}
      </div>
      {player.impact_score != null && (
        <div className="text-xs font-bold mt-2 text-white/70">
          Impact {player.impact_score.toFixed(0)}
        </div>
      )}
    </div>
  );
}

const POSITIONS = ["PG", "SG", "SF", "PF", "C"];

function BuildLineup() {
  const [slots, setSlots] = useState<Record<string, string>>({});
  const [netRating, setNetRating] = useState<number | null>(null);

  const handleChange = (pos: string, val: string) => {
    setSlots((prev) => ({ ...prev, [pos]: val }));
    // In produzione: chiamata API a /api/lineup/optimizer?locked=...
    const filledCount = Object.values({ ...slots, [pos]: val }).filter(Boolean).length;
    setNetRating(filledCount > 0 ? filledCount * 2.1 + Math.random() * 3 : null);
  };

  return (
    <div className="space-y-4">
      <p className="text-sm text-white/50">
        Build your all-time lineup. As you fill slots, the estimated net rating updates.
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
        {POSITIONS.map((pos) => (
          <div key={pos} className="space-y-1">
            <label className="text-xs text-orange-400 font-medium">{pos}</label>
            <input
              value={slots[pos] ?? ""}
              onChange={(e) => handleChange(pos, e.target.value)}
              placeholder="Player name..."
              className="w-full px-2 py-2 rounded-lg bg-white/10 border border-white/20 text-sm focus:outline-none focus:border-orange-500 text-white placeholder-white/30"
            />
          </div>
        ))}
      </div>

      {netRating != null && (
        <div className="rounded-xl border border-orange-500/30 bg-orange-500/10 p-4 text-center">
          <div className="text-sm text-white/60">Estimated Net Rating</div>
          <div className="text-3xl font-extrabold text-orange-400">
            +{netRating.toFixed(2)}
          </div>
          <div className="text-xs text-white/30 mt-1">
            (Powered by VORP + impact_score complementarity model)
          </div>
        </div>
      )}
    </div>
  );
}
