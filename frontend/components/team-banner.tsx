"use client";

import Image from "next/image";

import { cn } from "@/lib/utils";

const TEAM_MEMBERS = [
  "Alexander Mandt",
  "Danil Efimov",
  "Maxime Buck",
  "Desheng Hu",
  "Kent Umut",
  "Siméon Nieuwenhuys",
];

type TeamBannerProps = {
  className?: string;
  label?: string;
  avatarSrc?: string;
};

export function TeamBanner({
  className,
  label = "The Overflows @ VisCon",
  avatarSrc = "/warrior.png",
}: TeamBannerProps) {
  const marqueeItems = [...TEAM_MEMBERS, ...TEAM_MEMBERS];

  return (
    <div className={cn("flex w-full flex-col items-center gap-3", className)}>
      <p className="text-xs uppercase tracking-[0.5em] text-red-600">{label}</p>
      <div className="w-full overflow-hidden rounded-full border border-neutral-800 bg-black/30">
        <div
          className="flex min-w-max items-center gap-6 py-3 text-xs uppercase tracking-[0.4em] text-neutral-300 animate-marquee"
          style={{
            animationDuration: "80s",
            animationIterationCount: "infinite",
            animationTimingFunction: "linear",
          }}
        >
          {marqueeItems.map((member, index) => (
            <div key={`${member}-${index}`} className="flex items-center gap-3 pr-6">
              <div
                className="h-5 w-5 rounded-md"
                style={{
                  backgroundColor: "#dc2626", // tailwind red-600
                  WebkitMaskImage: `url(${avatarSrc})`,
                  maskImage: `url(${avatarSrc})`,
                  WebkitMaskSize: "cover",
                  maskSize: "cover",
                  WebkitMaskPosition: "center",
                  maskPosition: "center",
                  WebkitMaskRepeat: "no-repeat",
                  maskRepeat: "no-repeat",
                }}
                aria-label={`${member} avatar`}
              />
              <span>{member}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
