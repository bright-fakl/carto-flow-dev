export type Link = { ref: string; url: string; label: string; state: string; ci: string }

export type Item = {
  id: string
  kind: 'question' | 'task'
  rank: number
  component: string
  components: string[]
  unblocks: number
  refs?: Record<string, string>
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

export type Pending = { generated: string; items: Item[]; threads: ThreadRow[] }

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
    }
  }
}
