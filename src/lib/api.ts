import { createClient } from './supabase'

// Use production URL if available, otherwise fallback to localhost
const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000'

async function getAuthHeader(): Promise<Record<string, string>> {
  const supabase = createClient()
  const { data: { session } } = await supabase.auth.getSession()
  if (!session?.access_token) {
    throw new Error('No active session')
  }
  return {
    'Authorization': `Bearer ${session.access_token}`,
    'Content-Type': 'application/json',
  }
}

async function fetchWithAuth<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = await getAuthHeader()
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      ...headers,
      ...options.headers,
    },
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return response.json()
}

// Type definitions
interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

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

interface Subject {
  id: string
  name: string
  code: string | null
  semester: string | null
  credits: number | null
  is_active: boolean
  created_at: string
}

interface Topic {
  id: string
  subject_id: string
  unit: string
  name: string
  source_pages: number[]
  estimated_hours: number | null
  order_index: number
  is_confirmed: boolean
  created_at: string
}

interface UnitWithTopics {
  unit: string
  topics: Topic[]
}

interface AcademicEvent {
  id: string
  user_id: string
  subject_id: string
  title: string
  event_type: string
  date: string
  start_time: string | null
  end_time: string | null
  description: string | null
  source_document_id: string | null
  created_at: string
}

interface StudyTask {
  id: string
  user_id: string
  subject_id: string
  topic_id: string | null
  title: string
  start_at: string
  end_at: string
  duration_hours: number
  priority: number
  reason: string | null
  status: string
  created_at: string
}

interface PlanGenerationResponse {
  tasks: StudyTask[]
  conflicts: Record<string, unknown>[]
  warnings: string[]
}

interface RiskSummary {
  subject_id: string
  subject_name: string
  risk_level: string
  reason_codes: string[]
  evidence: Record<string, unknown>
  recommended_action: string
}

interface AnswerResponse {
  answer: string
  citations: Array<{ document_id: string; page: number; chunk_id: string }>
  insufficient_context: boolean
  conversation_id: string
}

interface ConversationMessage {
  role: 'user' | 'assistant'
  content: string
  citations: Array<{ document_id: string; page: number; chunk_id: string }>
  timestamp: string
}

interface ConversationListItem {
  id: string
  subject_id: string | null
  message_count: number
  updated_at: string
}

interface ConversationResponse {
  id: string
  user_id: string
  subject_id: string | null
  messages: ConversationMessage[]
  created_at: string
  updated_at: string
}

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

interface ChangeRadarDiff {
  event_id: string
  event_title: string
  subject_name: string
  changes: Array<{ field: string; old: string | null; new: string | null }>
  impact: Record<string, unknown>
}

interface ChangeLogEntry {
  id: string
  change_proposal_id: string
  event_id: string | null
  field_changed: string
  old_value: string | null
  new_value: string | null
  source_notice: string
  applied_at: string
}

interface PanicBucket {
  label: 'must_do' | 'if_time' | 'skip'
  topics: Array<{ topic_id: string; hours: number; reason: string }>
  total_hours: number
}

interface PanicModeResponse {
  buckets: PanicBucket[]
  total_available_hours: number
  total_required_hours: number
  rationale: string
}

interface PYQHeatmapEntry {
  topic_id: string
  topic_name: string
  unit: string
  frequency: number
  total_marks: number
  weight: number
}

interface PYQHeatmapResponse {
  subject_id: string
  papers_analyzed: number
  heatmap: PYQHeatmapEntry[]
}

interface SuccessResponse {
  success: boolean
  message: string | null
}

interface ProfileResponse {
  id: string
  user_id: string
  full_name: string | null
  email: string
  university: string | null
  semester: string | null
  timezone: string
  language: string
  daily_study_hours: number | null
  created_at: string
  updated_at: string
}

interface ExtractionResult {
  subject: { name: string; code: string | null }
  units: Array<{ name: string; topics: Array<{ name: string; source_pages: number[]; needs_review: boolean }> }>
  events: Array<{ title: string; date: string | null; type: string; source_pages: number[]; confidence: number }>
  uncertainties: string[]
}

export const api = {
  // Auth
  auth: {
    signup: (email: string, password: string, full_name?: string) =>
      fetch(`${API_BASE}/auth/signup`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, full_name }),
      }).then(r => r.json()),

    login: (email: string, password: string) =>
      fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      }).then(r => r.json()),

    logout: () => fetchWithAuth<SuccessResponse>('/auth/logout', { method: 'POST' }),
    me: () => fetchWithAuth<ProfileResponse>('/auth/me'),
    updateProfile: (data: Partial<ProfileResponse>) =>
      fetchWithAuth<ProfileResponse>('/auth/me', { method: 'PATCH', body: JSON.stringify(data) }),
  },

  // Documents
  documents: {
    upload: (file: File, documentType: string, subjectId?: string) => {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('document_type', documentType)
      if (subjectId) formData.append('subject_id', subjectId)

      return getAuthHeader().then(headers => {
        const { Authorization, ...rest } = headers
        return fetch(`${API_BASE}/documents/upload`, {
          method: 'POST',
          headers: { Authorization },
          body: formData,
        }).then(r => r.json())
      })
    },

    list: (params?: { page?: number; page_size?: number; document_type?: string; status?: string }) => {
      const searchParams = new URLSearchParams()
      if (params?.page) searchParams.set('page', params.page.toString())
      if (params?.page_size) searchParams.set('page_size', params.page_size.toString())
      if (params?.document_type) searchParams.set('document_type', params.document_type)
      if (params?.status) searchParams.set('status', params.status)
      return fetchWithAuth<PaginatedResponse<Document>>(`/documents?${searchParams.toString()}`)
    },

    get: (id: string) => fetchWithAuth<Document>(`/documents/${id}`),
    review: (id: string, data: Record<string, unknown>) =>
      fetchWithAuth<SuccessResponse>(`/documents/${id}/review`, { method: 'POST', body: JSON.stringify(data) }),
    getExtraction: (id: string) => fetchWithAuth<ExtractionResult>(`/documents/${id}/extraction`),
    view: (id: string) => fetchWithAuth<{ url: string }>(`/documents/${id}/view`),
  },

  // Subjects
  subjects: {
    list: () => fetchWithAuth<Subject[]>('/subjects'),
    get: (id: string) => fetchWithAuth<Subject>(`/subjects/${id}`),
    create: (data: { name: string; code?: string; semester?: string; credits?: number }) =>
      fetchWithAuth<Subject>('/subjects', { method: 'POST', body: JSON.stringify(data) }),
    update: (id: string, data: Partial<Subject>) =>
      fetchWithAuth<Subject>(`/subjects/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
    delete: (id: string) => fetchWithAuth<void>(`/subjects/${id}`, { method: 'DELETE' }),

    topics: {
      list: (subjectId: string) => fetchWithAuth<Topic[]>(`/subjects/${subjectId}/topics`),
      getUnits: (subjectId: string) => fetchWithAuth<UnitWithTopics[]>(`/subjects/${subjectId}/units`),
      create: (subjectId: string, data: Record<string, unknown>) =>
        fetchWithAuth<Topic>(`/subjects/${subjectId}/topics`, { method: 'POST', body: JSON.stringify(data) }),
      update: (topicId: string, data: Partial<Topic>) =>
        fetchWithAuth<Topic>(`/subjects/topics/${topicId}`, { method: 'PATCH', body: JSON.stringify(data) }),
      delete: (topicId: string) => fetchWithAuth<void>(`/subjects/topics/${topicId}`, { method: 'DELETE' }),
    },
  },

  // Planner
  planner: {
    events: {
      list: (subjectId?: string) =>
        fetchWithAuth<AcademicEvent[]>(`/planner/events${subjectId ? `?subject_id=${subjectId}` : ''}`),
      get: (id: string) => fetchWithAuth<AcademicEvent>(`/planner/events/${id}`),
      create: (data: Record<string, unknown>) =>
        fetchWithAuth<AcademicEvent>('/planner/events', { method: 'POST', body: JSON.stringify(data) }),
      update: (id: string, data: Partial<AcademicEvent>) =>
        fetchWithAuth<AcademicEvent>(`/planner/events/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
      delete: (id: string) => fetchWithAuth<void>(`/planner/events/${id}`, { method: 'DELETE' }),
    },

    tasks: {
      list: (subjectId?: string) =>
        fetchWithAuth<StudyTask[]>(`/planner/tasks${subjectId ? `?subject_id=${subjectId}` : ''}`),
      get: (id: string) => fetchWithAuth<StudyTask>(`/planner/tasks/${id}`),
      create: (data: Record<string, unknown>) =>
        fetchWithAuth<StudyTask>('/planner/tasks', { method: 'POST', body: JSON.stringify(data) }),
      update: (id: string, data: Partial<StudyTask>) =>
        fetchWithAuth<StudyTask>(`/planner/tasks/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
      delete: (id: string) => fetchWithAuth<void>(`/planner/tasks/${id}`, { method: 'DELETE' }),
    },

    generate: (data: Record<string, unknown>) =>
      fetchWithAuth<PlanGenerationResponse>('/planner/generate', { method: 'POST', body: JSON.stringify(data) }),
    replan: (reason: string) =>
      fetchWithAuth<PlanGenerationResponse>('/planner/replan', { method: 'POST', body: JSON.stringify({ reason }) }),
    risk: () => fetchWithAuth<RiskSummary[]>('/planner/risk'),
  },

  // Assistant
  assistant: {
    ask: (data: { question: string; subject_id?: string; document_ids?: string[]; language?: string }) =>
      fetchWithAuth<AnswerResponse>('/assistant/ask', { method: 'POST', body: JSON.stringify(data) }),
    conversations: {
      list: () => fetchWithAuth<ConversationListItem[]>('/assistant/conversations'),
      get: (id: string) => fetchWithAuth<ConversationResponse>(`/assistant/conversations/${id}`),
    },
  },

  // Change Radar
  changeRadar: {
    parse: (noticeText: string) =>
      fetchWithAuth<ChangeProposal>('/change-radar/parse', { method: 'POST', body: JSON.stringify({ notice_text: noticeText }) }),
    proposals: {
      list: () => fetchWithAuth<ChangeProposal[]>('/change-radar/proposals'),
      get: (id: string) => fetchWithAuth<ChangeProposal>(`/change-radar/proposals/${id}`),
      diff: (id: string) => fetchWithAuth<ChangeRadarDiff[]>(`/change-radar/proposals/${id}/diff`),
    },
    approve: (id: string, approvals: Record<string, unknown>[]) =>
      fetchWithAuth<ChangeLogEntry[]>(`/change-radar/proposals/${id}/approve`, {
        method: 'POST',
        body: JSON.stringify({ change_proposal_id: id, approvals }),
      }),
    reject: (id: string) =>
      fetchWithAuth<void>(`/change-radar/proposals/${id}/reject`, { method: 'POST' }),
    log: (limit = 50) => fetchWithAuth<ChangeLogEntry[]>(`/change-radar/log?limit=${limit}`),
  },

  // Panic Mode
  panicMode: {
    triage: (data: Record<string, unknown>) =>
      fetchWithAuth<PanicModeResponse>('/panic-mode/triage', { method: 'POST', body: JSON.stringify(data) }),
    topics: (subjectId: string) => fetchWithAuth<Topic[]>(`/panic-mode/topics/${subjectId}`),
  },

  // Papers
  papers: {
    upload: (data: Record<string, unknown>) =>
      fetchWithAuth<SuccessResponse>('/papers/upload', { method: 'POST', body: JSON.stringify(data) }),
    heatmap: (subjectId: string) => fetchWithAuth<PYQHeatmapResponse>(`/papers/heatmap/${subjectId}`),
    weights: (subjectId: string) => fetchWithAuth<Record<string, number>>(`/papers/weights/${subjectId}`),
  },
}