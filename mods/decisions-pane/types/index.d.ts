export type Link = { ref: string; url: string; label: string; state: string; ci: string }

export type Item = {
  id: string
  kind: 'question' | 'task'
  rank: number
  component: string
  components: string[]
  unblocks: number
  refs?: Record<string, string>
  pr?: string
  unblocks_ids?: { id: string; title: string; direct: boolean; thread?: boolean }[]
  waits: string[]
  recommended_only: boolean
  thread: string
  thread_title: string
  title: string
  question: string
  recommendation: string
  default_if_unanswered: string
  expect: string
  reply: string
  on_yes: string
  on_no: string
  after: string
  blocked: boolean
  asked: string
  link: Link | Record<string, never>
  thread_url: string
  stale: boolean
  brief: string
}

export type ThreadRow = {
  slug: string
  title: string
  status: string
  status_label: string
  components: string[]
  component: string
  open: string[]
  stale: boolean
}

export type Approval = {
  id: string
  kind: 'question' | 'task'
  thread: string
  thread_title: string
  title: string
  verdict: string
  comment: string
  approved: string
  state: 'approved' | 'in-progress'
  started_by: string
  action: string
  missing: string
  problem: string
  note: string
  acted_what: string
  stale: boolean
  age_hours: number
  link: { ref: string; url: string; label: string; state: string } | Record<string, never>
  thread_url: string
}

export type Issue = {
  number: number
  title: string
  labels: string[]
  created: string
  url: string
  thread: string
  thread_url: string
  component: string
  state: 'in-progress' | 'has-pr' | 'tracked' | 'untracked'
  pr: number | null
  claim: { state: string; by: string; since: string; what: string } | null
  age_days: number
  deferred_until: string
}

export type Attention = {
  id: string
  thread: string
  text: string
  fix: string
  scope?: 'issues' | 'decisions'
  kind?: 'open-pr' | 'untracked'
  issue?: number
  suggested_thread?: string
}

export type Pending = {
  generated: string
  items: Item[]
  approved?: Approval[]
  acted?: string[]
  acted_text?: Record<string, string>
  attention?: Attention[]
  issues?: Issue[]
  threads: ThreadRow[]
}

export type Answered = { id: string; verdict: string; text: string }

export type Outcome = {
  isError: boolean
  text: string
  action?: string
  command?: string
  full?: string
}

declare module 'claude-code' {
  interface PluginState {
    'carto-decisions': {
      isActive: Shaped<boolean>
      data: Shaped<Pending | null>
      loadError: Shaped<string>
      outcomes: Shaped<Record<string, Outcome>>
      expanded: Shaped<string[]>
      noting: Shaped<string[]>
      drafts: Shaped<Record<string, string>>
      answered: Shaped<Answered[]>
      behind: Shaped<number | null>
      syncing: Shaped<boolean>
      unpushed: Shaped<number>
      refreshedAt: Shaped<string>
      syncedAt: Shaped<string>
      paused: Shaped<boolean>
      tab: Shaped<'decisions' | 'issues'>
      confirming: Shaped<string>
      quick: Shaped<{ isOpen: boolean; preview: string; argv: string[] }>
    }
  }
}
