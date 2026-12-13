import type { World } from '@/lib/theme'

/* Original scene art for the three Worlds. No franchise characters, logos or
 * place names. Every colour comes from the World tokens: the card that holds
 * one of these sets data-world/data-mode, so the same SVG renders in the
 * palette it belongs to while the rest of the page keeps the chosen World. */

export function WorldArt({ world }: { world: World }) {
  switch (world) {
    case 'common-room':
      return <CommonRoomArt />
    case 'grand-line':
      return <GrandLineArt />
    default:
      return <CampusArt />
  }
}

function CampusArt() {
  return (
    <svg
      viewBox="0 0 360 220"
      className="h-full w-full"
      aria-hidden="true"
      focusable="false"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect width="360" height="220" className="fill-secondary" />
      <circle cx="304" cy="48" r="24" className="fill-primary opacity-20" />
      <path d="M62 46c6-5 12-5 18 0M88 58c5-4 10-4 15 0" fill="none" className="stroke-foreground opacity-30" strokeWidth="2" />

      {/* the quad */}
      <path d="M0 178c52-8 90-6 136 2 45 8 90 10 136 2 30-5 58-4 88 2v36H0z" className="fill-card" />
      <path d="M0 194c50-6 94-4 140 2 50 6 92 6 140 0 28-3 54-3 80 1v23H0z" className="fill-primary opacity-10" />
      <path d="M180 178v42" className="stroke-border" strokeWidth="22" />
      <path d="M180 178v42" className="stroke-card" strokeWidth="16" />

      {/* hall */}
      <path d="M118 178V82h124v96" className="fill-card stroke-border" strokeWidth="2" />
      <path d="M132 82 180 58l48 24" fill="none" className="stroke-border" strokeWidth="2" />
      <rect x="148" y="108" width="64" height="70" className="fill-secondary" />
      <rect x="162" y="122" width="36" height="56" className="fill-card stroke-border" strokeWidth="1.5" />
      <circle cx="180" cy="96" r="13" className="fill-card stroke-primary" strokeWidth="2.5" />
      <path d="M180 96V87M180 96l7 4" fill="none" className="stroke-primary" strokeWidth="2" />

      {/* trees and steps */}
      <path d="M58 178v-34" className="stroke-border" strokeWidth="4" />
      <circle cx="58" cy="128" r="22" className="fill-primary opacity-20" />
      <circle cx="76" cy="140" r="15" className="fill-primary opacity-20" />
      <path d="M300 178v-26" className="stroke-border" strokeWidth="3" />
      <circle cx="300" cy="140" r="17" className="fill-primary opacity-20" />
      <path d="M104 178h152M96 186h168M88 194h184" fill="none" className="stroke-border" strokeWidth="3" />
    </svg>
  )
}

function CommonRoomArt() {
  return (
    <svg
      viewBox="0 0 360 220"
      className="h-full w-full"
      aria-hidden="true"
      focusable="false"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect width="360" height="220" className="fill-secondary" />
      <rect y="178" width="360" height="42" className="fill-card" />
      <path d="M0 178h360" fill="none" className="stroke-border" strokeWidth="2" />

      {/* arched window */}
      <path d="M96 178V94c0-34 28-58 62-58s62 24 62 58v84" className="fill-card stroke-border" strokeWidth="2" />
      <path d="M158 36v142M96 96h124" fill="none" className="stroke-border" strokeWidth="2" />
      <circle cx="196" cy="78" r="16" className="fill-primary opacity-20" />
      <path d="M88 178h140" fill="none" className="stroke-border" strokeWidth="4" />

      {/* rug, table, books */}
      <ellipse cx="180" cy="198" rx="104" ry="14" className="fill-primary opacity-10" />
      <path d="M64 174h104" fill="none" className="stroke-border" strokeWidth="4" />
      <path d="M78 174v22M154 174v22" fill="none" className="stroke-border" strokeWidth="3" />
      <rect x="76" y="158" width="28" height="6" rx="1" className="fill-primary" />
      <rect x="80" y="150" width="34" height="7" rx="1" className="fill-card stroke-border" strokeWidth="1.5" />
      <rect x="86" y="142" width="24" height="7" rx="1" className="fill-primary opacity-60" />

      {/* candle */}
      <circle cx="253" cy="104" r="18" className="fill-primary opacity-10" />
      <rect x="246" y="128" width="14" height="46" rx="2" className="fill-card stroke-border" strokeWidth="1.5" />
      <path d="M253 128c-6-8-2-16 0-20 3 6 7 12 0 20z" className="fill-primary" />

      {/* armchair */}
      <path d="M220 178v-30c0-10 8-18 18-18h22c10 0 18 8 18 18v30" className="fill-primary opacity-20 stroke-primary" strokeWidth="2" />
      <path d="M228 160h44" fill="none" className="stroke-primary" strokeWidth="2" />
      <path d="M228 178v10M272 178v10" fill="none" className="stroke-border" strokeWidth="3" />

      {/* shelf */}
      <path d="M300 178V88h36v90" className="fill-card stroke-border" strokeWidth="2" />
      <path d="M306 104h24M306 122h24M306 140h24" fill="none" className="stroke-border" strokeWidth="2" />
      <rect x="309" y="94" width="5" height="10" className="fill-primary" />
      <rect x="316" y="92" width="6" height="12" className="fill-primary opacity-60" />
      <rect x="324" y="96" width="4" height="8" className="fill-primary opacity-40" />
      <rect x="309" y="112" width="6" height="10" className="fill-primary opacity-60" />
      <rect x="317" y="110" width="4" height="12" className="fill-primary" />
      <rect x="323" y="114" width="6" height="8" className="fill-primary opacity-40" />
    </svg>
  )
}

function GrandLineArt() {
  return (
    <svg
      viewBox="0 0 360 220"
      className="h-full w-full"
      aria-hidden="true"
      focusable="false"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect width="360" height="220" className="fill-secondary" />

      {/* sun and clouds */}
      <circle cx="78" cy="54" r="26" className="fill-primary" />
      <circle cx="66" cy="46" r="26" className="fill-secondary" />
      <path d="M118 54c8-11 23-11 31-2 8-9 23-9 31 0 8-6 20-4 27 4" fill="none" className="stroke-card" strokeWidth="6" />

      {/* compass */}
      <circle cx="312" cy="58" r="22" className="fill-card stroke-border" strokeWidth="2" />
      <path d="M312 42v32M296 58h32M302 48l20 20M322 48l-20 20" fill="none" className="stroke-primary opacity-60" strokeWidth="1.5" />

      {/* sea */}
      <path d="M0 158c40-8 80-8 120 0s80 8 120 0 80-8 120 0v62H0z" className="fill-card" />
      <path d="M0 170c30-6 60-6 90 0M120 176c30-6 60-6 90 0M240 170c30-6 60-6 90 0" fill="none" className="stroke-primary opacity-30" strokeWidth="2" />

      {/* island */}
      <path d="M266 158c10-24 30-38 50-38s40 14 50 38z" className="fill-primary opacity-20" />
      <path d="M308 158v-20" fill="none" className="stroke-border" strokeWidth="3" />
      <circle cx="312" cy="128" r="12" className="fill-primary opacity-30" />

      {/* ship */}
      <path d="M94 160h104l-14 20H108z" className="fill-primary" />
      <path d="M104 160h84" fill="none" className="stroke-card" strokeWidth="2" />
      <path d="M150 160V84" fill="none" className="stroke-border" strokeWidth="4" />
      <path d="M154 92c26 6 42 22 46 44h-46z" className="fill-card stroke-border" strokeWidth="2" />
      <path d="M146 96c-20 8-32 22-34 40h34z" className="fill-card stroke-border" strokeWidth="2" />
      <path d="M154 84h24l-8 8 8 8h-24z" className="fill-primary" />

      {/* birds */}
      <path d="M228 42c5-4 10-4 15 0M246 52c4-3 8-3 12 0" fill="none" className="stroke-foreground opacity-30" strokeWidth="2" />
    </svg>
  )
}
