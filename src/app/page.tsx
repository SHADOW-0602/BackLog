'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { createClient } from '@/lib/supabase'
import { useTheme, type World } from '@/lib/theme'
import { ProductPreview } from '@/components/landing/ProductPreview'
import { WorldArt } from '@/components/landing/WorldArt'

/* The public front door. It is a real landing page, not a sign-in redirect:
 * signed-out visitors see the product and the three Worlds; signed-in students
 * get an Open Today action instead of a sign-up pitch. No pricing, no solutions
 * nav, no logo wall, no invented proof. */

const WORLD_ORDER: World[] = ['campus', 'common-room', 'grand-line']

const WORLD_META: Record<World, { name: string; blurb: string }> = {
  campus: { name: 'Campus', blurb: 'Clean, quiet, default.' },
  'common-room': { name: 'Common Room', blurb: 'Parchment and candlelight.' },
  'grand-line': { name: 'Grand Line', blurb: 'Sea air and a bit of adventure.' },
}

const CAPABILITIES = [
  { name: 'Today', line: 'The next thing to do, not a dashboard.' },
  { name: 'Plan', line: 'Study blocks that fit around classes.' },
  { name: 'Change Radar', line: 'Notices become new dates and moved work.' },
  { name: 'Panic Mode', line: 'A realistic plan for the night before.' },
  { name: 'Papers', line: 'PYQs sorted by topic and marks weight.' },
  { name: 'Assistant', line: 'Answers from your own syllabus, with sources.' },
]

const COLLEGE_INPUTS = [
  {
    name: 'Syllabus PDFs',
    line: 'Upload what your college gives you. Backlog extracts the units and topics.',
  },
  {
    name: 'Previous papers',
    line: 'See which topics carry the most marks before you revise.',
  },
  {
    name: 'Changed notices',
    line: 'Turn a moved date into a new plan in one step.',
  },
]

function BacklogMark({ className = '' }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      className={className}
      aria-hidden="true"
      focusable="false"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect x="4" y="5" width="14" height="16" rx="2" className="fill-secondary stroke-border" strokeWidth="1.5" />
      <rect x="7" y="3" width="14" height="16" rx="2" className="fill-card stroke-primary" strokeWidth="1.5" />
      <path d="M10 8h8M10 11.5h8M10 15h5" fill="none" className="stroke-primary opacity-50" strokeWidth="1.5" />
    </svg>
  )
}

function WorldCard({
  world,
  mode,
  active,
  onSelect,
}: {
  world: World
  mode: 'light' | 'dark'
  active: boolean
  onSelect: (world: World) => void
}) {
  const meta = WORLD_META[world]

  return (
    <button
      type="button"
      onClick={() => onSelect(world)}
      aria-pressed={active}
      className={`group flex min-w-0 flex-col overflow-hidden rounded-lg border text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background ${
        active
          ? 'border-primary ring-2 ring-primary ring-offset-2 ring-offset-background'
          : 'border-border hover:border-primary/40'
      }`}
    >
      <span data-world={world} data-mode={mode} className="flex flex-1 flex-col bg-card">
        <span className="block aspect-[360/220] w-full overflow-hidden bg-secondary">
          <WorldArt world={world} />
        </span>
        <span className="flex flex-1 items-start justify-between gap-3 border-t border-border p-4">
          <span className="min-w-0">
            <span className="block text-sm font-medium text-foreground">{meta.name}</span>
            <span className="mt-0.5 block text-xs text-muted-foreground">{meta.blurb}</span>
          </span>
          <span className={`shrink-0 text-xs font-medium ${active ? 'text-primary' : 'text-muted-foreground'}`}>
            {active ? 'Selected' : 'Preview'}
          </span>
        </span>
      </span>
    </button>
  )
}

export default function HomePage() {
  const { world, mode, setWorld } = useTheme()
  const [mounted, setMounted] = useState(false)
  const [signedIn, setSignedIn] = useState(false)

  useEffect(() => {
    setMounted(true)
    const supabase = createClient()
    supabase.auth
      .getSession()
      .then(({ data }) => setSignedIn(Boolean(data.session)))
      .catch(() => {
        /* The landing page does not depend on auth. */
      })
  }, [])

  const startHref = signedIn ? '/today' : '/auth/signup'
  const startLabel = signedIn ? 'Open Today' : 'Start with your syllabus'
  const navStartLabel = signedIn ? 'Open Today' : 'Get started'
  const finalLabel = signedIn ? 'Open Today' : 'Create your account'
  const cardMode = mounted ? mode : 'light'

  return (
    <div className="min-h-screen bg-background text-foreground">
      <a
        href="#main"
        className="fixed left-4 top-4 z-50 inline-flex h-11 -translate-y-24 items-center rounded-md border border-border bg-background px-4 text-sm font-medium text-foreground shadow-2 focus:translate-y-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
      >
        Skip to content
      </a>

      <header className="sticky top-0 z-30 border-b border-border bg-background/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
          <Link
            href="/"
            aria-label="Backlog home"
            className="flex min-w-0 items-center gap-2 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
          >
            <BacklogMark className="h-6 w-6 shrink-0" />
            <span className="display text-xl font-semibold tracking-tight text-foreground">Backlog</span>
          </Link>

          <nav aria-label="Main" className="flex items-center gap-1 sm:gap-3">
            <Link
              href="#how"
              className="hidden h-11 items-center rounded-md px-2 text-sm text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background sm:inline-flex"
            >
              How it works
            </Link>
            <Link
              href="#worlds"
              className="hidden h-11 items-center rounded-md px-2 text-sm text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background sm:inline-flex"
            >
              Worlds
            </Link>
            {!signedIn && (
              <Link
                href="/auth/login"
                className="inline-flex h-11 items-center rounded-md px-2 text-sm text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
              >
                Sign in
              </Link>
            )}
            <Link
              href={startHref}
              className="inline-flex h-11 items-center rounded-md px-3 text-sm font-medium text-primary transition-colors hover:text-primary/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
            >
              {navStartLabel}
            </Link>
          </nav>
        </div>
      </header>

      <main id="main" tabIndex={-1}>
        <section aria-labelledby="hero-heading" className="border-b border-border">
          <div className="mx-auto grid max-w-6xl gap-12 px-4 py-14 sm:px-6 sm:py-16 lg:px-8 lg:py-20 xl:grid-cols-12 xl:items-center xl:gap-10">
            <div className="min-w-0 xl:col-span-6">
              <h1
                id="hero-heading"
                className="display min-h-[3.36em] break-words text-4xl font-semibold leading-[1.12] tracking-tight text-foreground text-balance sm:min-h-[2.24em] sm:text-5xl sm:leading-[1.12] lg:text-[3.5rem] lg:leading-[1.12]"
              >
                Your semester changes.
                <br className="hidden sm:block" /> Your plan keeps up.
              </h1>
              <p className="mt-5 max-w-md text-base text-muted-foreground text-pretty sm:text-lg">
                An academic copilot for college students.
              </p>
              <div className="mt-7 flex flex-col gap-3 sm:flex-row">
                <Link href={startHref} className="btn-primary h-11 px-5">
                  {startLabel}
                </Link>
                <Link href="#how" className="btn-secondary h-11 px-5">
                  See how it works
                </Link>
              </div>
            </div>

            <div className="min-w-0 xl:col-span-6">
              <ProductPreview />
            </div>
          </div>
        </section>

        <section id="how" aria-labelledby="how-heading" className="scroll-mt-20 border-b border-border">
          <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 sm:px-6 sm:py-20 lg:grid-cols-12 lg:items-center lg:px-8">
            <div className="min-w-0 lg:col-span-5">
              <h2
                id="how-heading"
                className="display break-words text-3xl font-semibold tracking-tight text-foreground text-balance sm:text-4xl"
              >
                The plan survives the week.
              </h2>
              <p className="mt-4 max-w-md text-base text-muted-foreground text-pretty">
                Classes move. Notices change. Backlog replans around them, so the work still fits.
              </p>
            </div>

            <div className="min-w-0 lg:col-span-7">
              <div className="overflow-hidden rounded-lg border border-border bg-card shadow-1">
                <div className="flex items-center justify-between gap-3 border-b border-border px-5 py-4">
                  <p className="text-sm font-medium text-foreground">Change Radar</p>
                  <p className="text-xs text-muted-foreground">Notice</p>
                </div>
                <div className="space-y-4 p-5">
                  <p className="text-sm text-foreground">“Internal assessment moved to Friday.”</p>
                  <p className="text-xs text-muted-foreground">
                    Data Structures, Unit 3. Detected from a department notice.
                  </p>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="rounded-md bg-secondary p-3">
                      <p className="text-xs text-muted-foreground">Before</p>
                      <p className="mt-1 text-sm text-foreground">Thu, 4:00 pm</p>
                    </div>
                    <div className="rounded-md bg-primary/5 p-3">
                      <p className="text-xs text-muted-foreground">After</p>
                      <p className="mt-1 text-sm font-medium text-foreground">Fri, 10:00 am</p>
                    </div>
                  </div>
                  <div className="flex items-center justify-between gap-3 border-t border-border pt-3">
                    <p className="text-xs text-muted-foreground">Two study blocks moved.</p>
                    <p className="text-xs font-medium text-primary">Replanned</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section aria-labelledby="one-place-heading" className="border-b border-border">
          <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 sm:px-6 sm:py-20 lg:grid-cols-12 lg:px-8">
            <div className="min-w-0 lg:col-span-5">
              <h2
                id="one-place-heading"
                className="display break-words text-3xl font-semibold tracking-tight text-foreground text-balance sm:text-4xl"
              >
                One place for the whole mess.
              </h2>
              <p className="mt-4 max-w-md text-base text-muted-foreground text-pretty">
                Today, Plan, Change Radar, and the rest, all reading the same semester.
              </p>
            </div>

            <div className="min-w-0 lg:col-span-7">
              <dl className="divide-y divide-border border-y border-border">
                {CAPABILITIES.map((item) => (
                  <div key={item.name} className="grid gap-1 py-4 sm:grid-cols-[10rem_minmax(0,1fr)] sm:gap-6">
                    <dt className="text-sm font-medium text-foreground">{item.name}</dt>
                    <dd className="text-sm text-muted-foreground">{item.line}</dd>
                  </div>
                ))}
              </dl>
            </div>
          </div>
        </section>

        <section id="worlds" aria-labelledby="worlds-heading" className="scroll-mt-20 border-b border-border">
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
            <div className="max-w-2xl">
              <h2
                id="worlds-heading"
                className="display break-words text-3xl font-semibold tracking-tight text-foreground text-balance sm:text-4xl"
              >
                Pick the world you study in.
              </h2>
              <p className="mt-4 text-base text-muted-foreground text-pretty">
                Same work, three moods. Switch any time; nothing moves.
              </p>
            </div>

            <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
              {WORLD_ORDER.map((item) => (
                <WorldCard
                  key={item}
                  world={item}
                  mode={cardMode}
                  active={mounted && world === item}
                  onSelect={setWorld}
                />
              ))}
            </div>

            <p className="mt-3 text-xs text-muted-foreground">Saved on this device. Your work does not change.</p>
          </div>
        </section>

        <section aria-labelledby="college-heading" className="border-b border-border">
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
            <div className="max-w-2xl">
              <h2
                id="college-heading"
                className="display break-words text-3xl font-semibold tracking-tight text-foreground text-balance sm:text-4xl"
              >
                College Life
              </h2>
              <p className="mt-4 text-base text-muted-foreground text-pretty">
                Syllabus PDFs, PYQs, internals, and notices that arrive at 11pm.
              </p>
            </div>

            <div className="mt-8 grid gap-6 sm:grid-cols-3">
              {COLLEGE_INPUTS.map((item) => (
                <div key={item.name} className="border-t border-border pt-4">
                  <h3 className="text-sm font-medium text-foreground">{item.name}</h3>
                  <p className="mt-2 text-sm text-muted-foreground text-pretty">{item.line}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section aria-labelledby="library-heading" className="border-b border-border">
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
            <div className="max-w-2xl">
              <h2
                id="library-heading"
                className="display break-words text-3xl font-semibold tracking-tight text-foreground text-balance sm:text-4xl"
              >
                Central library
              </h2>
              <p className="mt-4 text-base text-muted-foreground text-pretty">
                Publicly viewable syllabi, past papers, and shared notes across courses.
                No account required to browse.
              </p>
            </div>
            <div className="mt-8 grid gap-4 sm:grid-cols-3 lg:grid-cols-4">
              <div className="card-base p-4">
                <h3 className="text-sm font-medium text-foreground">CS201 — Data Structures</h3>
                <p className="mt-1 text-xs text-muted-foreground">Syllabus • 14 units • 42 topics</p>
              </div>
              <div className="card-base p-4">
                <h3 className="text-sm font-medium text-foreground">MA101 — Calculus I</h3>
                <p className="mt-1 text-xs text-muted-foreground">Syllabus • 12 units • 38 topics</p>
              </div>
              <div className="card-base p-4">
                <h3 className="text-sm font-medium text-foreground">PH101 — Physics I</h3>
                <p className="mt-1 text-xs text-muted-foreground">Syllabus • 10 units • 31 topics</p>
              </div>
              <div className="card-base p-4">
                <h3 className="text-sm font-medium text-foreground">EC201 — Microeconomics</h3>
                <p className="mt-1 text-xs text-muted-foreground">Syllabus • 11 units • 35 topics</p>
              </div>
            </div>
          </div>
        </section>

        <section aria-labelledby="start-heading">
          <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-16 sm:flex-row sm:items-end sm:justify-between sm:px-6 sm:py-20 lg:px-8">
            <div className="min-w-0 max-w-xl">
              <h2
                id="start-heading"
                className="display break-words text-3xl font-semibold tracking-tight text-foreground text-balance sm:text-4xl"
              >
                Start with your syllabus.
              </h2>
              <p className="mt-3 text-base text-muted-foreground text-pretty">
                Create an account, add one subject, and see the plan.
              </p>
            </div>
            <div className="flex shrink-0 flex-col gap-3 sm:flex-row">
              <Link href={startHref} className="btn-primary h-11 px-5">
                {finalLabel}
              </Link>
              {!signedIn && (
                <Link href="/auth/login" className="btn-secondary h-11 px-5">
                  Sign in
                </Link>
              )}
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <div className="min-w-0">
            <p className="display text-lg font-semibold tracking-tight text-foreground">Backlog</p>
            <p className="mt-1 text-xs text-muted-foreground">An academic copilot for college students.</p>
          </div>
          <nav aria-label="Footer" className="flex flex-wrap gap-x-4 gap-y-1 text-xs">
            <Link
              href="#how"
              className="inline-flex min-h-[44px] items-center text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
            >
              How it works
            </Link>
            <Link
              href="#worlds"
              className="inline-flex min-h-[44px] items-center text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
            >
              Worlds
            </Link>
            <Link
              href="/auth/login"
              className="inline-flex min-h-[44px] items-center text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
            >
              Sign in
            </Link>
            <Link
              href="/auth/signup"
              className="inline-flex min-h-[44px] items-center text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
            >
              Create account
            </Link>
          </nav>
        </div>
        <div className="mx-auto max-w-6xl px-4 pb-8 sm:px-6 lg:px-8">
          <p className="text-xs text-muted-foreground">
            Themes are inspired by fantasy and adventure stories. Not affiliated with any franchise.
          </p>
        </div>
      </footer>
    </div>
  )
}
