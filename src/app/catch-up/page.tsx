'use client'

import Link from 'next/link'
import { AppShell } from '@/components/layout/AppShell'

export default function CatchUpPage() {
  return (
    <AppShell>
      <div className="max-w-4xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Catch up</h1>
          <p className="text-muted-foreground mt-1">Items that need your attention.</p>
        </div>

        <div className="card-base p-12 text-center">
          <h3 className="text-lg font-semibold mb-2">Catch up</h3>
          <p className="text-muted-foreground mb-6">Overdue tasks and moved deadlines will appear here.</p>
          <Link href="/today" className="btn-primary">Open Today</Link>
        </div>
      </div>
    </AppShell>
  )
}
