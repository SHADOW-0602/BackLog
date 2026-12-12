'use client'

import { useState } from 'react'
import Link from 'next/link'
import { api } from '@/lib/api'

interface TopicInput {
  topic_id: string
  name: string
  confidence: 0 | 1 | 2
  estimated_hours: number
}

interface PanicBucket {
  label: 'must_do' | 'if_time' | 'skip'
  topics: Array<{ topic_id: string; hours: number; reason: string }>
  total_hours: number
}

export default function PanicModePage() {
  const [examDate, setExamDate] = useState('')
  const [dailyHours, setDailyHours] = useState<Record<string, number>>({})
  const [topics, setTopics] = useState<TopicInput[]>([])
  const [result, setResult] = useState<{ buckets: PanicBucket[]; total_available_hours: number; total_required_hours: number; rationale: string } | null>(null)
  const [loading, setLoading] = useState(false)
  const [subjectId, setSubjectId] = useState('')

  const daysOfWeek = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']

  async function loadTopics() {
    if (!subjectId) return
    try {
      const data = await api.panicMode.topics(subjectId)
      setTopics(data.map((t: any) => ({
        topic_id: t.id,
        name: t.name,
        confidence: 1,
        estimated_hours: t.estimated_hours || 2,
      })))
    } catch (err) {
      console.error('Failed to load topics:', err)
    }
  }

  function updateTopicConfidence(topicId: string, confidence: 0 | 1 | 2) {
    setTopics(prev => prev.map(t => t.topic_id === topicId ? { ...t, confidence } : t))
  }

  function updateTopicHours(topicId: string, hours: number) {
    setTopics(prev => prev.map(t => t.topic_id === topicId ? { ...t, estimated_hours: Math.max(0.5, hours) } : t))
  }

  function updateDailyHours(day: string, hours: number) {
    setDailyHours(prev => ({ ...prev, [day]: Math.max(0, hours) }))
  }

  async function handleTriage(e: React.FormEvent) {
    e.preventDefault()
    if (!examDate || topics.length === 0) return

    setLoading(true)
    try {
      const response = await api.panicMode.triage({
        exam_date: examDate,
        daily_hours: dailyHours,
        topics: topics.map(t => ({
          topic_id: t.topic_id,
          confidence: t.confidence,
          estimated_hours: t.estimated_hours,
        })),
      })
      setResult(response)
    } catch (err) {
      console.error('Triage failed:', err)
      alert('Failed to generate triage plan')
    } finally {
      setLoading(false)
    }
  }

  function getBucketLabel(label: string) {
    switch (label) {
      case 'must_do': return 'Must Do'
      case 'if_time': return 'If Time Permits'
      case 'skip': return 'Skip (Low Return)'
      default: return label
    }
  }

  function getBucketColor(label: string) {
    switch (label) {
      case 'must_do': return 'border-l-4 border-red-500 bg-red-50'
      case 'if_time': return 'border-l-4 border-yellow-500 bg-yellow-50'
      case 'skip': return 'border-l-4 border-gray-400 bg-gray-50'
      default: return ''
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

      <main className="container-backlog py-8 max-w-4xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Panic Mode</h1>
          <p className="text-muted-foreground mt-1">Exam in days? Get a triage plan: must-do, if-time, skip.</p>
        </div>

        {/* Input Form */}
        <div className="card-base p-6 mb-6">
          <h2 className="text-lg font-semibold mb-4">Exam Details</h2>
          <div className="grid gap-4 sm:grid-cols-2 mb-6">
            <div>
              <label className="block text-sm font-medium mb-1.5">Exam Date</label>
              <input
                type="date"
                value={examDate}
                onChange={e => setExamDate(e.target.value)}
                required
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5">Subject</label>
              <select
                value={subjectId}
                onChange={e => { setSubjectId(e.target.value); loadTopics() }}
                className="input-field"
              >
                <option value="">Select subject...</option>
              </select>
            </div>
          </div>

          <div className="mb-6">
            <label className="block text-sm font-medium mb-2">Daily Available Hours</label>
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
              {daysOfWeek.map(day => (
                <div key={day} className="flex flex-col gap-1">
                  <label className="text-xs text-muted-foreground capitalize">{day.slice(0, 3)}</label>
                  <input
                    type="number"
                    min="0"
                    max="12"
                    step="0.5"
                    value={dailyHours[day] || ''}
                    onChange={e => updateDailyHours(day, parseFloat(e.target.value) || 0)}
                    className="input-field text-center"
                    placeholder="0"
                  />
                </div>
              ))}
            </div>
          </div>

          {topics.length > 0 && (
            <div className="mb-6">
              <label className="block text-sm font-medium mb-2">Topics & Confidence</label>
              <div className="space-y-2 max-h-60 overflow-y-auto">
                {topics.map(topic => (
                  <div key={topic.topic_id} className="p-3 border border-border rounded-lg">
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-medium">{topic.name}</span>
                      <span className="text-sm text-muted-foreground">~{topic.estimated_hours}h</span>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground w-16">Confidence:</span>
                        {[0, 1, 2].map(c => (
                          <button
                            key={c}
                            type="button"
                            onClick={() => updateTopicConfidence(topic.topic_id, c as 0 | 1 | 2)}
                            className={`px-2 py-1 text-xs rounded transition-colors ${
                              topic.confidence === c
                                ? 'bg-primary text-primary-foreground'
                                : 'bg-secondary text-secondary-foreground hover:bg-secondary/80'
                            }`}
                          >
                            {['Lost', 'Shaky', 'Confident'][c]}
                          </button>
                        ))}
                      </div>
                      <div className="flex items-center gap-2 ml-auto">
                        <span className="text-xs text-muted-foreground">Hours:</span>
                        <input
                          type="number"
                          min="0.5"
                          max="20"
                          step="0.5"
                          value={topic.estimated_hours}
                          onChange={e => updateTopicHours(topic.topic_id, parseFloat(e.target.value) || 0.5)}
                          className="input-field w-16 text-center"
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <form onSubmit={handleTriage}>
            <button type="submit" className="btn-primary w-full" disabled={loading || !examDate || topics.length === 0}>
              {loading ? 'Generating triage plan...' : 'Generate Triage Plan'}
            </button>
          </form>
        </div>

        {/* Result */}
        {result && (
          <div className="space-y-4">
            <div className="card-base p-4 bg-muted/30">
              <div className="grid grid-cols-3 gap-4 text-center">
                <div>
                  <div className="text-2xl font-bold text-foreground">{result.total_available_hours.toFixed(1)}h</div>
                  <div className="text-sm text-muted-foreground">Available</div>
                </div>
                <div>
                  <div className="text-2xl font-bold text-foreground">{result.total_required_hours.toFixed(1)}h</div>
                  <div className="text-sm text-muted-foreground">Required</div>
                </div>
                <div>
                  <div className="text-2xl font-bold text-foreground">
                    {(result.total_available_hours - result.total_required_hours).toFixed(1)}h
                  </div>
                  <div className="text-sm text-muted-foreground">Gap</div>
                </div>
              </div>
            </div>

            <div className="space-y-4">
              {result.buckets.map(bucket => (
                <div key={bucket.label} className={`${getBucketColor(bucket.label)} rounded-lg p-4`}>
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="font-semibold capitalize">{getBucketLabel(bucket.label)}</h3>
                    <span className="text-sm text-muted-foreground">{bucket.total_hours.toFixed(1)}h total</span>
                  </div>
                  <ul className="space-y-2">
                    {bucket.topics.map((t, i) => (
                      <li key={i} className="text-sm flex items-center justify-between">
                        <span>{t.topic_id.slice(0, 8)}... — {t.hours}h</span>
                        <span className="text-muted-foreground italic">{t.reason}</span>
                      </li>
                    ))}
                    {bucket.topics.length === 0 && (
                      <li className="text-sm text-muted-foreground italic">No topics in this bucket</li>
                    )}
                  </ul>
                </div>
              ))}
            </div>

            <div className="card-base p-4">
              <h4 className="font-semibold mb-2">Rationale</h4>
              <p className="text-sm text-muted-foreground">{result.rationale}</p>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}