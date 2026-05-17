"use client";

import { useState, useRef, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { getPlayerShotChart, type ShotData } from "@/lib/api";
import dynamic from "next/dynamic";

const ShotChartSVG = dynamic(() => import("@/components/court/ShotChartSVG"), { ssr: false });

const SEASONS = ["2024-25", "2023-24", "2022-23", "2021-22", "2020-21"];

export default function ShotChartPage() {
  const [playerInput, setPlayerInput] = useState("");
  const [playerId, setPlayerId] = useState("");
  const [season, setSeason] = useState("2024-25");

  const { data: shots, isLoading, error } = useQuery({
    queryKey: ["shot-chart", playerId, season],
    queryFn: () => getPlayerShotChart(playerId, season),
    enabled: !!playerId,
  });

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 space-y-6">
      <h1 className="text-3xl font-bold">Shot Chart</h1>
      <p className="text-white/50 text-sm">Data available from 1996-97 season onwards.</p>

      {/* Search */}
      <div className="flex gap-2 flex-wrap">
        <input
          value={playerInput}
          onChange={(e) => setPlayerInput(e.target.value)}
          placeholder="Player name or ID (e.g. 2544 for LeBron)"
          className="flex-1 max-w-sm px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm focus:outline-none focus:border-orange-500 text-white placeholder-white/30"
          onKeyDown={(e) => e.key === "Enter" && setPlayerId(playerInput.trim())}
        />
        <select
          value={season}
          onChange={(e) => setSeason(e.target.value)}
          className="px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-sm text-white"
        >
          {SEASONS.map((s) => (
            <option key={s} value={s} className="bg-zinc-900">{s}</option>
          ))}
        </select>
        <button
          onClick={() => setPlayerId(playerInput.trim())}
          className="px-4 py-2 bg-orange-500 rounded-lg text-sm font-semibold hover:bg-orange-600 transition-colors"
        >
          Load
        </button>
      </div>

      {isLoading && <div className="text-white/50 text-center py-20">Loading shot data...</div>}
      {error && (
        <div className="text-red-400 text-center py-10 space-y-2">
          <div>Shot chart data not found.</div>
          <div className="text-sm text-white/40">
            Run <code className="bg-white/10 px-1 rounded">python -m scraper.shot_chart_fetcher</code> first.
          </div>
        </div>
      )}

      {shots && shots.length > 0 && (
        <div className="space-y-4">
          <div className="text-sm text-white/40">{shots.length} shots — {season}</div>
          <ShotChartSVG shots={shots} />
        </div>
      )}

      {!playerId && (
        <div className="text-center py-20 text-white/30 space-y-2">
          <div className="text-4xl">🏀</div>
          <div>Enter a player name or NBA player ID to see their shot chart</div>
        </div>
      )}
    </div>
  );
}
