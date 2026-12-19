"use client";

import { weddingConfig } from "@/config/weddingConfig";
import type { Language } from "@/lib/copy";

export function HeroScene({ language }: { language: Language }) {
  const coupleNames = `${weddingConfig.groomName} & ${weddingConfig.brideName}`;

  return (
    <div className="relative h-[100dvh] w-full overflow-hidden bg-[#FAF4EA] opacity-100">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={weddingConfig.assets.animation}
        alt=""
        className="h-[100dvh] w-full object-cover object-center opacity-100"
      />

      <p
        className="pointer-events-none m-0 italic"
        style={{
          position: "absolute",
          top: "19.5%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          whiteSpace: "nowrap",
          fontFamily: "var(--font-playfair-family), 'Playfair Display', Georgia, serif",
          fontSize: "clamp(18px, 5vw, 24px)",
          color: "#8B693C",
        }}
      >
        The Wedding of
      </p>

      <span
        className="pointer-events-none m-0 leading-none"
        style={{
          position: "absolute",
          top: "27.5%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          whiteSpace: "nowrap",
          fontFamily:
            "var(--font-great-vibes-family), var(--font-alex-brush-family), 'Great Vibes', 'Alex Brush', cursive",
          fontSize: "clamp(44px, 11.5vw, 58px)",
          color: "#7A5528",
        }}
      >
        {coupleNames}
      </span>

      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={weddingConfig.assets.coupleCutout}
        alt={coupleNames}
        style={{
          position: "absolute",
          top: "36.5%",
          left: "50%",
          width: "68%",
          transform: "translateX(-50%)",
          pointerEvents: "none",
        }}
      />

      <p
        className={`pointer-events-none m-0 max-w-[88%] text-center text-[0.92rem] leading-relaxed text-[#8B693C] ${
          language === "my" ? "font-padauk" : language === "ja" ? "font-mincho" : "font-playfair"
        }`}
        style={{
          position: "absolute",
          top: "14.2%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          textShadow: "0 1px 8px rgba(255, 248, 236, 0.95)",
          whiteSpace: "nowrap",
        }}
      >
        {weddingConfig.event.heroDateLine[language]}
      </p>
    </div>
  );
}
