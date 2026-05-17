"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getGoatRankings, getGoatCompare, getGoatSensitivity, type GoatEntry } from "@/lib/api";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Slider } from "@/components/ui/slider";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer, Legend,
} from "recharts";

const DIMENSIONS = ["peak", "sustained", "playoff", "accolades", "longevity"] as const;
const COLORS = ["#F97316", "#3B82F6", "#10B981", "#8B5CF6"];

export default function GoatPage() {
  const [compareInput, setCompareInput] = useState("LeBron James,Michael Jordan");
  const [compareNames, setCompareNames] = useState<string[]>(["LeBron James", "Michael Jordan"]);

  const [weights, setWeights] = useState({
    peak_weight: 25,
    sustained_weight: 20,
    playoff_weight: 25,
    accolades_weight: 15,
    longevity_weight: 15,
  });

  const { data: rankings } = useQuery({
    queryKey: ["goat-rankings"],
    queryFn: () => getGoatRankings(50),
  });

  const { data: compareData } = useQuery({
    queryKey: ["goat-compare", compareNames],
    queryFn: () => getGoatCompare(compareNames),
    enabled: compareNames.length >= 2,
  });

  const { data: sensitivity } = useQuery({
    queryKey: ["goat-sensitivity", weights],
    queryFn: () => getGoatSensitivity(weights),
  });

  // Build radar data
  const radarData = DIMENSIONS.map((dim) => {
    const entry: Record<string, unknown> = { dim: dim.charAt(0).toUpperCase() + dim.slice(1) };
    compareData?.forEach((p) => {
      entry[p.player] = (p.radar[dim] ?? 0).toFixed(1);
    });
    return entry;
  });

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 space-y-6">
      <h1 className="text-3xl font-bold">GOAT Debate</h1>
      <p className="text-white/50 text-sm">
        Metodologia data-driven con 5 dimensioni. Ogni peso è modificabile in real-time.
      </p>

      <Tabs defaultValue="rankings">
        <TabsList className="bg-white/10">
          <TabsTrigger value="rankings">Rankings</TabsTrigger>
          <TabsTrigger value="compare">Compare</TabsTrigger>
          <TabsTrigger value="sensitivity">Sensitivity</TabsTrigger>
        </TabsList>

        {/* Rankings Tab */}
        <TabsContent value="rankings" className="mt-4">
          {!rankings && <div className="text-white/50 text-center py-10">Loading GOAT rankings...</div>}
          <div className="space-y-2">
            {rankings?.map((entry) => <GoatRow key={entry.rank} entry={entry} />)}
          </div>
        </TabsContent>

        {/* Compare Tab */}
        <TabsContent value="compare" className="mt-4 space-y-4">
          <div className="flex gap-2 flex-wrap">
            <input
              value={compareInput}
              onChange={(e) => setCompareInput(e.target.value)}
              placeholder="Player 1, Player 2, ..."
              className="flex-1 px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm focus:outline-none focus:border-orange-500 text-white placeholder-white/30"
            />
            <button
              onClick={() => setCompareNames(compareInput.split(",").map((s) => s.trim()).filter(Boolean))}
              className="px-4 py-2 bg-orange-500 rounded-lg text-sm font-semibold hover:bg-orange-600 transition-colors"
            >
              Compare
            </button>
          </div>

          {compareData && compareData.length >= 2 && (
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <ResponsiveContainer width="100%" height={340}>
                <RadarChart data={radarData}>
                  <PolarGrid stroke="#ffffff20" />
                  <PolarAngleAxis dataKey="dim" tick={{ fill: "#ffffff80", fontSize: 12 }} />
                  {compareData.map((p, i) => (
                    <Radar
                      key={p.player}
                      name={p.player}
                      dataKey={p.player}
                      stroke={COLORS[i % COLORS.length]}
                      fill={COLORS[i % COLORS.length]}
                      fillOpacity={0.15}
                    />
                  ))}
                  <Legend />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          )}

          {compareData && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {compareData.map((p, i) => (
                <div key={p.player} className="rounded-xl border border-white/10 bg-white/5 p-4">
                  <div className="font-bold mb-1" style={{ color: COLORS[i % COLORS.length] }}>
                    {p.player}
                  </div>
                  <div className="text-sm text-white/40">Rank #{p.rank} · GOAT {p.goat_score?.toFixed(1)}</div>
                  <div className="mt-3 space-y-1">
                    {DIMENSIONS.map((dim) => (
                      <div key={dim} className="flex justify-between text-xs">
                        <span className="text-white/50 capitalize">{dim}</span>
                        <span className="font-medium">{(p.radar[dim] ?? 0).toFixed(1)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </TabsContent>

        {/* Sensitivity Tab */}
        <TabsContent value="sensitivity" className="mt-4 space-y-6">
          <div className="rounded-xl border border-white/10 bg-white/5 p-4 space-y-4">
            <h3 className="font-semibold">Adjust Weights</h3>
            {(Object.keys(weights) as (keyof typeof weights)[]).map((key) => (
              <div key={key} className="space-y-1">
                <div className="flex justify-between text-sm">
                  <span className="text-white/60 capitalize">{key.replace("_weight", "")}</span>
                  <span className="text-orange-400 font-medium">{weights[key]}</span>
                </div>
                <Slider
                  min={0}
                  max={50}
                  step={1}
                  value={[weights[key]]}
                  onValueChange={(v) => { const val = Array.isArray(v) ? v[0] : (v as number); setWeights((prev) => ({ ...prev, [key]: val })); }}
                />
              </div>
            ))}
          </div>

          {sensitivity && (
            <div className="space-y-2">
              <h3 className="font-semibold text-sm text-white/60">
                Ranking with custom weights (top 20)
              </h3>
              {sensitivity.map((entry, i) => (
                <div key={entry.player} className="flex items-center gap-3 p-2 rounded-lg bg-white/5">
                  <div className="text-sm text-white/40 w-6 text-right">{i + 1}</div>
                  <div className="flex-1 text-sm">{entry.player}</div>
                  <div className="text-orange-400 font-bold text-sm">{entry.goat_score.toFixed(1)}</div>
                </div>
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

function GoatRow({ entry }: { entry: GoatEntry }) {
  const total = entry.goat_score;
  const dims = [
    { key: "peak_score", color: "#F97316" },
    { key: "sustained_score", color: "#3B82F6" },
    { key: "playoff_score", color: "#10B981" },
    { key: "accolades_score", color: "#8B5CF6" },
    { key: "longevity_score", color: "#F59E0B" },
  ] as const;

  return (
    <div className="flex items-center gap-3 p-3 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 transition-colors">
      <div className="text-sm font-bold text-white/40 w-6 text-right">{entry.rank}</div>
      <div className="w-40 text-sm font-medium truncate">{entry.player}</div>
      <div className="flex-1 h-3 bg-white/10 rounded-full overflow-hidden flex">
        {dims.map((d) => {
          const pct = ((entry[d.key] ?? 0) / total) * 100;
          return (
            <div
              key={d.key}
              style={{ width: `${pct}%`, background: d.color }}
              title={`${d.key.replace("_score", "")}: ${entry[d.key]?.toFixed(1)}`}
            />
          );
        })}
      </div>
      <div className="text-orange-400 font-bold text-sm w-10 text-right">{total.toFixed(1)}</div>
    </div>
  );
}
