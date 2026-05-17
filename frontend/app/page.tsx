"use client";

import Link from "next/link";
import { useState } from "react";
import { Slider } from "@/components/ui/slider";

const ERA_DATA = [
  { year: 1946, label: "Pre-shot clock", pace: 75, scoring: 80, threePct: 0 },
  { year: 1960, label: "Russell era", pace: 120, scoring: 115, threePct: 0 },
  { year: 1975, label: "ABA merger era", pace: 108, scoring: 105, threePct: 0 },
  { year: 1985, label: "Magic-Bird-Jordan", pace: 100, scoring: 109, threePct: 5 },
  { year: 1995, label: "Low-pace era", pace: 92, scoring: 98, threePct: 15 },
  { year: 2010, label: "Analytics dawn", pace: 94, scoring: 100, threePct: 22 },
  { year: 2020, label: "3-point revolution", pace: 100, scoring: 113, threePct: 39 },
];

const NAV_CARDS = [
  {
    href: "/players",
    emoji: "👤",
    title: "Players",
    desc: "80 seasons of NBA history, era-adjusted stats, shot charts & contract value",
  },
  {
    href: "/teams",
    emoji: "🏟️",
    title: "Teams",
    desc: "30 franchises with dynamic team themes, salary cap, and lineup analysis",
  },
  {
    href: "/goat",
    emoji: "🐐",
    title: "GOAT Debate",
    desc: "Data-driven GOAT ranking with 5 dimensions. Adjust weights & see who wins",
  },
  {
    href: "/lineup",
    emoji: "⭐",
    title: "Lineup Optimizer",
    desc: "Best 5-man lineups in NBA history via simulated annealing",
  },
];

export default function HomePage() {
  const [eraIdx, setEraIdx] = useState(ERA_DATA.length - 1);
  const era = ERA_DATA[eraIdx];

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 space-y-16">
      {/* Hero */}
      <section className="text-center space-y-4">
        <div className="inline-block px-3 py-1 rounded-full bg-orange-500/10 text-orange-400 text-sm font-medium mb-2">
          2024–25 Season Live
        </div>
        <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight">
          NBA Intelligence
        </h1>
        <p className="text-lg text-white/60 max-w-2xl mx-auto">
          Piattaforma analitica completa dal 1946 a oggi. Era-adjusted stats, 3 modelli ML,
          GOAT score composito, shot charts interattivi, lineup optimizer.
        </p>
        <div className="flex gap-3 justify-center flex-wrap">
          <Link
            href="/players"
            className="px-6 py-2.5 rounded-lg bg-orange-500 text-white font-semibold hover:bg-orange-600 transition-colors"
          >
            Explore Players
          </Link>
          <Link
            href="/goat"
            className="px-6 py-2.5 rounded-lg border border-white/20 text-white font-semibold hover:bg-white/10 transition-colors"
          >
            GOAT Rankings
          </Link>
        </div>
      </section>

      {/* Nav Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {NAV_CARDS.map((card) => (
          <Link
            key={card.href}
            href={card.href}
            className="group p-5 rounded-xl border border-white/10 bg-white/5 hover:bg-white/10 hover:border-orange-500/50 transition-all duration-300"
          >
            <div className="text-3xl mb-3">{card.emoji}</div>
            <h3 className="text-lg font-bold mb-1 group-hover:text-orange-400 transition-colors">
              {card.title}
            </h3>
            <p className="text-sm text-white/50">{card.desc}</p>
          </Link>
        ))}
      </section>

      {/* Era Timeline */}
      <section className="rounded-xl border border-white/10 bg-white/5 p-6 space-y-6">
        <div>
          <h2 className="text-xl font-bold mb-1">Era Timeline</h2>
          <p className="text-sm text-white/50">Come è cambiato il basket NBA dal 1946 a oggi</p>
        </div>

        <Slider
          min={0}
          max={ERA_DATA.length - 1}
          step={1}
          value={[eraIdx]}
          onValueChange={(v) => setEraIdx(Array.isArray(v) ? v[0] : v)}
          className="w-full"
        />

        <div className="flex justify-between text-xs text-white/30">
          {ERA_DATA.map((e, i) => (
            <span key={i} className={i === eraIdx ? "text-orange-400 font-medium" : ""}>{e.year}</span>
          ))}
        </div>

        <div className="grid grid-cols-3 gap-4 mt-2">
          <div className="rounded-lg bg-white/5 p-4 text-center">
            <div className="text-2xl font-bold text-orange-400">{era.pace}</div>
            <div className="text-xs text-white/50 mt-1">Possessions/48min</div>
          </div>
          <div className="rounded-lg bg-white/5 p-4 text-center">
            <div className="text-2xl font-bold text-blue-400">{era.scoring}</div>
            <div className="text-xs text-white/50 mt-1">Points/game (league avg)</div>
          </div>
          <div className="rounded-lg bg-white/5 p-4 text-center">
            <div className="text-2xl font-bold text-green-400">{era.threePct}%</div>
            <div className="text-xs text-white/50 mt-1">3-point attempt rate</div>
          </div>
        </div>

        <div className="text-center">
          <span className="text-sm font-medium px-3 py-1 rounded-full bg-white/10">{era.label}</span>
        </div>
      </section>

      {/* Stats highlights */}
      <section className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { val: "80+", label: "Seasons covered" },
          { val: "~32K", label: "Player-seasons" },
          { val: "3", label: "ML models" },
          { val: "5", label: "GOAT dimensions" },
        ].map((s) => (
          <div key={s.label} className="text-center p-4 rounded-xl border border-white/10">
            <div className="text-3xl font-extrabold text-orange-400">{s.val}</div>
            <div className="text-xs text-white/50 mt-1">{s.label}</div>
          </div>
        ))}
      </section>
    </div>
  );
}
