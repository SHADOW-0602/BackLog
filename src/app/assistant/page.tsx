'use client'

import { useState } from 'react'
import Link from 'next/link'
import { api } from '@/lib/api'

export default function AssistantPage() {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState<string | null>(null)
  const [citations, setCitations] = useState<Array<{ document_id: string; page: number }>>([])
  const [loading, setLoading] = useState(false)
  const [insufficient, setInsufficient] = useState(false)

  async function handleAsk(e: React.FormEvent) {
    e.preventDefault()
    if (!question.trim()) return

    setLoading(true)
    setAnswer(null)
    setCitations([])
    setInsufficient(false)

    try {
      const result = await api.assistant.ask({ question })
      setAnswer(result.answer)
      setCitations(result.citations)
      setInsufficient(result.insufficient_context)
    } catch (err) {
      console.error('Question failed:', err)
      alert('Failed to get answer')
    } finally {
      setLoading(false)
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

      <main className="container-backlog py-8 max-w-3xl">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Study Assistant</h1>
          <p className="text-muted-foreground mt-1">Ask questions about your uploaded documents. Answers include page citations.</p>
        </div>

        <div className="card-base p-6 mb-6">
          <form onSubmit={handleAsk} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1.5">Your question</label>
              <textarea
                value={question}
                onChange={e => setQuestion(e.target.value)}
                rows={3}
                className="input-field min-h-[100px] resize-y"
                placeholder="e.g., What is the time complexity of array insertion? या array implementation ka time complexity kya hai?"
              />
            </div>
            <button type="submit" className="btn-primary" disabled={loading || !question.trim()}>
              {loading ? 'Thinking...' : 'Ask'}
            </button>
          </form>
        </div>

        {answer && (
          <div className="card-base p-6">
            <h3 className="font-semibold mb-3">Answer</h3>
            <div className="prose prose-sm max-w-none text-foreground">{answer}</div>

            {insufficient && (
              <p className="mt-4 text-sm text-muted-foreground">
                This answer may not be fully grounded in your documents.
              </p>
            )}

            {citations.length > 0 && (
              <div className="mt-4 border-t border-border pt-4">
                <h4 className="text-sm font-medium mb-2">Sources</h4>
                <ul className="space-y-1 text-sm text-muted-foreground">
                  {citations.map((c, i) => (
                    <li key={i}>Document {c.document_id.slice(0, 8)}..., Page {c.page}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        <div className="mt-6 card-base p-6">
          <h3 className="font-semibold mb-3">Conversation History</h3>
          <p className="text-sm text-muted-foreground">Previous conversations will appear here.</p>
        </div>
      </main>
    </div>
  )
}