'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { createClient } from '@/lib/supabase'
import { api } from '@/lib/api'

interface Subject {
  id: string
  name: string
  code: string | null
  semester: string | null
  credits: number | null
  is_active: boolean
  created_at: string
}

export default function DashboardPage() {
  const router = useRouter()
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [loading, setLoading] = useState(true)
  const [user, setUser] = useState<{ email: string; full_name?: string } | null>(null)

  useEffect(() => {
    async function loadData() {
      const supabase = createClient()
      const { data: { session } } = await supabase.auth.getSession()

      if (!session) {
        router.push('/auth/login')
        return
      }

      setUser({ email: session.user.email || '', full_name: session.user.user_metadata?.full_name })

      try {
        const subjectsData = await api.subjects.list()
        setSubjects(subjectsData)
      } catch (err) {
        console.error('Failed to load subjects:', err)
      } finally {
        setLoading(false)
      }
    }

    loadData()
  }, [router])

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-pulse text-muted-foreground">Loading...</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Top Nav */}
      <header className="border-b border-border bg-background/95 backdrop-blur sticky top-0 z-40">
        <div className="container-backlog flex h-16 items-center justify-between">
          <Link href="/dashboard" className="flex items-center gap-2 font-medium text-foreground">
            <span className="text-xl font-bold tracking-tight">Backlog</span>
          </Link>
          <div className="flex items-center gap-4">
            <span className="text-sm text-muted-foreground hidden sm:block">
              {user?.full_name || user?.email}
            </span>
            <button
              onClick={async () => {
                const supabase = createClient()
                await supabase.auth.signOut()
                router.push('/auth/login')
                router.refresh()
              }}
              className="btn-ghost text-sm"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>

      <div className="flex">
        {/* Sidebar */}
        <aside className="w-64 border-r border-border bg-card min-h-[calc(100vh-4rem)] hidden lg:block">
          <nav className="p-4 space-y-1" aria-label="Main navigation">
            <Link
              href="/dashboard"
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-primary bg-primary/10"
            >
              Dashboard
            </Link>
            <Link
              href="/subjects"
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
            >
              Subjects
            </Link>
            <Link
              href="/documents"
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
            >
              Documents
            </Link>
            <Link
              href="/planner"
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
            >
              Planner
            </Link>
            <Link
              href="/assistant"
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
            >
              Assistant
            </Link>
            <Link
              href="/change-radar"
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
            >
              Change Radar
            </Link>
            <Link
              href="/panic-mode"
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
            >
              Panic Mode
            </Link>
            <Link
              href="/papers"
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
            >
              PYQ Heatmap
            </Link>
            <Link
              href="/settings"
              className="flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
            >
              Settings
            </Link>
          </nav>
        </aside>

        {/* Main Content */}
        <main className="flex-1 p-6 lg:p-8">
          <div className="mb-8">
            <h1 className="text-3xl font-bold tracking-tight text-foreground">
              Dashboard
            </h1>
            <p className="text-muted-foreground mt-1">
              Your semester at a glance. {subjects.length} subject{subjects.length !== 1 ? 's' : ''} active.
            </p>
          </div>

          {/* Quick Stats */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            <div className="card-base p-6">
              <div className="text-3xl font-bold text-foreground">{subjects.length}</div>
              <div className="text-sm text-muted-foreground mt-1">Active Subjects</div>
            </div>
            <div className="card-base p-6">
              <div className="text-3xl font-bold text-foreground">—</div>
              <div className="text-sm text-muted-foreground mt-1">Upcoming Exams</div>
            </div>
            <div className="card-base p-6">
              <div className="text-3xl font-bold text-foreground">—</div>
              <div className="text-sm text-muted-foreground mt-1">Tasks This Week</div>
            </div>
            <div className="card-base p-6">
              <div className="text-3xl font-bold text-foreground">—</div>
              <div className="text-sm text-muted-foreground mt-1">Study Hours Left</div>
            </div>
          </div>

          {/* Subjects */}
          <div className="card-base">
            <div className="p-6 border-b border-border flex items-center justify-between">
              <h2 className="text-lg font-semibold text-foreground">Your Subjects</h2>
              <Link href="/subjects/new" className="btn-primary text-sm">
                Add Subject
              </Link>
            </div>

            {subjects.length === 0 ? (
              <div className="p-12 text-center">
                <div className="text-muted-foreground mb-4">No subjects yet</div>
                <p className="text-sm text-muted-foreground mb-6">
                  Add your first subject to start building your semester plan.
                </p>
                <Link href="/subjects/new" className="btn-primary">
                  Add Subject
                </Link>
              </div>
            ) : (
              <div className="divide-y divide-border">
                {subjects.map(subject => (
                  <Link
                    key={subject.id}
                    href={`/subjects/${subject.id}`}
                    className="flex items-center justify-between p-4 hover:bg-accent/50 transition-colors"
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center">
                        <span className="text-primary font-medium">
                          {subject.code?.charAt(0) || subject.name.charAt(0)}
                        </span>
                      </div>
                      <div>
                        <p className="font-medium text-foreground">{subject.name}</p>
                        <p className="text-sm text-muted-foreground">
                          {subject.code && `${subject.code} • `}{subject.semester || 'No semester set'}
                          {subject.credits && ` • ${subject.credits} credits`}
                        </p>
                      </div>
                    </div>
                    <svg className="w-5 h-5 text-muted-foreground" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                    </svg>
                  </Link>
                ))}
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  )
}