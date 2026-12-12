'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { createClient } from '@/lib/supabase'
import { api } from '@/lib/api'

export default function SettingsPage() {
  const [profile, setProfile] = useState<{
    full_name: string
    university: string
    semester: string
    timezone: string
    language: string
    daily_study_hours: number
  }>({
    full_name: '',
    university: '',
    semester: '',
    timezone: 'Asia/Kolkata',
    language: 'en',
    daily_study_hours: 3,
  })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [email, setEmail] = useState('')

  useEffect(() => {
    loadProfile()
  }, [])

  async function loadProfile() {
    const supabase = createClient()
    const { data: { user } } = await supabase.auth.getUser()
    if (user) setEmail(user.email || '')

    try {
      const data = await api.auth.me()
      setProfile({
        full_name: data.full_name || '',
        university: data.university || '',
        semester: data.semester || '',
        timezone: data.timezone || 'Asia/Kolkata',
        language: data.language || 'en',
        daily_study_hours: data.daily_study_hours || 3,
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
      alert('Settings saved!')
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
        <div className="animate-pulse text-muted-foreground">Loading...</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background">
      <header className="border-b border-border bg-background/95 backdrop-blur sticky top-0 z-40">
        <div className="container-backlog flex h-16 items-center justify-between">
          <Link href="/dashboard" className="flex items-center gap-2 font-medium text-foreground">
            <span className="text-xl font-bold tracking-tight">Backlog</span>
          </Link>
        </div>
      </header>

      <main className="container-backlog py-8 max-w-2xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Settings</h1>
          <p className="text-muted-foreground mt-1">Manage your account and preferences</p>
        </div>

        <form onSubmit={handleSave} className="space-y-6">
          <div className="card-base p-6">
            <h2 className="text-lg font-semibold mb-4">Profile</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1.5">Email</label>
                <input type="email" value={email} disabled className="input-field bg-muted" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">Full Name</label>
                <input
                  type="text"
                  value={profile.full_name}
                  onChange={e => setProfile({ ...profile, full_name: e.target.value })}
                  className="input-field"
                />
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium mb-1.5">University</label>
                  <input
                    type="text"
                    value={profile.university}
                    onChange={e => setProfile({ ...profile, university: e.target.value })}
                    className="input-field"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1.5">Semester</label>
                  <input
                    type="text"
                    value={profile.semester}
                    onChange={e => setProfile({ ...profile, semester: e.target.value })}
                    className="input-field"
                  />
                </div>
              </div>
            </div>
          </div>

          <div className="card-base p-6">
            <h2 className="text-lg font-semibold mb-4">Preferences</h2>
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-sm font-medium mb-1.5">Timezone</label>
                  <select
                    value={profile.timezone}
                    onChange={e => setProfile({ ...profile, timezone: e.target.value })}
                    className="input-field"
                  >
                    <option value="Asia/Kolkata">Asia/Kolkata (IST)</option>
                    <option value="UTC">UTC</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1.5">Language</label>
                  <select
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
                <label className="block text-sm font-medium mb-1.5">Daily Study Hours</label>
                <input
                  type="number"
                  min="0"
                  max="24"
                  step="0.5"
                  value={profile.daily_study_hours}
                  onChange={e => setProfile({ ...profile, daily_study_hours: parseFloat(e.target.value) || 0 })}
                  className="input-field w-32"
                />
              </div>
            </div>
          </div>

          <div className="card-base p-6 border-destructive/50">
            <h2 className="text-lg font-semibold mb-4 text-destructive">Danger Zone</h2>
            <p className="text-sm text-muted-foreground mb-4">
              These actions are irreversible. Please be careful.
            </p>
            <div className="flex items-center justify-between p-4 border border-border rounded-lg">
              <div>
                <p className="font-medium">Delete Account</p>
                <p className="text-sm text-muted-foreground">Permanently delete your account and all data</p>
              </div>
              <button type="button" className="btn-destructive text-sm" disabled>
                Delete Account
              </button>
            </div>
          </div>

          <div className="flex justify-end gap-2">
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? 'Saving...' : 'Save Settings'}
            </button>
          </div>
        </form>
      </main>
    </div>
  )
}