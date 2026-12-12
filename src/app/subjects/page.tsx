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

export default function SubjectsPage() {
  const router = useRouter()
  const [subjects, setSubjects] = useState<Subject[]>([])
  const [loading, setLoading] = useState(true)
  const [showCreate, setShowCreate] = useState(false)
  const [newSubject, setNewSubject] = useState({ name: '', code: '', semester: '', credits: '' })

  useEffect(() => {
    loadSubjects()
  }, [])

  async function loadSubjects() {
    try {
      const data = await api.subjects.list()
      setSubjects(data)
    } catch (err) {
      console.error('Failed to load subjects:', err)
    } finally {
      setLoading(false)
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault()
    try {
      await api.subjects.create({
        name: newSubject.name,
        code: newSubject.code || undefined,
        semester: newSubject.semester || undefined,
        credits: newSubject.credits ? parseInt(newSubject.credits) : undefined,
      })
      setShowCreate(false)
      setNewSubject({ name: '', code: '', semester: '', credits: '' })
      loadSubjects()
    } catch (err) {
      console.error('Failed to create subject:', err)
      alert('Failed to create subject')
    }
  }

  async function handleDelete(id: string) {
    if (!confirm('Delete this subject? This will also remove all associated topics and tasks.')) return
    try {
      await api.subjects.delete(id)
      loadSubjects()
    } catch (err) {
      console.error('Failed to delete subject:', err)
      alert('Failed to delete subject')
    }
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

      <main className="container-backlog py-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-foreground">Subjects</h1>
            <p className="text-muted-foreground mt-1">Manage your subjects and topics</p>
          </div>
          <button
            onClick={() => setShowCreate(true)}
            className="btn-primary"
          >
            Add Subject
          </button>
        </div>

        {showCreate && (
          <div className="card-base p-6 mb-6">
            <h2 className="text-lg font-semibold mb-4">Add Subject</h2>
            <form onSubmit={handleCreate} className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-sm font-medium mb-1.5">Name *</label>
                <input
                  type="text"
                  value={newSubject.name}
                  onChange={e => setNewSubject({ ...newSubject, name: e.target.value })}
                  required
                  className="input-field"
                  placeholder="Data Structures"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">Code</label>
                <input
                  type="text"
                  value={newSubject.code}
                  onChange={e => setNewSubject({ ...newSubject, code: e.target.value })}
                  className="input-field"
                  placeholder="CS201"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">Semester</label>
                <input
                  type="text"
                  value={newSubject.semester}
                  onChange={e => setNewSubject({ ...newSubject, semester: e.target.value })}
                  className="input-field"
                  placeholder="Fall 2026"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1.5">Credits</label>
                <input
                  type="number"
                  value={newSubject.credits}
                  onChange={e => setNewSubject({ ...newSubject, credits: e.target.value })}
                  className="input-field"
                  placeholder="4"
                />
              </div>
              <div className="sm:col-span-2 flex justify-end gap-2">
                <button type="button" onClick={() => setShowCreate(false)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Create</button>
              </div>
            </form>
          </div>
        )}

        {loading ? (
          <div className="card-base p-12 text-center text-muted-foreground">Loading...</div>
        ) : subjects.length === 0 ? (
          <div className="card-base p-12 text-center">
            <p className="text-muted-foreground mb-4">No subjects yet</p>
            <button onClick={() => setShowCreate(true)} className="btn-primary">Add your first subject</button>
          </div>
        ) : (
          <div className="card-base divide-y divide-border">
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
                <div className="flex items-center gap-2">
                  <svg className="w-5 h-5 text-muted-foreground" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                  <button
                    onClick={e => { e.preventDefault(); handleDelete(subject.id) }}
                    className="p-2 text-muted-foreground hover:text-destructive hover:bg-destructive/10 rounded transition-colors"
                    aria-label="Delete subject"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </button>
                </div>
              </Link>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}