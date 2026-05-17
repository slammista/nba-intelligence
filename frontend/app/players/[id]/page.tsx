"use client";

import { use } from "react";
import { useQuery } from "@tanstack/react-query";
import { getPlayer, getPlayerSimilar } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import Link from "next/link";

export default function PlayerProfilePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);

  const { data: player, isLoading, error } = useQuery({
    queryKey: ["player", id],
    queryFn: () => getPlayer(id),
  });

  const { data: similar } = useQuery({
    queryKey: ["player-similar", id],
    queryFn: () => getPlayerSimilar(id, 5),
    enabled: !!player,
  });

  if (isLoading) return <LoadingState />;
  if (error || !player) return <ErrorState />;

  const careerData = player.seasons
    .map((s) => ({
      season: s.season as number,
      bpm: s.bpm as number | undefined,
      ws48: s.ws_per_48 as number | undefined,
    }))
    .filter((s) => s.season && (s.bpm != null || s.ws48 != null))
    .sort((a, b) => (a.season ?? 0) - (b.season ?? 0));

  const valueTagColor: Record<string, string> = {
    STEAL: "text-green-400",
    FAIR: "text-yellow-400",
    OVERPAID: "text-red-400",
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 space-y-8">
      {/* Header */}
      <div className="space-y-2">
        <div className="flex items-center gap-3 flex-wrap">
          <h1 className="text-4xl font-extrabold">{player.player}</h1>
          {player.goat_rank && player.goat_rank <= 100 && (
            <Badge className="bg-orange-500/20 text-orange-400 border-orange-500/30">
              #{player.goat_rank} GOAT
            </Badge>
          )}
        </div>
        <div className="flex gap-2 text-sm text-white/50 flex-wrap">
          {player.seasons[0] && (
            <>
              <span>{(player.seasons[0] as Record<string, unknown>).team_id as string}</span>
              <span>·</span>
              <span>{(player.seasons[0] as Record<string, unknown>).pos as string}</span>
              <span>·</span>
              <span>
                {player.seasons[0].season as number}–{player.seasons[player.seasons.length - 1]?.season as number}
              </span>
            </>
          )}
        </div>
      </div>

      {/* KPI Hero */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: "GOAT Score", value: player.goat_score?.toFixed(1) ?? "—" },
          { label: "Career BPM", value: avgStat(player.seasons, "bpm")?.toFixed(1) ?? "—" },
          { label: "Career WS", value: sumStat(player.seasons, "ws")?.toFixed(0) ?? "—" },
          { label: "Impact Score", value: maxStat(player.seasons, "impact_score")?.toFixed(0) ?? "—" },
        ].map((kpi) => (
          <div key={kpi.label} className="rounded-xl border border-white/10 bg-white/5 p-4 text-center">
            <div className="text-2xl font-bold text-orange-400">{kpi.value}</div>
            <div className="text-xs text-white/40 mt-1">{kpi.label}</div>
          </div>
        ))}
      </div>

      {/* Career chart */}
      {careerData.length > 1 && (
        <div className="rounded-xl border border-white/10 bg-white/5 p-4">
          <h2 className="text-lg font-semibold mb-4">Career Progression</h2>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={careerData}>
              <XAxis dataKey="season" tick={{ fontSize: 11, fill: "#ffffff50" }} />
              <YAxis tick={{ fontSize: 11, fill: "#ffffff50" }} />
              <Tooltip
                contentStyle={{ background: "#1a1a2e", border: "1px solid #ffffff20", borderRadius: 8 }}
                labelStyle={{ color: "#ffffff80" }}
              />
              <Line type="monotone" dataKey="bpm" stroke="#F97316" strokeWidth={2} dot={false} name="BPM" />
              <Line type="monotone" dataKey="ws48" stroke="#3B82F6" strokeWidth={2} dot={false} name="WS/48" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Contract */}
      {player.contract && (
        <div className="rounded-xl border border-white/10 bg-white/5 p-4">
          <h2 className="text-lg font-semibold mb-3">Contract Value</h2>
          <div className="flex gap-6 flex-wrap">
            <div>
              <div className="text-xs text-white/40">Real Salary</div>
              <div className="text-xl font-bold">${player.contract.real_salary_m?.toFixed(1) ?? "—"}M</div>
            </div>
            <div>
              <div className="text-xs text-white/40">Estimated Fair Value</div>
              <div className="text-xl font-bold">${player.contract.estimated_salary_m?.toFixed(1) ?? "—"}M</div>
            </div>
            <div>
              <div className="text-xs text-white/40">Surplus</div>
              <div className={`text-xl font-bold ${valueTagColor[player.contract.value_tag ?? ""] ?? ""}`}>
                {player.contract.contract_surplus_m != null
                  ? `${player.contract.contract_surplus_m > 0 ? "+" : ""}${player.contract.contract_surplus_m.toFixed(1)}M`
                  : "—"}
              </div>
            </div>
            {player.contract.value_tag && (
              <div>
                <div className="text-xs text-white/40">Tag</div>
                <Badge className={`${valueTagColor[player.contract.value_tag]} border-current`}>
                  {player.contract.value_tag}
                </Badge>
              </div>
            )}
          </div>
        </div>
      )}

      {/* GOAT breakdown */}
      {player.goat_breakdown && (
        <div className="rounded-xl border border-white/10 bg-white/5 p-4">
          <h2 className="text-lg font-semibold mb-3">GOAT Score Breakdown</h2>
          <div className="space-y-2">
            {Object.entries(player.goat_breakdown).map(([dim, score]) => (
              <div key={dim} className="flex items-center gap-3">
                <div className="w-28 text-sm text-white/60 capitalize">{dim}</div>
                <div className="flex-1 h-2 bg-white/10 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-orange-500 rounded-full"
                    style={{ width: `${Math.min((score / 25) * 100, 100)}%` }}
                  />
                </div>
                <div className="w-12 text-right text-sm font-medium">{score?.toFixed(1)}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Similar Players */}
      {similar && similar.length > 0 && (
        <div className="rounded-xl border border-white/10 bg-white/5 p-4">
          <h2 className="text-lg font-semibold mb-3">Similar Players</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {similar.map((s) => {
              const slug = s.player.toLowerCase().replace(/\s+/g, "-").replace(/[^a-z0-9-]/g, "");
              return (
                <Link key={s.player} href={`/players/${slug}`}>
                  <div className="flex items-center gap-3 p-3 rounded-lg bg-white/5 hover:bg-white/10 transition-colors">
                    <div className="flex-1">
                      <div className="font-medium text-sm">{s.player}</div>
                      <div className="text-xs text-white/40">{s.archetype} · {s.season}</div>
                    </div>
                    <div className="text-orange-400 font-bold text-sm">
                      {(s.similarity_score * 100).toFixed(0)}%
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        </div>
      )}

      {/* Shot chart link */}
      <div className="text-center">
        <Link
          href={`/shot-chart?player=${id}`}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg border border-white/20 text-sm hover:bg-white/10 transition-colors"
        >
          View Shot Chart →
        </Link>
      </div>
    </div>
  );
}

function avgStat(seasons: Record<string, unknown>[], key: string): number | undefined {
  const vals = seasons.map((s) => s[key]).filter((v) => typeof v === "number") as number[];
  return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : undefined;
}

function sumStat(seasons: Record<string, unknown>[], key: string): number | undefined {
  const vals = seasons.map((s) => s[key]).filter((v) => typeof v === "number") as number[];
  return vals.length ? vals.reduce((a, b) => a + b, 0) : undefined;
}

function maxStat(seasons: Record<string, unknown>[], key: string): number | undefined {
  const vals = seasons.map((s) => s[key]).filter((v) => typeof v === "number") as number[];
  return vals.length ? Math.max(...vals) : undefined;
}

function LoadingState() {
  return <div className="text-center py-32 text-white/50">Loading player profile...</div>;
}

function ErrorState() {
  return (
    <div className="text-center py-32 space-y-2">
      <div className="text-red-400">Player not found or API unavailable.</div>
      <Link href="/players" className="text-sm text-white/50 hover:text-white underline">
        Back to players
      </Link>
    </div>
  );
}
