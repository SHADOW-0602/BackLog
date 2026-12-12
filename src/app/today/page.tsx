'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { api } from '@/lib/api'
import { AppShell } from '@/components/layout/AppShell'

interface Task {
  id: string
  subject_id: string
  title: string
  start_at: string
  end_at: string
  duration_hours: number
  priority: number
  status: string
}

interface Event {
  id: string
  subject_id: string
  title: string
  date: string
  event_type: string
}

/* "What should I do now?" — one card, thin progress, three deadlines.
 * Deliberately not a SaaS KPI strip with four numbers and a chart. */

function fmtDay(iso: string) {
  const d = new Date(iso)
  const today = new Date()
  const tomorrow = new Date(today)
  tomorrow.setDate(tomorrow.getDate() + 1)
  if (d.toDateString() === today.toDateString()) return 'Today'
  if (d.toDateString() === tomorrow.toDateString()) return 'Tomorrow'
  return d.toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' })
}

export default function TodayPage() {
  const [task, setTask] = useState<Task | null>(null)
  const [events, setEvents] = useState<Event[]>([])
  const [totalTasks, setTotalTasks] = useState(0)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function load() {
      try {
        const [tasks, evs] = await Promise.all([
          api.planner.tasks.list(),
          api.planner.events.list(),
        ])
        setTotalTasks(tasks.length)
        setEvents(evs.slice(0, 3))
        const next = tasks.find(t => t.status !== 'completed') ?? tasks[0] ?? null
        setTask(next)
      } catch (err) {
        console.error('Failed to load today:', err)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6">
        <div>
          <h1 className="display text-2xl font-bold tracking-tight text-foreground">Today</h1>
          <p className="text-sm text-muted-foreground mt-0.5">What should you do now?</p>
        </div>

        {loading ? (
          <div className="card-base p-8 text-center text-muted-foreground">Loading...</div>
        ) : task ? (
          /* The one card. Biggest thing on the screen, one action. */
          <div className="card-base p-6 shadow-2">
            <p className="text-xs text-muted-foreground mb-3">Next up</p>
            <h2 className="text-xl font-semibold text-foreground mb-3">{task.title}</h2>
            <p className="text-sm text-muted-foreground mb-5">
              {task.duration_hours}h · {fmtDay(task.start_at)} · priority {task.priority}
            </p>
            <Link href="/focus" className="btn-primary">
              Start
            </Link>
          </div>
        ) : (
          <div className="card-base p-8 text-center">
            <p className="text-muted-foreground mb-4">Nothing planned yet.</p>
            <Link href="/dashboard" className="btn-primary">Add your first assignment</Link>
          </div>
        )}

        {/* Thin progress strip. Not four stat cards. */}
        <div className="flex items-center gap-6 text-sm">
          <div>
            <span className="font-semibold text-foreground">{totalTasks}</span>
            <span className="text-muted-foreground ml-1">tasks left</span>
          </div>
          <div>
            <span className="font-semibold text-foreground">—</span>
            <span className="text-muted-foreground ml-1">day streak</span>
          </div>
        </div>

        {/* Upcoming deadlines, max 3 */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-medium text-foreground">Coming up</h3>
            <Link href="/plan" className="text-sm text-primary hover:underline">See all</Link>
          </div>
          {events.length === 0 ? (
            <div className="card-base p-5 text-sm text-muted-foreground">Nothing here yet. Add your first assignment.</div>
          ) : (
            <ul className="space-y-2">
              {events.map(ev => (
                <li key={ev.id} className="card-base flex items-center justify-between p-4">
                  <span className="text-sm font-medium text-foreground">{ev.title}</span>
                  <span className="text-xs text-muted-foreground">
                    {fmtDay(ev.date)} · {ev.event_type}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </AppShell>
  )
}