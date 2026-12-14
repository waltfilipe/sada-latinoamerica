"use client";

import Link from "next/link";
import { useState } from "react";
import { COUNTRY_CENTER, LATAM_COUNTRIES_GEO, LATAM_VIEWBOX } from "@/lib/latamMap";
import { LATAM_COUNTRIES } from "@/lib/latamHub";
import type { LeagueId } from "@/lib/leagues";

type Props = {
  season: string;
  available: (id: LeagueId) => boolean;
  players: (id: LeagueId) => number | undefined;
  href: (id: LeagueId) => string;
  fmt: (value: number | undefined) => string;
};

const TIER_LABEL = (tier: number) => `${tier}ª divisão`;

/** Mapa da América Latina: países com ligas no SADA ficam clicáveis, os demais em cinza. */
export function HubLatamMap({ season, available, players, href, fmt }: Props) {
  const [selected, setSelected] = useState<string>(LATAM_COUNTRIES[0]?.iso ?? "ARG");
  const [hovered, setHovered] = useState<string | null>(null);
  const withLeagues = new Map(LATAM_COUNTRIES.map((country) => [country.iso, country]));
  const country = withLeagues.get(selected) ?? LATAM_COUNTRIES[0];
  const countryPlayers = country.members.reduce((sum, m) => sum + (players(m.id) ?? 0), 0);
  const hoveredName = hovered ? LATAM_COUNTRIES_GEO.find((c) => c.iso === hovered)?.name : null;

  return (
    <div className="hb-rmap hb-lmap">
      <div className="hb-rmap-stage">
        <svg viewBox={LATAM_VIEWBOX} className="hb-rmap-svg" role="group" aria-label="Mapa da América Latina por país">
          <defs>
            <linearGradient id="hb-rmap-sel" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="rgb(var(--hx-accent-rgb))" stopOpacity="0.95" />
              <stop offset="100%" stopColor="rgb(var(--hx-accent-rgb))" stopOpacity="0.45" />
            </linearGradient>
            <filter id="hb-rmap-glow" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation="6" result="b" />
              <feMerge>
                <feMergeNode in="b" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>
          {LATAM_COUNTRIES_GEO.map((geo) => {
            const active = withLeagues.has(geo.iso);
            const isSel = geo.iso === country.iso;
            return (
              <g
                key={geo.iso}
                className={`hb-rmap-region${active ? "" : " is-off"}${isSel ? " is-sel" : ""}${
                  hovered === geo.iso && active ? " is-hover" : ""
                }`}
                filter={isSel ? "url(#hb-rmap-glow)" : undefined}
                onClick={active ? () => setSelected(geo.iso) : undefined}
                onMouseEnter={() => setHovered(geo.iso)}
                onMouseLeave={() => setHovered(null)}
              >
                <title>{active ? geo.name : `${geo.name} · em breve`}</title>
                <path d={geo.d} />
              </g>
            );
          })}
          {LATAM_COUNTRIES.map((c) => {
            const center = COUNTRY_CENTER[c.iso];
            if (!center) return null;
            const isSel = c.iso === country.iso;
            return (
              <g key={c.iso} className={`hb-rmap-pin${isSel ? " is-sel" : ""}`} transform={`translate(${center[0]} ${center[1]})`}>
                <circle r="9" className="hb-rmap-pin-pulse" />
                <circle r="4.2" />
                <text x="12" y="4" className={`hb-rmap-label${isSel ? " is-sel" : ""}`}>
                  {c.name}
                </text>
              </g>
            );
          })}
          {hoveredName && !withLeagues.has(hovered!) ? (
            <text x="16" y="540" className="hb-rmap-label hb-lmap-hover">
              {hoveredName} · em breve
            </text>
          ) : null}
        </svg>
        <div className="hb-rmap-pills" role="tablist" aria-label="Países">
          {LATAM_COUNTRIES.map((c) => (
            <button
              key={c.iso}
              type="button"
              role="tab"
              aria-selected={c.iso === country.iso}
              className={`hb-rmap-pill${c.iso === country.iso ? " is-sel" : ""}`}
              onClick={() => setSelected(c.iso)}
            >
              {c.name}
              <em>{c.members.length}</em>
            </button>
          ))}
        </div>
      </div>

      <div className="hb-rmap-panel" key={country.iso}>
        <header className="hb-rmap-panel-head">
          <span>{country.confederation}</span>
          <h3>{country.name}</h3>
          <em>
            {country.members.length} {country.members.length === 1 ? "competição" : "competições"} ·{" "}
            {fmt(countryPlayers)} atletas
          </em>
        </header>
        <div className="hb-rmap-grid">
          {country.members.map((member, index) => {
            const ok = available(member.id);
            const count = players(member.id);
            return (
              <Link
                key={member.id}
                href={href(member.id)}
                className={`hb-member${ok ? "" : " hb-member-empty"}`}
                style={{ animationDelay: `${index * 50}ms` }}
                title={ok ? member.name : `${member.name} · sem dados em ${season}`}
              >
                <span className="hb-member-lv">{TIER_LABEL(member.tier)}</span>
                <span className="hb-member-logo">
                  <img src={member.logo} alt="" />
                </span>
                <strong>{member.name}</strong>
                <small>{ok && count ? `${fmt(count)} atletas` : "sem dados"}</small>
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}
