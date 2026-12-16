"use client";

import { useState } from "react";

import { useLeagueOptional } from "@/components/LeagueProvider";
import { clubInitials, clubLogoSrc } from "@/lib/clubLogos";

type Props = {
  club: string;
  /** Liga da linha (clubes homônimos entre ligas); padrão = liga da página. */
  league?: string | null;
  size?: number;
  className?: string;
  /** Escudo de outra origem (ex.: o outro site SADA nos similares do PDF). */
  src?: string;
};

export function ClubLogo({ club, league, size = 18, className = "", src: srcOverride }: Props) {
  const [failed, setFailed] = useState(false);
  const pageLeague = useLeagueOptional()?.leagueId;
  const src = srcOverride ?? clubLogoSrc(club, league ?? pageLeague);

  return (
    <span
      className={`club-logo ${className}`.trim()}
      style={{ width: size, height: size, ["--club-logo-size" as string]: `${size}px` }}
      aria-hidden
    >
      {!failed ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={src} alt="" loading="lazy" onError={() => setFailed(true)} />
      ) : (
        <span className="club-logo-fallback">{clubInitials(club)}</span>
      )}
    </span>
  );
}
