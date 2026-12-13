'use client'

import Link from 'next/link'
import { AppShell } from '@/components/layout/AppShell'

export default function FocusPage() {
  return (
    <AppShell>
      <div className="max-w-4xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Focus</h1>
          <p className="text-muted-foreground mt-1">Focus on one thing at a time.</p>
        </div>

        <div className="card-base p-12 text-center">
          <h3 className="text-lg font-semibold mb-2">Focus mode</h3>
          <p className="text-muted-foreground mb-6">A distraction-free space for deep work.</p>
          <Link href="/panic-mode" className="btn-primary">Open Panic Mode</Link>
        </div>
      </div>
    </AppShell>
  )
}
