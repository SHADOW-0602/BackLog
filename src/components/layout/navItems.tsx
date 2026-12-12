/* The five nav destinations. Bottom tab bar on mobile, sidebar on desktop —
 * same order, same labels, same icons, so the two never disagree.
 * Groups is deliberately absent: it is P2 in the project plan and out of scope
 * for this pass (decision D2 in docs/redesign-audit.md). */

export interface NavItem {
  href: string
  label: string
  icon: string
}

export const NAV_ITEMS: NavItem[] = [
  { href: '/today', label: 'Today', icon: 'today' },
  { href: '/catch-up', label: 'Catch up', icon: 'backlog' },
  { href: '/plan', label: 'Plan', icon: 'plan' },
  { href: '/focus', label: 'Focus', icon: 'focus' },
  { href: '/me', label: 'Me', icon: 'me' },
]

/* Original inline SVG — no third-party icon set, no franchise art.
 * Stroke-based, 1.75px, sized by the parent's font size. */
export function NavIcon({ name, className = '' }: { name: string; className?: string }) {
  const common = {
    className: `h-5 w-5 ${className}`,
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.75,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    viewBox: "0 0 24 24",
    "aria-hidden": true,
  }

  switch (name) {
    case "today":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" />
        </svg>
      )
    case "backlog":
      return (
        <svg {...common}>
          <path d="M4 6h16M4 12h10M4 18h13" />
          <circle cx="19" cy="17" r="2.5" />
        </svg>
      )
    case "plan":
      return (
        <svg {...common}>
          <rect x="3" y="4.5" width="18" height="16" rx="2" />
          <path d="M3 9.5h18M8 3v3M16 3v3" />
        </svg>
      )
    case "focus":
      return (
        <svg {...common}>
          <circle cx="12" cy="12" r="9" />
          <circle cx="12" cy="12" r="4" />
          <path d="M12 3v2.5M12 18.5V21M3 12h2.5M18.5 12H21" />
        </svg>
      )
    case "me":
      return (
        <svg {...common}>
          <circle cx="12" cy="8" r="3.5" />
          <path d="M4.5 20c1.5-3.5 4.5-5 7.5-5s6 1.5 7.5 5" />
        </svg>
      )
    default:
      return <svg {...common} />
  }
}