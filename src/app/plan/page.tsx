'use client'

import Link from 'next/link'

export default function PlanPage() {
  return (
    <div className="min-h-screen bg-background">
      <header className="border-b border-border bg-background/95 backdrop-blur sticky top-0 z-40">
        <div className="container-backlog flex h-16 items-center justify-between">
          <Link href="/dashboard" className="flex items-center gap-2 font-medium text-foreground">
            <span className="text-xl font-bold tracking-tight">Backlog</span>
          </Link>
        </div>
      </header>

      <main className="container-backlog py-8 max-w-4xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Plan</h1>
          <p className="text-muted-foreground mt-1">Your weekly study plan.</p>
        </div>

        <div className="card-base p-12 text-center">
          <h3 className="text-lg font-semibold mb-2">Study Plan</h3>
          <p className="text-muted-foreground mb-6">Your generated study plan will appear here.</p>
          <Link href="/documents" className="btn-primary">Upload syllabus to generate plan</Link>
        </div>
      </main>
    </div>
  )
}
