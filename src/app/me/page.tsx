'use client'

import Link from 'next/link'
import { AppShell } from '@/components/layout/AppShell'

export default function MePage() {
  return (
    <AppShell>
      <div className="max-w-4xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Me</h1>
          <p className="text-muted-foreground mt-1">Your profile and settings.</p>
        </div>

        <div className="card-base p-12 text-center">
          <h3 className="text-lg font-semibold mb-2">Profile</h3>
          <p className="text-muted-foreground mb-6">Your account details and preferences appear here.</p>
          <Link href="/settings" className="btn-primary">Open Settings</Link>
        </div>
      </div>
    </AppShell>
  )
}
