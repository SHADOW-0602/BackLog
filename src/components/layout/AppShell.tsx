'use client'

import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'
import { createClient } from '@/lib/supabase'
import { useTheme } from '@/lib/theme'
import { NAV_ITEMS, NavIcon } from './navItems'

/* Phone first. Bottom tab bar under lg; sidebar from lg up. Both use the same
 * NAV_ITEMS, so they cannot drift. Nothing here is corporate: no mega-menu, no
 * product/pricing links, no sales CTA. */

function SunMoonIcon() {
  return (
    <svg className="h-4 w-4 shrink-0" fill="none" stroke="currentColor" strokeWidth={1.75}
      strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24" aria-hidden>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 3a9 9 0 010 18z" fill="currentColor" stroke="none" />
    </svg>
  )
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname()
  const router = useRouter()
  const { mode, toggleMode } = useTheme()
  const [usernname, setUsername] = useState<string | null>(null)

  useEffect(() => {
    const supabase = createClient()
    supabase.auth.getSession().then(async ({ data }) => {
      if (!data.session) {
        router.replace('/auth/login')
        return
      }
      setUsername(data.session.user.email ?? null)
    })
  }, [router])

  function isActive(href: string) {
    if (href === '/today') return pathname === '/today'
    return pathname === href || pathname.startsWith(href + '/')
  }

  return (
    <div className="min-h-screen bg-background pb-20 lg:pb-0">
      {/* Desktop sidebar */}
      <aside className="hidden lg:flex fixed inset-y-0 left-0 w-60 flex-col border-r border-border bg-card">
        <div className="h-16 flex items-center px-6 border-b border-border">
          <span className="display text-xl font-bold tracking-tight text-foreground">Backlog</span>
        </div>
        <nav className="flex-1 p-3 space-y-0.5" aria-label="Main">
          {NAV_ITEMS.map(item => (
            <Link
              key={item.href}
              href={item.href}
              aria-current={isActive(item.href) ? 'page' : undefined}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${
                isActive(item.href)
                  ? 'bg-primary text-primary-foreground'
                  : 'text-muted-foreground hover:text-foreground hover:bg-accent'
              }`}
            >
              <NavIcon name={item.icon} />
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="p-3 border-t border-border space-y-2">
          <button onClick={toggleMode} className="btn-ghost w-full justify-start gap-3 text-sm">
            <SunMoonIcon />
            {mode === 'dark' ? 'Light mode' : 'Dark mode'}
          </button>
          <p className="px-3 text-xs text-muted-foreground truncate">{usernname}</p>
        </div>
      </aside>

      {/* Mobile header */}
      <header className="lg:hidden sticky top-0 z-40 border-b border-border bg-background/95 backdrop-blur">
        <div className="flex h-14 items-center justify-between px-4">
          <span className="display text-lg font-bold tracking-tight">Backlog</span>
          <button onClick={toggleMode} aria-label="Toggle dark mode" className="p-2 rounded-md text-muted-foreground hover:text-foreground hover:bg-accent">
            <SunMoonIcon />
          </button>
        </div>
      </header>

      {/* Content */}
      <div className="lg:pl-60">
        <main className="px-4 sm:px-6 py-5 sm:py-6">{children}</main>
      </div>

      {/* Mobile bottom tab bar */}
      <nav
        aria-label="Main"
        className="lg:hidden fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/95 backdrop-blur"
      >
        <ul className="flex h-16 items-stretch">
          {NAV_ITEMS.map(item => (
            <li key={item.href} className="flex-1">
              <Link
                href={item.href}
                aria-current={isActive(item.href) ? 'page' : undefined}
                className={`flex h-full flex-col items-center justify-center gap-0.5 text-xs font-medium transition-colors ${
                  isActive(item.href) ? 'text-primary' : 'text-muted-foreground'
                }`}
              >
                <NavIcon name={item.icon} />
                {item.label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  )
}