'use client'

import Link from 'next/link'
import { AppShell } from '@/components/layout/AppShell'

const COURSE_DATA: Record<
  string,
  {
    name: string
    units: Array<{
      name: string
      topics: Array<{ name: string; pages: number[] }>
    }>
    events: Array<{ title: string; date: string; type: string }>
  }
> = {
  cs201: {
    name: 'CS201 — Data Structures',
    units: [
      {
        name: 'Unit 1 — Arrays and Strings',
        topics: [
          { name: 'Array basics', pages: [1, 2] },
          { name: 'Two-pointer technique', pages: [3, 4] },
          { name: 'String manipulation', pages: [5] },
        ],
      },
      {
        name: 'Unit 2 — Linked Lists',
        topics: [
          { name: 'Singly linked list', pages: [8, 9] },
          { name: 'Doubly linked list', pages: [10] },
          { name: 'Cycle detection', pages: [11] },
        ],
      },
      {
        name: 'Unit 3 — Stacks and Queues',
        topics: [
          { name: 'Stack operations', pages: [14] },
          { name: 'Queue operations', pages: [15] },
          { name: 'Applications', pages: [16] },
        ],
      },
    ],
    events: [
      { title: 'Midterm Exam', date: '22 Dec', type: 'Exam' },
      { title: 'Assignment 1', date: '5 Dec', type: 'Assignment' },
      { title: 'Project Proposal', date: '12 Dec', type: 'Assignment' },
    ],
  },
  ma101: {
    name: 'MA101 — Calculus I',
    units: [
      {
        name: 'Unit 1 — Limits and Continuity',
        topics: [
          { name: 'Limit definition', pages: [1, 2] },
          { name: 'Continuity', pages: [3, 4] },
        ],
      },
      {
        name: 'Unit 2 — Derivatives',
        topics: [
          { name: 'Derivative rules', pages: [7, 8] },
          { name: 'Chain rule', pages: [9] },
          { name: 'Implicit differentiation', pages: [10] },
        ],
      },
    ],
    events: [
      { title: 'Midterm Exam', date: '18 Dec', type: 'Exam' },
      { title: 'Problem Set 3', date: '3 Dec', type: 'Assignment' },
    ],
  },
  ph101: {
    name: 'PH101 — Physics I',
    units: [
      {
        name: 'Unit 1 — Kinematics',
        topics: [
          { name: 'Motion in one dimension', pages: [1, 2] },
          { name: 'Motion in two dimensions', pages: [3, 4] },
        ],
      },
      {
        name: 'Unit 2 — Newton’s Laws',
        topics: [
          { name: 'Force and mass', pages: [7] },
          { name: 'Free-body diagrams', pages: [8, 9] },
        ],
      },
    ],
    events: [
      { title: 'Midterm Exam', date: '15 Dec', type: 'Exam' },
      { title: 'Lab Report 1', date: '1 Dec', type: 'Assignment' },
    ],
  },
  ec201: {
    name: 'EC201 — Microeconomics',
    units: [
      {
        name: 'Unit 1 — Supply and Demand',
        topics: [
          { name: 'Demand curve', pages: [1, 2] },
          { name: 'Supply curve', pages: [3] },
          { name: 'Market equilibrium', pages: [4, 5] },
        ],
      },
      {
        name: 'Unit 2 — Elasticity',
        topics: [
          { name: 'Price elasticity', pages: [8] },
          { name: 'Income elasticity', pages: [9] },
        ],
      },
    ],
    events: [
      { title: 'Midterm Exam', date: '10 Dec', type: 'Exam' },
      { title: 'Problem Set 2', date: '20 Nov', type: 'Assignment' },
    ],
  },
}

export default function CoursePage({ params }: { params: { id: string } }) {
  const course = COURSE_DATA[params.id]

  if (!course) {
    return (
      <AppShell>
        <div className="max-w-4xl py-12">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Course not found</h1>
          <Link href="/library" className="btn-primary mt-4">Back to library</Link>
        </div>
      </AppShell>
    )
  }

  return (
    <AppShell>
      <div className="max-w-4xl">
        <div className="flex items-start justify-between mb-6">
          <div>
            <Link href="/library" className="text-sm text-muted-foreground hover:text-foreground">
              ← Back to library
            </Link>
            <h1 className="text-3xl font-bold tracking-tight text-foreground mt-2">
              {course.name}
            </h1>
            <p className="text-muted-foreground mt-1">
              {course.events.length} upcoming events • {course.units.length} units
            </p>
          </div>
        </div>

        <section className="mb-10">
          <h2 className="text-lg font-semibold text-foreground mb-4">Upcoming events</h2>
          <div className="space-y-3">
            {course.events.map((event, i) => (
              <div key={i} className="p-4 rounded-lg border border-border bg-card">
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="font-medium text-foreground">{event.title}</h3>
                    <p className="text-xs text-muted-foreground">{event.type}</p>
                  </div>
                  <span className="text-sm font-semibold text-primary">{event.date}</span>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section>
          <h2 className="text-lg font-semibold text-foreground mb-4">Units & topics</h2>
          <div className="space-y-4">
            {course.units.map((unit, ui) => (
              <div key={ui} className="rounded-lg border border-border bg-card overflow-hidden">
                <div className="p-4 bg-secondary/50 border-b border-border">
                  <h3 className="font-medium text-foreground">{unit.name}</h3>
                </div>
                <div className="p-4 space-y-2">
                  {unit.topics.map((topic, ti) => (
                    <div
                      key={ti}
                      className="flex items-center gap-2 p-2 rounded-md hover:bg-accent/50 transition-colors"
                    >
                      <span className="text-muted-foreground">{topic.pages.join('–')}</span>
                      <span className="text-sm text-foreground flex-1">{topic.name}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </AppShell>
  )
}
