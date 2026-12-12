'use client'

import { useState } from 'react'
import Link from 'next/link'
import { api } from '@/lib/api'

interface ParsedChange {
  type: string
  subject_hint: string
  event_hint: string
  old_date: string | null
  new_date: string | null
  confidence: number
  source_quote: string
}

interface MatchedChange {
  parsed_change: ParsedChange
  matched_event_id: string | null
  match_confidence: number
  status: 'matched' | 'needs_confirmation' | 'no_match'
}

interface ChangeProposal {
  id: string
  notice_text: string
  notice_hash: string
  proposed_changes: MatchedChange[]
  status: string
  created_at: string
}

function getStatusColor(status: string) {
  switch (status) {
    case 'matched': return 'text-green-600 bg-green-100'
    case 'needs_confirmation': return 'text-yellow-600 bg-yellow-100'
    case 'no_match': return 'text-red-600 bg-red-100'
    default: return 'text-muted-foreground bg-muted'
  }
}

export default function ChangeRadarPage() {
  const [noticeText, setNoticeText] = useState('')
  const [proposal, setProposal] = useState<ChangeProposal | null>(null)
  const [loading, setLoading] = useState(false)
  const [proposals, setProposals] = useState<ChangeProposal[]>([])
  const [showHistory, setShowHistory] = useState(false)

  async function handleParse(e: React.FormEvent) {
    e.preventDefault()
    if (!noticeText.trim()) return

    setLoading(true)
    try {
      const result = await api.changeRadar.parse(noticeText)
      setProposal(result)
      setNoticeText('')
    } catch (err) {
      console.error('Parse failed:', err)
      alert('Failed to parse notice')
    } finally {
      setLoading(false)
    }
  }

  async function loadProposals() {
    try {
      const data = await api.changeRadar.proposals.list()
      setProposals(data)
    } catch (err) {
      console.error('Failed to load proposals:', err)
    }
  }

  async function handleApprove(proposalId: string) {
    if (!proposal) return
    const approvals = proposal.proposed_changes
      .filter(c => c.status === 'matched')
      .map((c, i) => ({ parsed_change_index: i, action: 'approve' as const }))

    try {
      await api.changeRadar.approve(proposalId, approvals)
      alert('Changes applied and plan replanned!')
      setProposal(null)
      loadProposals()
    } catch (err) {
      console.error('Approve failed:', err)
      alert('Failed to apply changes')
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
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Change Radar</h1>
          <p className="text-muted-foreground mt-1">Paste a notice. See what changes. Approve to replan.</p>
        </div>

        {/* Parse Notice */}
        <div className="card-base p-6 mb-6">
          <h2 className="text-lg font-semibold mb-4">Parse New Notice</h2>
          <form onSubmit={handleParse} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1.5">Notice text</label>
              <textarea
                value={noticeText}
                onChange={e => setNoticeText(e.target.value)}
                rows={4}
                className="input-field min-h-[100px] resize-y"
                placeholder='e.g., "Mid-sem exam for Data Structures moved from Nov 14 to Nov 18. New assignment for Algorithms due Nov 20."'
              />
            </div>
            <button type="submit" className="btn-primary" disabled={loading || !noticeText.trim()}>
              {loading ? 'Analyzing...' : 'Detect Changes'}
            </button>
          </form>
        </div>

        {/* Current Proposal */}
        {proposal && (
          <div className="card-base p-6 mb-6">
            <h2 className="text-lg font-semibold mb-4">Detected Changes</h2>
            <div className="space-y-4">
              {proposal.proposed_changes.map((change, i) => (
                <div key={i} className="p-4 border border-border rounded-lg">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="px-2 py-0.5 text-xs font-medium rounded capitalize bg-primary/10 text-primary">
                          {change.parsed_change.type.replace('_', ' ')}
                        </span>
                        <span className={getStatusColor(change.status)}>
                          {change.status.replace('_', ' ')}
                        </span>
                        <span className="text-xs text-muted-foreground">
                          Confidence: {(change.match_confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                      <p className="text-sm text-muted-foreground mb-1">
                        <strong>Subject:</strong> {change.parsed_change.subject_hint} |
                        <strong>Event:</strong> {change.parsed_change.event_hint}
                      </p>
                      {change.parsed_change.old_date && change.parsed_change.new_date && (
                        <p className="text-sm mb-1">
                          <span className="text-destructive line-through">Old: {change.parsed_change.old_date}</span>{' '}
                          <span className="text-green-600 font-medium">New: {change.parsed_change.new_date}</span>
                        </p>
                      )}
                      <p className="text-sm text-muted-foreground italic">"{change.parsed_change.source_quote}"</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
            {proposal.proposed_changes.some(c => c.status === 'matched') && (
              <div className="mt-4 flex justify-end">
                <button
                  onClick={() => handleApprove(proposal.id)}
                  className="btn-primary"
                >
                  Approve & Replan
                </button>
              </div>
            )}
          </div>
        )}

        {/* History */}
        <div className="card-base">
          <div className="p-4 border-b border-border flex items-center justify-between">
            <h2 className="text-lg font-semibold">History</h2>
            <button
              onClick={() => { setShowHistory(!showHistory); loadProposals() }}
              className="btn-ghost text-sm"
            >
              {showHistory ? 'Hide' : 'Show'} History
            </button>
          </div>

          {showHistory && (
            <div className="p-4">
              {proposals.length === 0 ? (
                <p className="text-muted-foreground text-center py-8">No past proposals</p>
              ) : (
                <div className="space-y-2">
                  {proposals.map(p => (
                    <div key={p.id} className="p-3 border border-border rounded-lg">
                      <div className="flex items-center justify-between">
                        <p className="text-sm text-muted-foreground line-clamp-1">{p.notice_text}</p>
                        <span className="px-2 py-0.5 text-xs font-medium rounded capitalize">
                          {p.status}
                        </span>
                      </div>
                      <p className="text-xs text-muted-foreground mt-1">
                        {new Date(p.created_at).toLocaleString()}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  )
}