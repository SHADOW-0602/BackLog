'use client'

import { useState } from 'react'
import Link from 'next/link'
import { api } from '@/lib/api'

interface HeatmapEntry {
  topic_id: string
  topic_name: string
  unit: string
  frequency: number
  total_marks: number
  weight: number
}

export default function PapersPage() {
  const [subjectId, setSubjectId] = useState('')
  const [heatmap, setHeatmap] = useState<HeatmapEntry[]>([])
  const [loading, setLoading] = useState(false)
  const [papersAnalyzed, setPapersAnalyzed] = useState(0)

  async function loadHeatmap() {
    if (!subjectId) return
    setLoading(true)
    try {
      const data = await api.papers.heatmap(subjectId)
      setHeatmap(data.heatmap)
      setPapersAnalyzed(data.papers_analyzed)
    } catch (err) {
      console.error('Failed to load heatmap:', err)
    } finally {
      setLoading(false)
    }
  }

  function getWeightColor(weight: number) {
    if (weight >= 0.7) return 'bg-red-500'
    if (weight >= 0.4) return 'bg-yellow-500'
    if (weight >= 0.1) return 'bg-blue-500'
    return 'bg-gray-300'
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
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">PYQ Heatmap</h1>
          <p className="text-muted-foreground mt-1">Upload past papers. See topic frequency and marks weightage.</p>
        </div>

        <div className="card-base p-6 mb-6">
          <h2 className="text-lg font-semibold mb-4">Upload Past Paper</h2>
          <form className="space-y-4 max-w-md" onSubmit={e => e.preventDefault()}>
            <div>
              <label className="block text-sm font-medium mb-1.5">Subject</label>
              <select
                value={subjectId}
                onChange={e => { setSubjectId(e.target.value); loadHeatmap() }}
                className="input-field"
              >
                <option value="">Select subject...</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5">Year</label>
              <input type="number" min="2010" max={new Date().getFullYear()} className="input-field" placeholder="2023" />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1.5">Questions (JSON)</label>
              <textarea rows={4} className="input-field font-mono text-sm" placeholder='[{"question_text": "What is O(1) access?", "marks": 2, "year": 2023}]' />
            </div>
            <button type="submit" className="btn-primary">Upload & Analyze</button>
          </form>
        </div>

        {subjectId && (
          <div className="card-base">
            <div className="p-4 border-b border-border flex items-center justify-between">
              <h2 className="text-lg font-semibold">Heatmap</h2>
              <span className="text-sm text-muted-foreground">Based on {papersAnalyzed} paper{papersAnalyzed !== 1 ? 's' : ''} you uploaded</span>
            </div>

            {loading ? (
              <div className="p-12 text-center text-muted-foreground">Loading...</div>
            ) : heatmap.length === 0 ? (
              <div className="p-12 text-center text-muted-foreground">
                No heatmap data yet. Upload past papers to generate.
              </div>
            ) : (
              <div className="p-4 overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-muted-foreground border-b border-border">
                      <th className="pb-2 pr-4">Topic</th>
                      <th className="pb-2 pr-4">Unit</th>
                      <th className="pb-2 pr-4 text-center">Frequency</th>
                      <th className="pb-2 pr-4 text-center">Total Marks</th>
                      <th className="pb-2 pr-4 text-center">Weight</th>
                    </tr>
                  </thead>
                  <tbody>
                    {heatmap.map((entry, i) => (
                      <tr key={entry.topic_id} className="border-b border-border/50 hover:bg-accent/50">
                        <td className="py-2 pr-4 font-medium">{entry.topic_name}</td>
                        <td className="py-2 pr-4 text-muted-foreground">{entry.unit}</td>
                        <td className="py-2 pr-4 text-center">{entry.frequency}</td>
                        <td className="py-2 pr-4 text-center">{entry.total_marks}</td>
                        <td className="py-2 pr-4 text-center">
                          <div className="flex items-center justify-center gap-2">
                            <div className="w-24 h-2 rounded bg-gray-200 overflow-hidden">
                              <div
                                className={`${getWeightColor(entry.weight)} h-full transition-all`}
                                style={{ width: `${entry.weight * 100}%` }}
                              />
                            </div>
                            <span className="text-xs font-medium">{(entry.weight * 100).toFixed(0)}%</span>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  )
}