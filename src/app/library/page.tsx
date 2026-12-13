'use client'

import Link from 'next/link'
import { AppShell } from '@/components/layout/AppShell'

const COURSES = [
  {
    id: 'cs201',
    name: 'CS201 — Data Structures',
    units: 14,
    topics: 42,
    blurb: 'Arrays, linked lists, trees, graphs, sorting, and searching.',
  },
  {
    id: 'ma101',
    name: 'MA101 — Calculus I',
    units: 12,
    topics: 38,
    blurb: 'Limits, derivatives, integrals, and the fundamental theorem.',
  },
  {
    id: 'ph101',
    name: 'PH101 — Physics I',
    units: 10,
    topics: 31,
    blurb: 'Mechanics, motion, forces, energy, and momentum.',
  },
  {
    id: 'ec201',
    name: 'EC201 — Microeconomics',
    units: 11,
    topics: 35,
    blurb: 'Supply and demand, elasticity, consumer and producer theory.',
  },
]

export default function LibraryPage() {
  return (
    <AppShell>
      <div className="max-w-4xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Central library</h1>
          <p className="text-muted-foreground mt-1">
            Publicly viewable syllabi, past papers, and shared notes across courses.
            No account required to browse.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-4">
          {COURSES.map((course) => (
            <Link
              key={course.id}
              href={`/library/${course.id}`}
              className="card-base p-6 hover:bg-accent/50 transition-colors"
            >
              <div className="flex items-start justify-between mb-3">
                <span className="text-xs font-medium text-primary">{course.units} units</span>
                <span className="text-xs font-medium text-muted-foreground">
                  {course.topics} topics
                </span>
              </div>
              <h3 className="text-lg font-semibold text-foreground mb-2">{course.name}</h3>
              <p className="text-sm text-muted-foreground">{course.blurb}</p>
            </Link>
          ))}
        </div>
      </div>
    </AppShell>
  )
}
