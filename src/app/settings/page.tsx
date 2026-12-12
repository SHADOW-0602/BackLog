'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { createClient } from '@/lib/supabase'
import { api } from '@/lib/api'
import { AppShell } from '@/components/layout/AppShell'
import { useTheme, WORLDS, type World } from '@/lib/theme'

/* Phase 1 deliverable: the World picker and the dark/light toggle.
 * Worlds restyle tokens only — layout, features and accessibility never change
 * between them (§3.1). */

const WORLD_LABELS: Record<World, { name: string; blurb: string }> = {
  campus: { name: 'Campus', blurb: 'Clean and modern. No theme at all.' },
  'common-room': { name: 'Common Room', blurb: 'Parchment, candlelight, wax seals.' },
  'grand-line': { name: 'Grand Line', blurb: 'Deep sea, straw yellow, sail red.' },
}

function WorldSwatch({ world, mode }: { world: World; mode: 'light' | 'dark' }) {
  /* A live 3-swatch preview of the actual token values, not a description. */
  const palette: Record<World, { bg: string; accent: string; text: string }> = {
    campus: { bg: '#f7f7fa', accent: '#4f5bd5', text: '#16181d' },
    'common-room': { bg: '#f1e7d0', accent: '#7a1f2b', text: '#2a2118' },
    'grand-line': { bg: '#f6efdd', accent: '#d93a2b', text: '#0f2238' },
  }
  const p = palette[world]

  return (
    <span className="flex items-center gap-1" aria-hidden>
      <span className="h-4 w-4 rounded-full border border-black/10" style={{ background: p.bg }} />
      <span className="h-4 w-4 rounded-full border border-black/10" style={{ background: p.accent }} />
      <span className="h-4 w-4 rounded-full border border-black/10" style={{ background: p.text }} />
    </span>
  )
}

export default function SettingsPage() {
  const { world, setWorld, mode, setMode } = useTheme()
  const [email, setEmail] = useState('')
  const [profile, setProfile] = useState({
    full_name: '',
    university: '',
    semester: '',
    timezone: 'Asia/Kolkata',
    language: 'en',
    daily_study_hours: 3,
  })
  const [saving, setSaving] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadProfile()
  }, [])

  async function loadProfile() {
    const supabase = createClient()
    const { data: { user } } = await supabase.auth.getUser()
    if (user) setEmail(user.email ?? '')

    try {
      const me = await api.auth.me()
      setProfile({
        full_name: me.full_name || '',
        university: me.university || '',
        semester: me.semester || '',
        timezone: me.timezone || 'Asia/Kolkata',
        language: me.language || 'en',
        daily_study_hours: me.daily_study_hours || 3,
      })
    } catch (err) {
      console.error('Failed to load profile:', err)
    } finally {
      setLoading(false)
    }
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true)
    try {
      await api.auth.updateProfile(profile)
    } catch (err) {
      console.error('Failed to save:', err)
      alert('Failed to save settings')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-muted-foreground">Loading...</div>
      </div>
    )
  }

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6">
        <div>
          <h1 className="display text-2xl font-bold tracking-tight text-foreground">Settings</h1>
          <p className="text-sm text-muted-foreground mt-0.5">Pick your world. Change how it looks.</p>
        </div>

        {/* World picker */}
        <div className="card-base p-6">
          <h2 className="text-sm font-medium text-foreground mb-4">World</h2>
          <div className="space-y-2" role="radiogroup" aria-label="World">
            {WORLDS.map(w => (
              <button
                key={w}
                type="button"
                role="radio"
                aria-checked={world === w}
                onClick={() => setWorld(w)}
                className={`w-full flex items-center justify-between gap-4 p-4 rounded-md border text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${
                  world === w
                    ? 'border-primary bg-primary/5'
                    : 'border-border hover:bg-accent'
                }`}
              >
                <span>
                  <span className="block text-sm font-medium text-foreground">{WORLD_LABELS[w].name}</span>
                  <span className="block text-xs text-muted-foreground">{WORLD_LABELS[w].blurb}</span>
                </span>
                <WorldSwatch world={w} mode={mode} />
              </button>
            ))}
          </div>

          <div className="mt-4 flex items-center justify-between p-4 border border-border rounded-md">
            <div>
              <p className="text-sm font-medium text-foreground">Mode</p>
              <p className="text-xs text-muted-foreground">Light or dark. Follows your device by default.</p>
            </div>
            <div className="flex gap-1" role="group" aria-label="Mode">
              {(['light', 'dark'] as const).map(m => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMode(m)}
                  aria-pressed={mode === m}
                  className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors capitalize ${
                    mode === m ? 'bg-primary text-primary-foreground' : 'bg-secondary text-secondary-foreground hover:bg-secondary/80'
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Profile */}
        <form onSubmit={handleSave} className="space-y-6">
          <div className="card-base p-6 space-y-4">
            <h2 className="text-sm font-medium text-foreground">Profile</h2>
            <div>
              <label htmlFor="email" className="label">Email</label>
              <input id="email" type="email" value={email} disabled className="input-field bg-muted" />
            </div>
            <div>
              <label htmlFor="full_name" className="label">Full name</label>
              <input
                id="full_name" type="text"
                value={profile.full_name}
                onChange={e => setProfile({ ...profile, full_name: e.target.value })}
                className="input-field"
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="university" className="label">University</label>
                <input
                  id="university" type="text"
                  value={profile.university}
                  onChange={e => setProfile({ ...profile, university: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label htmlFor="semester" className="label">Semester</label>
                <input
                  id="semester" type="text"
                  value={profile.semester}
                  onChange={e => setProfile({ ...profile, semester: e.target.value })}
                  className="input-field"
                />
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="timezone" className="label">Timezone</label>
                <select
                  id="timezone"
                  value={profile.timezone}
                  onChange={e => setProfile({ ...profile, timezone: e.target.value })}
                  className="input-field"
                >
                  <option value="Asia/Kolkata">Asia/Kolkata (IST)</option>
                  <option value="UTC">UTC</option>
                </select>
              </div>
              <div>
                <label htmlFor="language" className="label">Language</label>
                <select
                  id="language"
                  value={profile.language}
                  onChange={e => setProfile({ ...profile, language: e.target.value })}
                  className="input-field"
                >
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                  <option value="hinglish">Hinglish</option>
                </select>
              </div>
            </div>
            <div>
              <label htmlFor="daily_hours" className="label">Daily study hours</label>
              <input
                id="daily_hours" type="number" min="0" max="24" step="0.5"
                value={profile.daily_study_hours}
                onChange={e => setProfile({ ...profile, daily_study_hours: parseFloat(e.target.value) || 0 })}
                className="input-field w-32"
              />
            </div>
          </div>

          <div className="flex justify-end">
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? 'Saving...' : 'Save'}
            </button>
          </div>
        </form>

        <p className="text-xs text-muted-foreground">
          Themes are inspired by fantasy and adventure stories. Not affiliated with any franchise.
        </p>
      </div>
    </AppShell>
  )
}