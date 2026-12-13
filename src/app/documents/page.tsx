'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { api } from '@/lib/api'

interface Document {
  id: string
  filename: string
  file_size: number
  mime_type: string
  document_type: string
  subject_id: string | null
  status: string
  error_message: string | null
  created_at: string
}

interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

interface ExtractionResult {
  subject: { name: string; code: string | null }
  units: Array<{ name: string; topics: Array<{ name: string; source_pages: number[]; needs_review: boolean }> }>
  events: Array<{ title: string; date: string | null; type: string; source_pages: number[]; confidence: number }>
  uncertainties: string[]
}

export default function DocumentsPage() {
  const [uploading, setUploading] = useState(false)
  const [documentType, setDocumentType] = useState<'syllabus' | 'notes' | 'past_paper' | 'notice'>('syllabus')
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)
  const [reviewingId, setReviewingId] = useState<string | null>(null)
  const [extraction, setExtraction] = useState<ExtractionResult | null>(null)
  const [reviewData, setReviewData] = useState<{
    subject: { name: string; code: string }
    units: Array<{ name: string; topics: Array<{ name: string; source_pages: number[]; needs_review: boolean }> }>
    events: Array<{ title: string; date: string | null; type: string; source_pages: number[]; confidence: number }>
  }>({
    subject: { name: '', code: '' },
    units: [],
    events: [],
  })
  const [openUrl, setOpenUrl] = useState<string | null>(null)

  useEffect(() => {
    loadDocuments()
  }, [])

  async function loadDocuments() {
    setLoading(true)
    try {
      const response = await api.documents.list({ page_size: 50 })
      setDocuments(response.items)
    } catch (err) {
      console.error('Failed to load documents:', err)
    } finally {
      setLoading(false)
    }
  }

  async function handleViewDocument(docId: string) {
    try {
      const result = await api.documents.view(docId)
      setOpenUrl(result.url)
    } catch (err) {
      console.error('Failed to get view URL:', err)
      alert('Could not open document')
    }
  }

  async function handleUpload(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const formData = new FormData(e.currentTarget)
    const file = formData.get('file') as File
    const subjectId = formData.get('subject_id') as string

    if (!file) return

    setUploading(true)
    try {
      await api.documents.upload(file, documentType, subjectId || undefined)
      alert('Document uploaded! Processing will start shortly.')
      e.currentTarget.reset()
      loadDocuments()
    } catch (err) {
      console.error('Upload failed:', err)
      alert('Upload failed')
    } finally {
      setUploading(false)
    }
  }

  async function handleViewExtraction(docId: string) {
    try {
      const result = await api.documents.getExtraction(docId)
      setExtraction(result)
      setReviewData({
        subject: { name: result.subject.name, code: result.subject.code || '' },
        units: result.units,
        events: result.events,
      })
      setReviewingId(docId)
    } catch (err) {
      console.error('Failed to load extraction:', err)
      alert('Failed to load extraction')
    }
  }

  async function handleConfirmExtraction() {
    if (!reviewingId) return
    try {
      await api.documents.review(reviewingId, reviewData)
      alert('Extraction confirmed!')
      setReviewingId(null)
      setExtraction(null)
      loadDocuments()
    } catch (err) {
      console.error('Failed to confirm extraction:', err)
      alert('Failed to confirm extraction')
    }
  }

  function getStatusBadge(status: string) {
    const styles: Record<string, string> = {
      uploaded: 'bg-gray-100 text-gray-700',
      queued: 'bg-blue-100 text-blue-700',
      processing: 'bg-yellow-100 text-yellow-700',
      review_required: 'bg-purple-100 text-purple-700',
      completed: 'bg-green-100 text-green-700',
      failed: 'bg-red-100 text-red-700',
    }
    return styles[status] || 'bg-gray-100 text-gray-700'
  }

  function formatFileSize(bytes: number) {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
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
          <h1 className="text-3xl font-bold tracking-tight text-foreground">Documents</h1>
          <p className="text-muted-foreground mt-1">Upload syllabi, notes, past papers, and notices</p>
        </div>

        {/* Upload Form */}
        <div className="card-base p-6 mb-6">
          <h2 className="text-lg font-semibold mb-4">Upload Document</h2>
          <form onSubmit={handleUpload} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-2">Document Type</label>
              <div className="flex flex-wrap gap-2">
                {(['syllabus', 'notes', 'past_paper', 'notice'] as const).map(type => (
                  <button
                    key={type}
                    type="button"
                    onClick={() => setDocumentType(type)}
                    className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                      documentType === type
                        ? 'bg-primary text-primary-foreground'
                        : 'bg-secondary text-secondary-foreground hover:bg-secondary/80'
                    }`}
                  >
                    {type.charAt(0).toUpperCase() + type.slice(1)}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1.5">Subject (optional)</label>
              <select className="input-field">
                <option value="">Select subject...</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1.5">File (PDF, max 10MB)</label>
              <input type="file" name="file" accept=".pdf" required className="input-field" />
            </div>

            <button type="submit" className="btn-primary" disabled={uploading}>
              {uploading ? 'Uploading...' : 'Upload Document'}
            </button>
          </form>
        </div>

        {/* Document List */}
        <div className="card-base">
          {openUrl && (
            <div className="p-4 border-b border-border bg-primary/5 rounded-lg flex items-center justify-between">
              <span className="text-sm text-primary font-medium">Document ready to open</span>
              <a
                href={openUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary text-sm"
              >
                Open document
              </a>
            </div>
          )}
          <div className="p-4 border-b border-border">
            <h3 className="font-semibold">Your Documents</h3>
          </div>

          {loading ? (
            <div className="p-8 text-center text-muted-foreground">Loading...</div>
          ) : documents.length === 0 ? (
            <div className="p-8 text-center text-muted-foreground">No documents uploaded yet</div>
          ) : (
            <div className="divide-y divide-border">
              {documents.map(doc => (
                <div key={doc.id} className="p-4 flex items-center justify-between hover:bg-accent/50 transition-colors">
                  <div className="flex items-center gap-4 flex-1 min-w-0">
                    <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                      <svg className="w-5 h-5 text-primary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                      </svg>
                    </div>
                    <div className="min-w-0">
                      <p className="font-medium text-foreground truncate">{doc.filename}</p>
                      <p className="text-sm text-muted-foreground">
                        {doc.document_type} • {formatFileSize(doc.file_size)} • {new Date(doc.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className={`px-2 py-1 text-xs font-medium rounded-full ${getStatusBadge(doc.status)}`}>
                      {doc.status.replace('_', ' ')}
                    </span>
                    {doc.status === 'review_required' && (
                      <button
                        onClick={() => handleViewExtraction(doc.id)}
                        className="btn-primary text-sm"
                      >
                        Review
                      </button>
                    )}
                  <button
                    onClick={() => handleViewDocument(doc.id)}
                    className="btn-secondary text-sm"
                  >
                    Open
                  </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Extraction Review Modal */}
        {reviewingId && extraction && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
            <div className="bg-background rounded-lg shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto">
              <div className="p-6 border-b border-border flex items-center justify-between">
                <h2 className="text-xl font-semibold">Review Extraction</h2>
                <button onClick={() => { setReviewingId(null); setExtraction(null); }} className="text-muted-foreground hover:text-foreground">
                  <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
              <div className="p-6 space-y-6">
                {extraction.uncertainties.length > 0 && (
                  <div className="p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
                    <h4 className="font-medium text-yellow-800 mb-2">Uncertainties</h4>
                    <ul className="text-sm text-yellow-700 space-y-1">
                      {extraction.uncertainties.map((u, i) => (
                        <li key={i}>• {u}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Subject */}
                <div>
                  <h3 className="font-medium mb-2">Subject</h3>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <label className="block text-sm font-medium mb-1">Name</label>
                      <input
                        type="text"
                        value={reviewData.subject.name}
                        onChange={e => setReviewData({ ...reviewData, subject: { ...reviewData.subject, name: e.target.value } })}
                        className="input-field"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium mb-1">Code</label>
                      <input
                        type="text"
                        value={reviewData.subject.code}
                        onChange={e => setReviewData({ ...reviewData, subject: { ...reviewData.subject, code: e.target.value } })}
                        className="input-field"
                      />
                    </div>
                  </div>
                </div>

                {/* Units & Topics */}
                <div>
                  <h3 className="font-medium mb-2">Units & Topics</h3>
                  {reviewData.units.map((unit, unitIdx) => (
                    <div key={unitIdx} className="mb-4 p-4 border border-border rounded-lg">
                      <div className="font-medium mb-2">{unit.name}</div>
                      <div className="space-y-2">
                        {unit.topics.map((topic, topicIdx) => (
                          <div key={topicIdx} className="flex items-center gap-2 p-2 bg-muted/50 rounded">
                            <input
                              type="checkbox"
                              defaultChecked={!topic.needs_review}
                              className="w-4 h-4"
                            />
                            <span className="flex-1">{topic.name}</span>
                            <span className="text-xs text-muted-foreground">pp. {topic.source_pages.join(', ')}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Events */}
                <div>
                  <h3 className="font-medium mb-2">Events / Dates</h3>
                  {reviewData.events.length === 0 ? (
                    <p className="text-sm text-muted-foreground">No events detected</p>
                  ) : (
                    <div className="space-y-2">
                      {reviewData.events.map((event, eventIdx) => (
                        <div key={eventIdx} className="flex items-center gap-2 p-2 bg-muted/50 rounded">
                          <input type="checkbox" defaultChecked={true} className="w-4 h-4" />
                          <span>{event.title}</span>
                          <span className="text-xs text-muted-foreground">{event.date || 'No date'}</span>
                          <span className="px-2 py-0.5 text-xs bg-secondary rounded">{event.type}</span>
                          <span className="text-xs text-muted-foreground">conf: {(event.confidence * 100).toFixed(0)}%</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="flex justify-end gap-2 border-t border-border pt-4">
                  <button onClick={() => { setReviewingId(null); setExtraction(null); }} className="btn-secondary">Cancel</button>
                  <button onClick={handleConfirmExtraction} className="btn-primary">Confirm & Save</button>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}