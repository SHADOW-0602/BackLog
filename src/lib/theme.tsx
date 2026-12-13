'use client'

/**
 * World + mode state.
 *
 * A World is a full palette/type/radius swap; mode is light|dark. Both are
 * applied to <html> as data attributes so every token in theme/tokens.css
 * re-binds. They are persisted to localStorage (decision D3 — device-only,
 * because account sync would need a migration and an endpoint) and applied by
 * the inline script in <head> *before* first paint so there is no flash of the
 * wrong theme (brief §8).
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react'

export const WORLDS = ['campus', 'common-room', 'grand-line'] as const
export type World = (typeof WORLDS)[number]

export type Mode = 'light' | 'dark'

interface ThemeContextValue {
  world: World
  mode: Mode
  setWorld: (w: World) => void
  setMode: (m: Mode) => void
  toggleMode: () => void
}

const ThemeContext = createContext<ThemeContextValue | null>(null)

const STORAGE_KEY = 'backlog-theme'

const DEFAULTS = { world: 'campus' as World, mode: 'light' as Mode }

function readStored(): { world: World; mode: Mode } {
  if (typeof window === 'undefined') return DEFAULTS
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return { world: DEFAULTS.world, mode: systemMode() }
    const parsed = JSON.parse(raw)
    return {
      world: WORLDS.includes(parsed.world) ? parsed.world : DEFAULTS.world,
      mode: parsed.mode === 'dark' || parsed.mode === 'light' ? parsed.mode : systemMode(),
    }
  } catch {
    return { world: DEFAULTS.world, mode: systemMode() }
  }
}

function systemMode(): Mode {
  if (typeof window === 'undefined' || !window.matchMedia) return 'light'
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

function apply(world: World, mode: Mode) {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  root.setAttribute('data-world', world)
  root.setAttribute('data-mode', mode)
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [{ world, mode }, setState] = useState(readStored)

  // Keep the DOM in sync and persist. Applied on mount and on every change.
  useEffect(() => {
    apply(world, mode)
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ world, mode }))
    } catch {
      /* storage full or blocked — the theme still works for this session */
    }
  }, [world, mode])

  // Follow the OS while the student has not made an explicit choice.
  useEffect(() => {
    if (!window.matchMedia) return
    const mq = window.matchMedia('(prefers-color-scheme: dark)')
    const onChange = (e: MediaQueryListEvent) => {
      let hasExplicit = false
      try {
        hasExplicit = Boolean(window.localStorage.getItem(STORAGE_KEY))
      } catch {
        /* ignore */
      }
      if (!hasExplicit) setState((s) => ({ ...s, mode: e.matches ? 'dark' : 'light' }))
    }
    mq.addEventListener('change', onChange)
    return () => mq.removeEventListener('change', onChange)
  }, [])

  const setWorld = useCallback((w: World) => setState((s) => ({ ...s, world: w })), [])
  const setMode = useCallback((m: Mode) => setState((s) => ({ ...s, mode: m })), [])
  const toggleMode = useCallback(
    () => setState((s) => ({ ...s, mode: s.mode === 'dark' ? 'light' : 'dark' })),
    [],
  )

  const value = useMemo(
    () => ({ world, mode, setWorld, setMode, toggleMode }),
    [world, mode, setWorld, setMode, toggleMode],
  )

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}

export function useTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext)
  if (!ctx) throw new Error('useTheme must be used inside <ThemeProvider>')
  return ctx
}