"use client";

import { useMemo, useState } from "react";
import { type ShotData } from "@/lib/api";

// Coordinate NBA ufficiali in piedi (campo 50×94 ft)
// NBA Stats API usa coordinate in centesimi di piede dal canestro
// X: -250 → 250 (centro è 0), Y: -47 → 900+
const COURT_WIDTH = 500;  // unità NBA
const COURT_HEIGHT = 470; // metà campo (0 → 470)
const SVG_WIDTH = 500;
const SVG_HEIGHT = 470;

const ZONES: { key: string; label: string; filter: (s: ShotData) => boolean }[] = [
  { key: "restricted_area", label: "Restricted Area", filter: (s) => s.SHOT_ZONE_BASIC === "Restricted Area" },
  { key: "paint", label: "In The Paint", filter: (s) => s.SHOT_ZONE_BASIC === "In The Paint (Non-RA)" },
  { key: "midrange", label: "Mid-Range", filter: (s) => s.SHOT_ZONE_BASIC === "Mid-Range" },
  { key: "corner3_left", label: "Left Corner 3", filter: (s) => s.SHOT_ZONE_BASIC === "Left Corner 3" },
  { key: "corner3_right", label: "Right Corner 3", filter: (s) => s.SHOT_ZONE_BASIC === "Right Corner 3" },
  { key: "above_break3", label: "Above Break 3", filter: (s) => s.SHOT_ZONE_BASIC === "Above the Break 3" },
  { key: "backcourt", label: "Backcourt", filter: (s) => s.SHOT_ZONE_BASIC === "Backcourt" },
];

// NBA league average FG% per zona (approssimati 2024-25)
const LEAGUE_AVG: Record<string, number> = {
  restricted_area: 0.63,
  paint: 0.42,
  midrange: 0.44,
  corner3_left: 0.38,
  corner3_right: 0.38,
  above_break3: 0.35,
  backcourt: 0.05,
};

function zoneColor(fgPct: number, leagueAvg: number): string {
  if (fgPct > leagueAvg + 0.05) return "#22c55e";
  if (fgPct < leagueAvg - 0.05) return "#ef4444";
  return "#eab308";
}

function toSvgX(x: number): number {
  return (x + 250) * (SVG_WIDTH / 500);
}
function toSvgY(y: number): number {
  return SVG_HEIGHT - (y + 0) * (SVG_HEIGHT / 470);
}

export default function ShotChartSVG({ shots }: { shots: ShotData[] }) {
  const [tooltip, setTooltip] = useState<{ x: number; y: number; text: string } | null>(null);

  const zoneStats = useMemo(() => {
    return ZONES.map((zone) => {
      const zoneShotFGA = shots.filter(zone.filter);
      const made = zoneShotFGA.filter((s) => s.SHOT_MADE_FLAG === 1).length;
      const attempts = zoneShotFGA.length;
      const fgPct = attempts > 0 ? made / attempts : 0;
      const leagueAvg = LEAGUE_AVG[zone.key] ?? 0.40;
      return { ...zone, fgPct, attempts, leagueAvg, color: attempts > 3 ? zoneColor(fgPct, leagueAvg) : "#6b7280" };
    });
  }, [shots]);

  return (
    <div className="flex flex-col lg:flex-row gap-6">
      <div className="relative" style={{ maxWidth: SVG_WIDTH }}>
        <svg
          viewBox={`0 0 ${SVG_WIDTH} ${SVG_HEIGHT}`}
          width="100%"
          className="rounded-xl border border-white/10 bg-[#1a2744]"
        >
          <CourtLines />
          {shots.slice(0, 2000).map((shot, i) => (
            <circle
              key={i}
              cx={toSvgX(shot.LOC_X)}
              cy={toSvgY(shot.LOC_Y)}
              r={3}
              fill={shot.SHOT_MADE_FLAG === 1 ? "#22c55e" : "#ef444488"}
              opacity={0.7}
              onMouseEnter={(e) => {
                setTooltip({
                  x: e.clientX,
                  y: e.clientY,
                  text: `${shot.ACTION_TYPE} — ${shot.SHOT_DISTANCE}ft — ${shot.SHOT_MADE_FLAG ? "Made" : "Missed"}`,
                });
              }}
              onMouseLeave={() => setTooltip(null)}
              style={{ cursor: "pointer" }}
            />
          ))}
        </svg>
        {tooltip && (
          <div
            className="fixed z-50 px-2 py-1 rounded bg-black/90 text-xs text-white pointer-events-none"
            style={{ left: tooltip.x + 10, top: tooltip.y + 10 }}
          >
            {tooltip.text}
          </div>
        )}
      </div>

      {/* Zone stats table */}
      <div className="flex-1 space-y-2">
        <h3 className="font-semibold text-sm text-white/60">Zone Breakdown</h3>
        <div className="space-y-1.5">
          {zoneStats.map((z) => (
            <div key={z.key} className="flex items-center gap-3 p-2 rounded-lg bg-white/5">
              <div className="w-2 h-2 rounded-full flex-shrink-0" style={{ background: z.color }} />
              <div className="flex-1 text-sm">{z.label}</div>
              <div className="text-right">
                <div className="text-sm font-bold" style={{ color: z.color }}>
                  {z.attempts > 0 ? `${(z.fgPct * 100).toFixed(1)}%` : "—"}
                </div>
                <div className="text-xs text-white/30">
                  {z.attempts > 0 ? `${z.attempts} att · avg ${(z.leagueAvg * 100).toFixed(0)}%` : "no data"}
                </div>
              </div>
            </div>
          ))}
        </div>
        <div className="text-xs text-white/30 mt-2">
          Green = above league avg · Red = below · Gray = &lt;3 attempts
        </div>
      </div>
    </div>
  );
}

function CourtLines() {
  return (
    <g stroke="#4b6ca8" strokeWidth="1.5" fill="none" opacity={0.8}>
      {/* Baseline */}
      <line x1={0} y1={SVG_HEIGHT} x2={SVG_WIDTH} y2={SVG_HEIGHT} />
      {/* Paint */}
      <rect x={170} y={SVG_HEIGHT - 190} width={160} height={190} />
      {/* Free throw circle */}
      <circle cx={250} cy={SVG_HEIGHT - 190} r={60} />
      {/* Restricted area */}
      <path d="M 213 470 A 40 40 0 0 1 287 470" />
      {/* 3-point arc */}
      <path d={`M 30 ${SVG_HEIGHT} A 240 240 0 0 1 470 ${SVG_HEIGHT}`} />
      {/* Corner 3 lines */}
      <line x1={30} y1={SVG_HEIGHT} x2={30} y2={SVG_HEIGHT - 140} />
      <line x1={470} y1={SVG_HEIGHT} x2={470} y2={SVG_HEIGHT - 140} />
      {/* Backboard */}
      <line x1={220} y1={SVG_HEIGHT - 5} x2={280} y2={SVG_HEIGHT - 5} />
      {/* Basket */}
      <circle cx={250} cy={SVG_HEIGHT - 10} r={8} stroke="#F97316" />
    </g>
  );
}
