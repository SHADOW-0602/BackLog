'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { createClient } from '@/lib/supabase'

/* Not a marketing page. Signed-out visitors get the one-line pitch and a way
 * in; signed-in students go straight to Today. No product/pricing nav, no
 * footer link columns, no CTA bands — those were the corporate artifacts. */

export default function HomePage() {
  const router = useRouter()
  const [checking, setChecking] = useState(true)

  useEffect(() => {
    const supabase = createClient()
    supabase.auth.getSession().then(({ data }) => {
      if (data.session) router.replace('/today')
      else setChecking(false)
    })
  }, [router])

  if (checking) return <div className="min-h-screen" aria-hidden />

  return (
    <div className="min-h-screen flex flex-col">
      <main className="flex-1 flex items-center justify-center px-6 py-16">
        <div className="w-full max-w-xl text-center">
          <p className="text-sm text-muted-foreground mb-4">Backlog</p>

          <h1 className="display text-4xl sm:text-5xl font-bold tracking-tight text-foreground text-balance">
            Your college changes the plan.
            <br />
            Backlog replans it.
          </h1>

          <p className="mt-5 text-lg text-muted-foreground text-balance">
            An AI study copilot for Indian college students. Upload a syllabus, get a plan you can
            trust, and keep it correct when the schedule changes.
          </p>

          <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-3">
            <Link href="/auth/signup" className="btn-primary w-full sm:w-auto">
              Create your workspace
            </Link>
            <Link href="/auth/login" className="btn-secondary w-full sm:w-auto">
              Sign in
            </Link>
          </div>

          <p className="mt-10 text-xs text-muted-foreground">
            Stay backlog-free.
          </p>
        </div>
      </main>

      <footer className="py-6 text-center text-xs text-muted-foreground">
        Themes are inspired by fantasy and adventure stories. Not affiliated with any franchise.
      </footer>
    </div>
  )
}