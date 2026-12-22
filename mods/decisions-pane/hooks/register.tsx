import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register, Timer } from 'claude-code'

import type { Answered, Approval, Attention, Issue, Item, Outcome, Pending } from '../types'

const PANE = 'carto-decisions'
const RULES =
  'https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md'

// Change a tag when the shape of its value changes: it declines what an
// earlier version stored, which outlives a reload.
const isActive = atom({ plugin: 'carto-decisions', key: 'isActive' } as const, false, {
  shape: 'active-1',
})
const data = atom({ plugin: 'carto-decisions', key: 'data' } as const, null, {
  shape: 'data-1',
})
const loadError = atom({ plugin: 'carto-decisions', key: 'loadError' } as const, '', {
  shape: 'load-error-1',
})
const outcomes = atom({ plugin: 'carto-decisions', key: 'outcomes' } as const, {}, {
  shape: 'outcomes-1',
})
const expanded = atom({ plugin: 'carto-decisions', key: 'expanded' } as const, [], {
  shape: 'expanded-1',
})
const noting = atom({ plugin: 'carto-decisions', key: 'noting' } as const, [], {
  shape: 'noting-1',
})
const drafts = atom({ plugin: 'carto-decisions', key: 'drafts' } as const, {}, {
  shape: 'drafts-1',
})
const behind = atom({ plugin: 'carto-decisions', key: 'behind' } as const, null, {
  shape: 'behind-1',
})
const syncing = atom({ plugin: 'carto-decisions', key: 'syncing' } as const, false, {
  shape: 'syncing-1',
})
const answered = atom({ plugin: 'carto-decisions', key: 'answered' } as const, [], {
  shape: 'answered-1',
})
const unpushed = atom({ plugin: 'carto-decisions', key: 'unpushed' } as const, 0, {
  shape: 'unpushed-1',
})

const refreshedAt = atom({ plugin: 'carto-decisions', key: 'refreshedAt' } as const, '', {
  shape: 'refreshed-at-1',
})
const syncedAt = atom({ plugin: 'carto-decisions', key: 'syncedAt' } as const, '', {
  shape: 'synced-at-1',
})
const paused = atom({ plugin: 'carto-decisions', key: 'paused' } as const, false, {
  shape: 'paused-1',
})

const tab = atom({ plugin: 'carto-decisions', key: 'tab' } as const, 'decisions', {
  shape: 'tab-1',
})
const confirming = atom({ plugin: 'carto-decisions', key: 'confirming' } as const, '', {
  shape: 'confirming-2',
})
const quick = atom(
  { plugin: 'carto-decisions', key: 'quick' } as const,
  { isOpen: false, preview: '', argv: [] },
  { shape: 'quick-1' },
)

type Dollar = EngineInterface

/** Commands that are running (answer, undo, push, sync, tell, mark acted, withdraw): the timed refresh waits. */
let running = 0

/** Local time as hh:mm (24 h, no seconds). */
export const clockText = (ms: number): string => {
  const at = new Date(ms)

  return `${String(at.getHours()).padStart(2, '0')}:${String(at.getMinutes()).padStart(2, '0')}`
}

/** "refreshed hh:mm · synced hh:mm"; a part is left out until it has happened. */
export const stampText = (refreshed: string, synced: string): string =>
  [refreshed === '' ? '' : `refreshed ${refreshed}`, synced === '' ? '' : `synced ${synced}`]
    .filter(part => part !== '')
    .join(' · ')

/** A setting in whole numbers: the default when it is no number, 0 (off) when negative. */
export const interval = (value: unknown, fallback: number): number =>
  typeof value === 'number' && Number.isFinite(value) ? Math.max(0, Math.floor(value)) : fallback

/** Writes an atom only when its value changed, so a timed read does not redraw the pane. */
const setIfChanged = async <T,>($: Dollar, get: () => Promise<T>, set: () => Promise<unknown>, next: T): Promise<void> => {
  if (JSON.stringify(await get()) !== JSON.stringify(next)) {
    await set()
  }
}
type Config = { repo: string; isOffline: boolean }

const text = (value: unknown): string => (typeof value === 'string' ? value : '')

/** The configured entries: comma or newline separated, no trailing slash. */
export const entries = (list: string): string[] =>
  list
    .split(/[,\n]/)
    .map(one => one.trim().replace(/\/+$/, ''))
    .filter(one => one !== '')

/**
 * Whether a working directory belongs to the project: it lies inside the
 * threads checkout, or inside a configured absolute path, or has a folder of a
 * configured name in its path. Nothing is active without a threads checkout.
 */
export const isProjectDir = (
  cwd: string,
  repoPath: string,
  projectPaths: string,
): boolean => {
  const repo = repoPath.trim().replace(/\/+$/, '')
  if (repo === '') {
    return false
  }
  const dir = cwd.replace(/\/+$/, '')
  const parts = dir.split('/')

  return [repo, ...entries(projectPaths)].some(entry =>
    entry.includes('/')
      ? dir === entry || dir.startsWith(`${entry}/`)
      : parts.includes(entry),
  )
}

/** The same sentence as the web pages' legend (scripts/build_threads.py). */
const ORDER_RULE =
  'Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.'

/** "unblocks D-4, T-3, D-6 +2": the first three ids that wait for the item, nearest first. */
export const unblocksText = (one: Item): string => {
  const list = one.unblocks_ids ?? []
  if (list.length === 0) {
    return (one.unblocks ?? 0) > 0 ? `unblocks ${one.unblocks}` : ''
  }
  const more = list.length - 3

  return `unblocks ${list
    .slice(0, 3)
    .map(x => x.id)
    .join(', ')}${more > 0 ? ` +${more}` : ''}`
}

const kindLabel = (one: Item): string =>
  one.kind === 'task' ? 'Task' : one.recommended_only ? 'Recommended' : 'Decision'

const kindColor = (one: Item): 'success' | 'warning' | 'permission' =>
  one.kind === 'task' ? 'success' : one.recommended_only ? 'warning' : 'permission'

/**
 * The items grouped by primary component. The builder already ordered the
 * items and so the groups: a group is where its first item is.
 */
export const componentGroups = (
  items: Item[],
): { name: string; items: Item[] }[] => {
  const groups: { name: string; items: Item[] }[] = []
  for (const one of items) {
    const name = one.component || 'other'
    const group = groups.find(g => g.name === name)
    if (group === undefined) {
      groups.push({ name, items: [one] })
    } else {
      group.items.push(one)
    }
  }

  return groups
}

const counts = (pending: Pending) => {
  const tasks = pending.items.filter(one => one.kind === 'task').length

  return { decisions: pending.items.length - tasks, tasks }
}

/** The age line of the pane: the date of pending.json and the commits behind origin (nothing without an upstream). */
export const ageText = (pending: Pending | null, late: number | null): string => {
  const parts = [pending === null ? 'no pending.json' : `pending.json of ${pending.generated}`]
  if (late !== null) {
    parts.push(late === 0 ? 'up to date with origin' : `${late} commit${late === 1 ? '' : 's'} behind origin`)
  }

  return parts.join(' · ')
}

const plural = (n: number, one: string) => `${n} ${one}${n === 1 ? '' : 's'}`

/** The one-line summary for the status line; undefined when nothing is open. */
export const statusText = (pending: Pending | null): string | undefined => {
  if (pending === null) {
    return undefined
  }
  const { decisions, tasks } = counts(pending)
  if (decisions + tasks === 0) {
    return undefined
  }

  return `${plural(decisions, 'decision')}, ${plural(tasks, 'task')}`
}

/** One row of the Answered list: an approval that is not done, an answer not pushed, or both (joined on the id). */
export type AnswerRow = { id: string; approval?: Approval; recorded?: Answered; isActed: boolean; actedText?: string }

/** The union of the live approvals and the answers not pushed; an item in both appears once, approvals first. */
export const answeredRows = (pending: Pending, recorded: Answered[]): AnswerRow[] => {
  const acted = new Set(pending.acted ?? [])
  const rows: AnswerRow[] = (pending.approved ?? []).map(approval => ({
    id: approval.id,
    approval,
    recorded: recorded.find(one => one.id === approval.id),
    isActed: false,
  }))
  const seen = new Set(rows.map(row => row.id))
  for (const one of recorded) {
    if (!seen.has(one.id)) {
      seen.add(one.id)
      rows.push({ id: one.id, recorded: one, isActed: acted.has(one.id), actedText: pending.acted_text?.[one.id] })
    }
  }

  return rows
}

/** Whether `answer.py --undo` accepts the item: not pushed, and no approval or a plain one (no claim, note or action). */
export const canUndo = (row: AnswerRow): boolean => {
  if (row.recorded === undefined || row.isActed) {
    return false
  }
  const one = row.approval

  return one === undefined || (one.state === 'approved' && one.note === '' && one.acted_what === '')
}

/** A finding about an open issue: listed on the Issues tab only. */
export const isIssueFinding = (one: Attention): boolean => one.scope === 'issues' || one.id.startsWith('issue:')

/** The header of the pane: the open items, the approved ones that wait for an action, what needs attention. */
export const headerText = (pending: Pending | null, answered?: number): string => {
  if (pending === null) {
    return 'Decisions'
  }
  const parts: string[] = []
  const open = statusText(pending)
  if (open !== undefined) {
    parts.push(open)
  }
  const approved = answered ?? pending.approved?.length ?? 0
  if (approved > 0) {
    parts.push(answered === undefined ? `${approved} approved, waiting for action` : `${approved} answered`)
  }
  const attention = (pending.attention ?? []).filter(one => !isIssueFinding(one)).length
  if (attention > 0) {
    parts.push(`${attention} need${attention === 1 ? 's' : ''} attention`)
  }

  return parts.join(', ') || 'Nothing open'
}

/** The short answer of `/carto-decisions`: the pane shows the items, so the chat gets one line. */
export const commandText = (pending: Pending | null, error: string): string => {
  if (pending === null) {
    return `No data: ${error || 'threads/pending.json was not read'}.`
  }

  return statusText(pending) ? `Decisions pane opened: ${statusText(pending)} open.` : 'No open decisions or tasks.'
}

/** The prompt that "Discuss" puts in the box: complete without this session. */
export const discussPrompt = (one: Item): string =>
  [
    `Let's go through open item ${one.id} of the carto-flow threads (thread: ${one.thread_title}).`,
    `Item: ${one.title}`,
    one.recommendation && `Recommendation: ${one.recommendation}`,
    (one.unblocks_ids ?? []).length > 0 &&
      `Unblocks: ${(one.unblocks_ids ?? []).map(x => `${x.id} (${x.title})`).join('; ')}`,
    `Read threads/digest.md and the brief of ${one.id} in threads/pending.json in the threads checkout first, and the working rules (${RULES}).`,
    `Discuss it with me; do not answer it yourself. I record the answer with the Decisions pane or python3 scripts/answer.py ${one.id} <answer>.`,
  ]
    .filter(Boolean)
    .join('\n')

/** The border color and the label of each issue state (the legend names them). */
const STATE_COLOR = {
  'in-progress': 'success',
  'has-pr': 'permission',
  tracked: 'suggestion',
  untracked: 'warning',
} as const
const STATE_LABEL = { 'in-progress': 'in progress', 'has-pr': 'has PR', tracked: 'tracked', untracked: 'untracked' } as const

export const ISSUE_LEGEND =
  'tracked: in a thread of carto-flow-dev; untracked: in no thread; in progress: claimed; has PR: an open PR closes it'

/** The issue states in the order of the Issues tab. */
export const ISSUE_ORDER = ['in-progress', 'has-pr', 'tracked', 'untracked']

/** The open issues grouped by component: in-progress, has-pr, tracked, untracked; within a state the oldest first. */
export const issueGroups = (issues: Issue[]): { name: string; items: Issue[] }[] => {
  const rank = (one: Issue) => ISSUE_ORDER.indexOf(one.state)
  const sorted = [...issues].sort(
    (a, b) => rank(a) - rank(b) || b.age_days - a.age_days || a.number - b.number,
  )
  const groups: { name: string; items: Issue[] }[] = []
  for (const one of sorted) {
    const name = one.component || 'other'
    const group = groups.find(g => g.name === name)
    if (group === undefined) {
      groups.push({ name, items: [one] })
    } else {
      group.items.push(one)
    }
  }

  return groups
}

/** The numbers of the Issues tab and the Decisions tab: open items, open issues, findings about issues. */
export const tabCounts = (pending: Pending | null) => ({
  decisions: pending?.items.length ?? 0,
  issues: pending?.issues?.length ?? 0,
  issueAttention: (pending?.attention ?? []).filter(isIssueFinding).length,
})

const issueNumbers = (numbers: number[]): number[] => [
  ...new Set(numbers.filter(n => Number.isInteger(n) && n > 0)),
]

/** The fixed message that "Start" submits: only the issue numbers go into it, never issue text. */
export const startPrompt = (numbers: number[]): string => {
  const list = issueNumbers(numbers)
  const one = list.length === 1

  return (
    `Start work on ${one ? `issue ${list[0]}` : `issues ${list.join(', ')} (one at a time)`}: ` +
    `read the ${one ? 'issue' : 'issues'} and ${one ? 'its' : 'their'} thread; ` +
    `if ${one ? 'it has' : 'one has'} no thread, add ${one ? 'it' : 'it'} to one (or start one); ` +
    'if the approach is unclear, put it as one question D-n and wait; otherwise start. ' +
    'Record progress with answer.py/issues.py.'
  )
}

/** What "Discuss" puts in the prompt box for an issue: the number only. */
export const discussIssuePrompt = (number: number): string =>
  `Let's discuss issue ${number} of bright-fakl/carto-flow before any work starts. ` +
  `Read it (gh issue view ${number} -R bright-fakl/carto-flow) and its thread in the threads checkout, ` +
  'then ask me what is unclear. Do not start work; if we decide to, I press Start in the Decisions pane.'

/** What "New issue" puts in the prompt box (not submitted). */
export const NEW_ISSUE_PROMPT =
  "I want to open a new issue. Let's discuss it first: ask me what you need to know, propose a title, " +
  'description, component and thread, show me the draft, and only after I confirm create it with ' +
  '`python3 scripts/issues.py new ... --yes` in carto-flow-dev.'

const tail = (output: string): string => {
  const lines = output.trim().split('\n')

  return lines.slice(-6).join('\n').slice(-600)
}

/**
 * The answers in the commits ahead of the upstream, oldest first, from
 * `git log --reverse --format=%x1e%s%x1f%b @{u}..HEAD`: the subject of an
 * answer commit is "decision D-1: yes" (several: "decisions D-1: yes, T-2:
 * merge"), its body has a line "D-1: <question>"; an "undo decision D-1"
 * commit removes the id again.
 */
export const parseAnswered = (log: string): Answered[] => {
  const list: Answered[] = []
  for (const record of log.split('\x1e')) {
    const [subject = '', body = ''] = record.split('\x1f')
    const head = subject.trim()
    if (/^approval [DT]-\d+: withdrawn/.test(head)) {
      const id = /^approval ([DT]-\d+)/.exec(head)?.[1]
      const keep = list.filter(one => one.id !== id)
      list.length = 0
      list.push(...keep)
    } else if (/^undo decisions? /.test(head)) {
      const gone: string[] = head.match(/[DT]-\d+/g) ?? []
      const keep = list.filter(one => !gone.includes(one.id))
      list.length = 0
      list.push(...keep)
    } else if (/^decisions? /.test(head)) {
      const texts = new Map<string, string>()
      for (const line of body.split('\n')) {
        const m = /^([DT]-\d+): (.*)$/.exec(line.trim())
        if (m?.[1] !== undefined) {
          texts.set(m[1], m[2] ?? '')
        }
      }
      for (const m of head.matchAll(/([DT]-\d+): ([^\s,]+)/g)) {
        const id = m[1] ?? ''
        list.push({ id, verdict: m[2] ?? '', text: texts.get(id) ?? '' })
      }
    }
  }

  return list
}

export type Segment = { text: string; href?: string }

const REPO_NAMES: Record<string, string> = {
  'carto-flow': 'bright-fakl/carto-flow',
  'carto-flow-dev': 'bright-fakl/carto-flow-dev',
  isotile: 'bright-fakl/isotile',
}
const REFERENCE =
  /(https?:\/\/[^\s<>"')\]]+)|([\w.-]+\/[\w.-]+#\d+)|\b(carto-flow-dev|carto-flow|isotile) #(\d+)|\b(PRs?|issues?) (\d+(?:(?:,| and|, and) \d+)*)|(?<![\w/&])#(\d+)/g

/**
 * One line cut into plain text and link segments, as the web page links a
 * brief: URLs (trailing punctuation stays outside), `owner/repo#N`,
 * `carto-flow #N` (also carto-flow-dev and isotile), and `PR N`, `issue N`,
 * `#N` only when `refs` (number to URL: the items of the thread) has N.
 */
export const segments = (line: string, refs: Record<string, string>): Segment[] => {
  const out: Segment[] = []
  let pos = 0
  const plain = (text: string) => {
    if (text !== '') {
      const last = out.at(-1)
      if (last !== undefined && last.href === undefined) {
        last.text += text
      } else {
        out.push({ text })
      }
    }
  }
  for (const m of line.matchAll(REFERENCE)) {
    plain(line.slice(pos, m.index))
    pos = (m.index ?? 0) + m[0].length
    if (m[1] !== undefined) {
      const url = m[1].replace(/[.,;:]+$/, '')
      out.push({ text: url, href: url })
      plain(m[1].slice(url.length))
    } else if (m[2] !== undefined) {
      const [repo = '', num = ''] = m[2].split('#')
      out.push({ text: m[2], href: `https://github.com/${repo}/issues/${num}` })
    } else if (m[3] !== undefined) {
      out.push({
        text: m[0],
        href: `https://github.com/${REPO_NAMES[m[3]] ?? m[3]}/issues/${m[4] ?? ''}`,
      })
    } else if (m[5] !== undefined) {
      plain(`${m[5]} `)
      let at = 0
      const list = m[6] ?? ''
      for (const n of list.matchAll(/\d+/g)) {
        plain(list.slice(at, n.index))
        const href = refs[n[0]]
        if (href === undefined) {
          plain(n[0])
        } else {
          out.push({ text: n[0], href })
        }
        at = (n.index ?? 0) + n[0].length
      }
    } else {
      const href = refs[m[7] ?? '']
      if (href === undefined) {
        plain(m[0])
      } else {
        out.push({ text: m[0], href })
      }
    }
  }
  plain(line.slice(pos))

  return out
}

/** The thread's numbers with their URLs; the item's own link is added when the data has no `refs`. */
const itemRefs = (one: Item): Record<string, string> => {
  const own = one.link as { url?: string; label?: string }
  const mine = own.url !== undefined && own.label !== undefined ? { [own.label.replace(/^#/, '')]: own.url } : {}

  return { ...mine, ...(one.refs ?? {}) }
}

export type BriefBlock =
  | { type: 'rows'; rows: { label: string; lines: string[]; items: string[] }[] }
  | { type: 'para'; lines: string[] }
  | { type: 'list'; items: string[] }

const LABEL = /^([A-Z][A-Za-z]*(?: [A-Za-z/()-]+){0,5}):(?:\s+(\S.*))?$/
const LISTED = /^\s*(?:[-*]|\d+[.)])\s+(\S.*)$/

/**
 * The line structure of a brief, the same rule as `brief_structured` in
 * scripts/build_threads.py: "Label: text" lines (a capitalized label of at
 * most 6 words) start a row, "- ", "* " and "1. " lines are list items (under
 * a label of the same paragraph, else a list of their own), other lines go
 * with the row above in the same paragraph or form a paragraph. Blank lines
 * separate paragraphs. Empty when the text has no label and no list.
 */
export const parseBrief = (brief: string): BriefBlock[] => {
  const out: BriefBlock[] = []
  let rows: { label: string; lines: string[]; items: string[] }[] = []
  let structured = false
  const flushRows = () => {
    if (rows.length > 0) {
      out.push({ type: 'rows', rows })
      rows = []
    }
  }
  for (const para of brief.trim().split(/\n\s*\n/)) {
    const loose: string[] = []
    let items: string[] = []
    let mine = 0
    for (const line of para.split('\n')) {
      if (line.trim() === '') {
        continue
      }
      const listed = LISTED.exec(line)
      const labeled = LABEL.exec(line.trim())
      const row = rows.at(-1)
      if (listed?.[1] !== undefined) {
        structured = true
        if (mine > 0 && row !== undefined) {
          row.items.push(listed[1])
        } else {
          items.push(listed[1])
        }
      } else if (labeled?.[1] !== undefined) {
        structured = true
        if (items.length > 0) {
          out.push({ type: 'list', items })
          items = []
        }
        rows.push({ label: labeled[1], lines: labeled[2] ? [labeled[2]] : [], items: [] })
        mine += 1
      } else if (mine > 0 && row !== undefined && row.items.length === 0) {
        row.lines.push(line.trim())
      } else {
        loose.push(line.trim())
      }
    }
    if (items.length > 0) {
      out.push({ type: 'list', items })
    }
    if (loose.length > 0) {
      flushRows()
      out.push({ type: 'para', lines: loose })
    }
  }
  flushRows()

  return structured ? out : []
}

/** An error outcome with what "Copy details" needs: the action, the command and the whole text. */
const failure = (
  text: string,
  action: string,
  command: string,
  full = text,
): Outcome => ({ isError: true, text, action, command, full: full.slice(-4000) })

/**
 * The one line under an error that says what to do, chosen from the text of
 * the failing script. The first row that matches wins, so the order matters.
 * An empty step means the message already says why (answer.py refusals).
 */
export const NEXT_STEPS: { match: RegExp; step: string }[] = [
  {
    match: /not a generated file|conflict in (?!generated)\S*thread\.toml/,
    step: 'Nothing was changed. Ask an agent to resolve it; both versions are in git.',
  },
  {
    match: /autostash/i,
    step: 'Nothing is lost: the changes are in `git stash list` in the checkout. Ask an agent.',
  },
  {
    match: /needed more than \d+ steps|rebase --continue failed|rebase did not finish/,
    step: 'The rebase was aborted and nothing changed. Ask an agent.',
  },
  {
    match: /rebuild failed|the build failed/,
    step: 'The thread files are fine. Run `python3 scripts/build_threads.py --root <checkout>` to see the error, or ask an agent.',
  },
  {
    match: /is not answered|is pushed|was edited after|not in the history|already answered|no such id|is answered with yes or no|is given twice|answer block is not|takes ids such as/,
    step: '',
  },
  {
    match: /not delivered/,
    step: 'The answers are recorded and listed under Approved. Press Tell again, or tell the agent yourself.',
  },
  {
    match: /is not approved|is already in progress|cannot be withdrawn|is acted|Say what was done|Give the reason|original question/,
    step: '',
  },
  {
    match: /rejected|non-fast-forward|fetch first/,
    step: 'Press Refresh, then Push again.',
  },
  {
    match: /Could not resolve host|unable to access|Connection (refused|timed out|reset)|Authentication failed|Permission denied|Could not read from remote|^fatal: unable|remote:/m,
    step: 'Your answers are safe locally. Press Refresh later.',
  },
]
const OTHER_STEP = 'Copy the details and ask an agent.'

export const nextStep = (text: string): string =>
  NEXT_STEPS.find(row => row.match.test(text))?.step ?? OTHER_STEP

const load = async ($: Dollar, cfg: Config): Promise<void> => {
  let pending: Pending | null = null
  let error = ''
  try {
    const raw = await $.fs.read(`${cfg.repo}/threads/pending.json`)
    pending = JSON.parse(typeof raw === 'string' ? raw : '') as Pending
    if (!Array.isArray(pending.items)) {
      pending = null
      error = 'threads/pending.json has no items list'
    }
  } catch {
    error = 'threads/pending.json could not be read; run scripts/build_threads.py in the threads checkout'
  }
  await setIfChanged($, () => read($, data), () => update($, data, () => pending), pending)
  await setIfChanged($, () => read($, loadError), () => update($, loadError, () => error), error)
  $.ui.status(statusText(pending))
  const stamp = clockText(await $.clock.now())
  if (error === '' && (await read($, refreshedAt)) !== stamp) {
    await update($, refreshedAt, () => stamp)
  }
  try {
    const ahead = await $.process.run(
      ['git', 'rev-list', '--count', '@{u}..HEAD'],
      { cwd: cfg.repo },
    )
    const count = ahead.exitCode === 0 ? Number.parseInt(ahead.stdout, 10) || 0 : 0
    await setIfChanged($, () => read($, unpushed), () => update($, unpushed, () => count), count)
  } catch {
    await setIfChanged($, () => read($, unpushed), () => update($, unpushed, () => 0), 0)
  }
  try {
    const log = await $.process.run(
      ['git', 'log', '--reverse', '--format=%x1e%s%x1f%b', '@{u}..HEAD'],
      { cwd: cfg.repo },
    )
    const list = log.exitCode === 0 ? parseAnswered(log.stdout) : []
    await setIfChanged($, () => read($, answered), () => update($, answered, () => list), list)
  } catch {
    await setIfChanged($, () => read($, answered), () => update($, answered, () => []), [])
  }
}

const git = ($: Dollar, cfg: Config, argv: string[], timeoutMs = 60000) =>
  $.process.run(['git', ...argv], { cwd: cfg.repo, timeoutMs })

/** Commits of the upstream not in HEAD; null when there is no upstream. */
const countBehind = async ($: Dollar, cfg: Config): Promise<number | null> => {
  try {
    const ran = await git($, cfg, ['rev-list', '--count', 'HEAD..@{u}'])

    return ran.exitCode === 0 ? Number.parseInt(ran.stdout, 10) || 0 : null
  } catch {
    return null
  }
}

/**
 * `python3 scripts/sync.py` in the checkout: `git pull --rebase --autostash`;
 * when the rebase stops only on generated files (pages, digest, pending.json)
 * it takes upstream's copies, finishes the rebase and rebuilds the pages; any
 * other conflict aborts the rebase and leaves everything as it was. Nothing is
 * pushed or discarded. Returns whether the checkout is current.
 */
const pull = async ($: Dollar, cfg: Config): Promise<boolean> => {
  const argv = [
    'python3',
    'scripts/sync.py',
    '--root',
    cfg.repo,
    ...(cfg.isOffline ? ['--offline'] : []),
  ]
  try {
    const ran = await $.process.run(argv, { cwd: cfg.repo, timeoutMs: 300000 })
    if (ran.exitCode === 0) {
      await update($, outcomes, list => {
        const { _sync: _gone, ...rest } = list
        return rest
      })
      await update($, behind, () => 0)
      if (ran.stdout.includes('generated-file conflicts')) {
        $.ui.toast('Rebased local answers; generated files rebuilt')
      }

      return true
    }
    await setOutcome(
      $,
      '_sync',
      failure(
        `sync failed: ${tail(ran.stderr || ran.stdout) || `exit ${ran.exitCode}`}`,
        'sync (Refresh)',
        argv.join(' '),
        ran.stderr || ran.stdout,
      ),
    )
  } catch (error) {
    await setOutcome(
      $,
      '_sync',
      failure(`sync did not run: ${String(error)}`.slice(0, 600), 'sync (Refresh)', argv.join(' ')),
    )
  }

  return false
}

/**
 * Fetch, pull when there is an upstream, then read the file again. A failing
 * pull shows git's text and the file is read anyway.
 */
const syncRaw = async ($: Dollar, cfg: Config): Promise<void> => {
  await update($, syncing, () => true)
  let isOk = true
  try {
    await git($, cfg, ['fetch']).catch(() => undefined)
    const ahead = await countBehind($, cfg)
    await setIfChanged($, () => read($, behind), () => update($, behind, () => ahead), ahead)
    if (ahead !== null) {
      isOk = await pull($, cfg)
    }
  } finally {
    await update($, syncing, () => false)
  }
  // A failed sync stops the timed sync until Refresh is pressed.
  await setIfChanged($, () => read($, paused), () => update($, paused, () => !isOk), !isOk)
  if (isOk) {
    const stamp = clockText(await $.clock.now())
    await update($, syncedAt, () => stamp)
  }
  await load($, cfg)
}

const setOutcome = ($: Dollar, id: string, outcome: Outcome | null) =>
  update($, outcomes, list => {
    const { [id]: _gone, ...rest } = list
    return outcome === null ? rest : { ...rest, [id]: outcome }
  })

/** An answer that must be passed on to the hosting session. */
export type Told = { id: string; verdict: string; comment: string }

export const DEBOUNCE_MS = 5000
const MAX_COMMENT = 300

/** The reviewer's own comment on one line, control characters removed, cut to a fixed length. */
export const cleanComment = (comment: string): string =>
  // eslint-disable-next-line no-control-regex
  comment.replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, MAX_COMMENT)

/**
 * The one message that asks the hosting session to act on recorded answers.
 *
 * Only ids, verdicts and the reviewer's own comment go into it: never the
 * brief, the recommendation or any text an agent wrote into the thread file.
 * The session reads this message as coming from the reviewer, so text that an
 * agent wrote must not travel through it (it would be an instruction nobody
 * approved). The session reads the actions from the files in the checkout
 * (digest.md and the thread file), where they are recorded and versioned.
 */
export const approvalsPrompt = (list: Told[]): string => {
  const safe = list.filter(one => /^[DT]-\d+$/.test(one.id))
  const verdict = (word: string) => (/^[A-Za-z][\w-]{0,19}$/.test(word) ? word : 'done')
  const parts = safe.map(one => {
    const comment = cleanComment(one.comment)

    return comment === ''
      ? `${one.id} ${verdict(one.verdict)}`
      : `${one.id} ${verdict(one.verdict)} (comment: ${comment})`
  })
  const ids = safe.map(one => one.id).join(', ')

  return (
    `Approvals recorded: ${parts.join('; ')}. ` +
    `Act on them as the thread files say (digest.md, items ${ids}), then run answer.py --acted for each; ` +
    'for a PR task verify CI and mergeability first and tell the reviewer if it cannot be done.'
  )
}

/** What waits to be told, and the one timer that sends it; both module-level so a reload or the session end can clear them. */
const outbox: { items: Told[]; timer: Timer | null; failed: Told[] } = { items: [], timer: null, failed: [] }

export const clearOutbox = (): void => {
  outbox.timer?.cancel()
  outbox.timer = null
  outbox.items = []
}

/** Submits the message to the hosting session; an error row (with Tell again) when it did not go in. */
export const tellRaw = async ($: Dollar, list: Told[]): Promise<void> => {
  if (list.length === 0) {
    return
  }
  const message = approvalsPrompt(list)
  let problem = ''
  try {
    const sent = await $.prompt.submit({ text: message })
    if ('drop' in sent && typeof sent.drop === 'string') {
      problem = `the session refused the message: ${sent.drop}`
    }
  } catch (error) {
    problem = String(error).slice(0, 300)
  }
  if (problem === '') {
    outbox.failed = []
    await setOutcome($, '_tell', null)

    return
  }
  outbox.failed = list
  await setOutcome(
    $,
    '_tell',
    failure(
      `The message to the session was not delivered: ${problem}`,
      'tell the session',
      'prompt.submit',
      `${problem}\n\n${message}`,
    ),
  )
}

/** Debounce: answers given within DEBOUNCE_MS of each other go out as one message. */
const enqueue = ($: Dollar, told: Told): void => {
  outbox.items = [...outbox.items.filter(one => one.id !== told.id), told]
  outbox.timer?.cancel()
  outbox.timer = $.clock.after(DEBOUNCE_MS, () => {
    const list = outbox.items
    outbox.items = []
    outbox.timer = null
    void tell($, list)
  })
}

/** Approval commands (acted, withdraw) with the same error handling as an answer. */
const approvalCommandRaw = async (
  $: Dollar,
  cfg: Config,
  id: string,
  flag: '--acted' | '--withdraw',
  words: string,
): Promise<void> => {
  const label = flag === '--acted' ? 'mark acted' : 'withdraw'
  const argv = [
    'python3',
    'scripts/answer.py',
    '--root',
    cfg.repo,
    ...(cfg.isOffline ? ['--offline'] : []),
    flag,
    id,
    words.trim(),
    ...(flag === '--acted' ? ['--who', 'reviewer'] : []),
  ]
  if (words.trim() === '') {
    await setOutcome($, id, failure(flag === '--acted' ? 'Say what was done: the text is recorded.' : 'Give the reason: it is recorded in the timeline.', label, argv.join(' ')))

    return
  }
  await setOutcome($, id, { isError: false, text: 'Recording...' })
  try {
    const ran = await $.process.run(argv, { cwd: cfg.repo, timeoutMs: 180000 })
    if (ran.exitCode !== 0) {
      await setOutcome(
        $,
        id,
        failure(
          tail(ran.stderr || ran.stdout) || `scripts/answer.py exited with ${ran.exitCode}`,
          `${label} ${id}`,
          argv.join(' '),
          ran.stderr || ran.stdout,
        ),
      )
      await load($, cfg)

      return
    }
    await setOutcome($, id, null)
    await update($, noting, list => list.filter(x => x !== `${flag.slice(2)}:${id}`))
    $.ui.toast(flag === '--acted' ? `${id}: marked done` : `${id}: reopened as a question`)
  } catch (error) {
    await setOutcome(
      $,
      id,
      failure(`scripts/answer.py did not run: ${String(error)}`.slice(0, 600), `${label} ${id}`, argv.join(' ')),
    )

    return
  }
  await load($, cfg)
}

const answerRaw = async (
  $: Dollar,
  cfg: Config,
  one: Item,
  verdict: string,
  comment: string,
): Promise<void> => {
  await setOutcome($, one.id, { isError: false, text: 'Recording...' })
  const token = comment.trim() === '' ? `${one.id} ${verdict}` : `${one.id} ${verdict}, ${comment.trim()}`
  const argv = [
    'python3',
    'scripts/answer.py',
    '--root',
    cfg.repo,
    ...(cfg.isOffline ? ['--offline'] : []),
    token,
  ]
  try {
    const ran = await $.process.run(argv, { cwd: cfg.repo, timeoutMs: 180000 })
    if (ran.exitCode !== 0) {
      await setOutcome(
        $,
        one.id,
        failure(
          tail(ran.stderr || ran.stdout) || `scripts/answer.py exited with ${ran.exitCode}`,
          `answer ${token}`,
          argv.join(' '),
          ran.stderr || ran.stdout,
        ),
      )

      return
    }
    await setOutcome($, one.id, null)
    await update($, noting, list => list.filter(x => x !== one.id))
    $.ui.toast(`${one.id}: ${verdict} recorded`)
  } catch (error) {
    await setOutcome(
      $,
      one.id,
      failure(`scripts/answer.py did not run: ${String(error)}`.slice(0, 600), `answer ${token}`, argv.join(' ')),
    )

    return
  }
  await load($, cfg)
  // Only an answer that left an approval to act on is passed to the session; one closed at once needs nobody.
  const kept = (await read($, data))?.approved?.some(a => a.id === one.id) === true
  if (kept) {
    enqueue($, { id: one.id, verdict, comment })
  }
}

const undoRaw = async ($: Dollar, cfg: Config, one: Answered): Promise<void> => {
  await setOutcome($, one.id, { isError: false, text: 'Undoing...' })
  const argv = [
    'python3',
    'scripts/answer.py',
    '--root',
    cfg.repo,
    ...(cfg.isOffline ? ['--offline'] : []),
    '--undo',
    one.id,
  ]
  try {
    const ran = await $.process.run(argv, { cwd: cfg.repo, timeoutMs: 180000 })
    if (ran.exitCode !== 0) {
      await setOutcome(
        $,
        one.id,
        failure(
          tail(ran.stderr || ran.stdout) || `scripts/answer.py exited with ${ran.exitCode}`,
          `undo ${one.id}`,
          argv.join(' '),
          ran.stderr || ran.stdout,
        ),
      )
      await load($, cfg)

      return
    }
    await setOutcome($, one.id, null)
    $.ui.toast(`${one.id}: answer undone`)
  } catch (error) {
    await setOutcome(
      $,
      one.id,
      failure(`scripts/answer.py did not run: ${String(error)}`.slice(0, 600), `undo ${one.id}`, argv.join(' ')),
    )

    return
  }
  await load($, cfg)
}

/**
 * Puts text on the clipboard with `$.ui.copy`; where a surface has none, the
 * text goes into the prompt box with `$.prompt.fill` as Discuss does. Returns
 * where it went.
 */
const copyText = async ($: Dollar, text: string, surface: string): Promise<'clipboard' | 'prompt' | 'none'> => {
  const copied = await $.ui.copy({ text, surface: surface as 'desktop' })
  if (copied.isCopied) {
    return 'clipboard'
  }
  const filled = await $.prompt.fill({ text, mode: 'replace' })

  return filled.isFilled ? 'prompt' : 'none'
}

/** The block "Copy details" copies: what failed, the whole text, the state of the checkout, the commands. */
export const detailsText = (
  out: Outcome,
  status: string,
  log: string,
): string =>
  [
    `The Decisions pane could not complete: ${out.action ?? 'an action'}.`,
    '',
    'Error:',
    (out.full ?? out.text).trim(),
    '',
    `Command: ${out.command ?? 'not recorded'}`,
    '',
    'git status -sb:',
    status.trim() || '(no output)',
    '',
    'git log --oneline -5:',
    log.trim() || '(no output)',
    '',
    'You can paste this into a session in the carto-flow-dev checkout.',
  ].join('\n')

const copyDetails = async ($: Dollar, cfg: Config, id: string, out: Outcome, surface: string): Promise<void> => {
  const output = async (argv: string[]): Promise<string> => {
    try {
      const ran = await git($, cfg, argv)

      return ran.stdout || ran.stderr
    } catch (error) {
      return String(error)
    }
  }
  const status = await output(['status', '-sb'])
  const log = await output(['log', '--oneline', '-5'])
  const where = await copyText($, detailsText(out, status, log), surface)
  $.ui.toast(
    where === 'clipboard'
      ? 'Details copied'
      : where === 'prompt'
        ? 'No clipboard here: the details are in the prompt box'
        : `Could not copy the details of ${id}`,
  )
}

const copyBrief = async ($: Dollar, one: Item, surface: string): Promise<void> => {
  const where = await copyText($, one.brief, surface)
  $.ui.toast(where === 'clipboard' ? `${one.id}: brief copied` : where === 'prompt' ? 'The brief is in the prompt box' : 'Could not copy the brief')
}

const discuss = async ($: Dollar, one: Item, surface: string): Promise<void> =>
  fillPrompt($, one.id, discussPrompt(one), surface)

/** Puts a prompt in the box (not submitted); on the clipboard when there is no box. */
const fillPrompt = async ($: Dollar, id: string, prompt: string, surface: string): Promise<void> => {
  const filled = await $.prompt.fill({ text: prompt, mode: 'replace' })
  if (filled.isFilled) {
    await setOutcome($, id, {
      isError: false,
      text: 'The prompt is in the box: read it, then send.',
    })

    return
  }
  const copied = await $.ui.copy({
    text: prompt,
    surface: surface as 'desktop',
  })
  await setOutcome($, id, {
    isError: !copied.isCopied,
    text: copied.isCopied
      ? 'No prompt box here: the prompt is on the clipboard.'
      : 'Neither the prompt box nor the clipboard took the prompt.',
  })
}

const pushRaw = async ($: Dollar, cfg: Config): Promise<void> => {
  await setOutcome($, '_push', { isError: false, text: 'Pulling, then pushing...' })
  if (!(await pull($, cfg))) {
    await setOutcome($, '_push', failure('Not pushed: the sync failed (see above).', 'push', 'git push'))
    await load($, cfg)

    return
  }
  try {
    const ran = await git($, cfg, ['push'])
    await setOutcome(
      $,
      '_push',
      ran.exitCode === 0
        ? null
        : failure(
            `git push was rejected or failed: ${tail(ran.stderr || ran.stdout)}`,
            'push',
            'git push',
            ran.stderr || ran.stdout,
          ),
    )
  } catch (error) {
    await setOutcome($, '_push', failure(`git push did not run: ${String(error)}`.slice(0, 600), 'push', 'git push'))
  }
  await load($, cfg)
}


const answer = async ($: Dollar, cfg: Config, one: Item, verdict: string, comment: string): Promise<void> => {
  running += 1
  try {
    await answerRaw($, cfg, one, verdict, comment)
  } finally {
    running -= 1
  }
}
const undo = async ($: Dollar, cfg: Config, one: Answered): Promise<void> => {
  running += 1
  try {
    await undoRaw($, cfg, one)
  } finally {
    running -= 1
  }
}
const push = async ($: Dollar, cfg: Config): Promise<void> => {
  running += 1
  try {
    await pushRaw($, cfg)
  } finally {
    running -= 1
  }
}
const sync = async ($: Dollar, cfg: Config): Promise<void> => {
  running += 1
  try {
    await syncRaw($, cfg)
  } finally {
    running -= 1
  }
}
const approvalCommand = async (
  $: Dollar,
  cfg: Config,
  id: string,
  flag: '--acted' | '--withdraw',
  words: string,
): Promise<void> => {
  running += 1
  try {
    await approvalCommandRaw($, cfg, id, flag, words)
  } finally {
    running -= 1
  }
}
export const tell = async ($: Dollar, list: Told[]): Promise<void> => {
  running += 1
  try {
    await tellRaw($, list)
  } finally {
    running -= 1
  }
}

/** scripts/issues.py with the given arguments; false (and an error row under `id`) when it fails. */
const issuesRun = async ($: Dollar, cfg: Config, id: string, label: string, args: string[]): Promise<string | null> => {
  const argv = ['python3', 'scripts/issues.py', '--root', cfg.repo, ...(cfg.isOffline ? ['--offline'] : []), ...args]
  try {
    const ran = await $.process.run(argv, { cwd: cfg.repo, timeoutMs: 180000 })
    if (ran.exitCode !== 0) {
      await setOutcome(
        $,
        id,
        failure(tail(ran.stderr || ran.stdout) || `scripts/issues.py exited with ${ran.exitCode}`, label, argv.join(' '), ran.stderr || ran.stdout),
      )
      await load($, cfg)

      return null
    }
    await setOutcome($, id, null)

    return ran.stdout
  } catch (error) {
    await setOutcome($, id, failure(`scripts/issues.py did not run: ${String(error)}`.slice(0, 600), label, argv.join(' ')))

    return null
  }
}

/** Issues whose Start message waits for the debounce, and the one timer that sends it. */
const issueBox: { numbers: number[]; timer: Timer | null; failed: number[] } = { numbers: [], timer: null, failed: [] }
let confirmTimer: Timer | null = null

export const clearIssueBox = (): void => {
  issueBox.timer?.cancel()
  issueBox.timer = null
  issueBox.numbers = []
  confirmTimer?.cancel()
  confirmTimer = null
}

const tellStartsRaw = async ($: Dollar, numbers: number[]): Promise<void> => {
  const list = issueNumbers(numbers)
  if (list.length === 0) {
    return
  }
  const message = startPrompt(list)
  let problem = ''
  try {
    const sent = await $.prompt.submit({ text: message })
    if ('drop' in sent && typeof sent.drop === 'string') {
      problem = `the session refused the message: ${sent.drop}`
    }
  } catch (error) {
    problem = String(error).slice(0, 300)
  }
  issueBox.failed = problem === '' ? [] : list
  await setOutcome(
    $,
    '_issues',
    problem === ''
      ? null
      : failure(
          `The start message was not delivered: ${problem}. The claim is recorded; press Tell again, or Release the issue.`,
          'tell the session',
          'prompt.submit',
          `${problem}\n\n${message}`,
        ),
  )
}

const tellStarts = async ($: Dollar, numbers: number[]): Promise<void> => {
  running += 1
  try {
    await tellStartsRaw($, numbers)
  } finally {
    running -= 1
  }
}

/** Start: the claim is recorded first; the message follows after the debounce (several starts go as one). */
const startIssue = async ($: Dollar, cfg: Config, one: Issue): Promise<void> => {
  running += 1
  try {
    await update($, confirming, () => '')
    const out = await issuesRun($, cfg, `issue:${one.number}`, `start issue ${one.number}`, ['--start', String(one.number), 'reviewer'])
    if (out === null) {
      return
    }
    issueBox.numbers = [...issueBox.numbers.filter(n => n !== one.number), one.number]
    issueBox.timer?.cancel()
    issueBox.timer = $.clock.after(DEBOUNCE_MS, () => {
      const list = issueBox.numbers
      issueBox.numbers = []
      issueBox.timer = null
      void tellStarts($, list)
    })
    $.ui.toast(`Issue ${one.number}: claimed; the session is told in a moment`)
    await load($, cfg)
  } finally {
    running -= 1
  }
}

const releaseIssue = async ($: Dollar, cfg: Config, one: Issue): Promise<void> => {
  running += 1
  try {
    if ((await issuesRun($, cfg, `issue:${one.number}`, `release issue ${one.number}`, ['--release', String(one.number)])) !== null) {
      issueBox.numbers = issueBox.numbers.filter(n => n !== one.number)
      $.ui.toast(`Issue ${one.number}: claim released`)
      await load($, cfg)
    }
  } finally {
    running -= 1
  }
}

/** First press of Start asks for a second one; the question lapses after 10 seconds. */
const askConfirm = async ($: Dollar, key: string): Promise<void> => {
  confirmTimer?.cancel()
  await update($, confirming, () => key)
  confirmTimer = $.clock.after(10000, () => {
    void update($, confirming, () => '')
  })
}

const SLUG = /^[a-z0-9][a-z0-9-]*$/

/** Track in thread: the issue becomes an item of the thread (issues.py --track). */
const trackIssue = async ($: Dollar, cfg: Config, number: number, slug: string): Promise<void> => {
  running += 1
  try {
    const name = slug.trim()
    if (!SLUG.test(name)) {
      await setOutcome($, `finding:${number}`, failure('Give the slug of an existing thread, for example sphere-tiles.', 'track the issue', 'issues.py --track'))

      return
    }
    if ((await issuesRun($, cfg, `finding:${number}`, `track issue ${number}`, ['--track', String(number), '--thread', name])) !== null) {
      await update($, noting, list => list.filter(x => x !== `track:${number}`))
      $.ui.toast(`Issue ${number}: added to thread ${name}`)
      await load($, cfg)
    }
  } finally {
    running -= 1
  }
}

/** Defer 30 days: the finding is hidden until then (issues.py --defer). */
const deferIssue = async ($: Dollar, cfg: Config, number: number): Promise<void> => {
  running += 1
  try {
    if ((await issuesRun($, cfg, `finding:${number}`, `defer issue ${number}`, ['--defer', String(number), '--days', '30'])) !== null) {
      $.ui.toast(`Issue ${number}: finding deferred for 30 days`)
      await load($, cfg)
    }
  } finally {
    running -= 1
  }
}

/** Close, not planned: after the second press (issues.py --close ... --yes). */
const closeIssue = async ($: Dollar, cfg: Config, number: number): Promise<void> => {
  running += 1
  try {
    await update($, confirming, () => '')
    if ((await issuesRun($, cfg, `finding:${number}`, `close issue ${number}`, ['--close', String(number), '--reason', 'not planned', '--yes'])) !== null) {
      $.ui.toast(`Issue ${number}: closed (not planned)`)
      await load($, cfg)
    }
  } finally {
    running -= 1
  }
}

/** Quick add, step 1: the draft as issues.py prints it (nothing is created). */
const quickPreview = async ($: Dollar, cfg: Config, bodyText: string): Promise<void> => {
  running += 1
  try {
    const title = ((await read($, drafts))['quick:title'] ?? '').trim()
    const body = bodyText.trim()
    if (title === '' || body === '') {
      await setOutcome($, '_quick', failure('Give a title and a one-line body.', 'preview the issue', 'issues.py new'))

      return
    }
    const args = ['new', `--title=${title}`, `--body=${body}`]
    const out = await issuesRun($, cfg, '_quick', 'preview the issue', args)
    if (out !== null) {
      await update($, quick, () => ({ isOpen: true, preview: out.trim(), argv: args }))
    }
  } finally {
    running -= 1
  }
}

/** Quick add, step 2: the same command with --yes. */
const quickCreate = async ($: Dollar, cfg: Config, args: string[]): Promise<void> => {
  running += 1
  try {
    const out = await issuesRun($, cfg, '_quick', 'create the issue', [...args, '--yes'])
    if (out !== null) {
      await update($, quick, () => ({ isOpen: false, preview: '', argv: [] }))
      await update($, drafts, list => ({ ...list, 'quick:title': '', 'quick:body': '' }))
      $.ui.toast(out.trim().split('\n')[0] || 'Issue created')
      await load($, cfg)
    }
  } finally {
    running -= 1
  }
}

/** Refresh button: clears a pause, then syncs. */
const refresh = async ($: Dollar, cfg: Config): Promise<void> => {
  await update($, paused, () => false)
  await sync($, cfg)
}

/** The timers of the two refresh tiers; module-level so session.end and a reload can clear them. */
const timers: Timer[] = []
let isTicking = false

const stopTimers = (): void => {
  for (const one of timers.splice(0)) {
    one.cancel()
  }
}

/** True while a command runs or the reviewer is typing a reason, a note or a text. */
const isBusy = async ($: Dollar): Promise<boolean> =>
  running > 0 || (await read($, noting)).length > 0 || (await read($, syncing))

/** One timed run; never overlaps another. Tier 1 reads local files only, tier 2 is the Refresh button. */
const tick = async ($: Dollar, cfg: Config, tier: 'local' | 'sync'): Promise<void> => {
  if (isTicking) {
    return
  }
  isTicking = true
  try {
    if (!(await read($, isActive)) || (await isBusy($))) {
      return
    }
    if (tier === 'sync' && (await read($, paused))) {
      return
    }
    if (tier === 'local') {
      await load($, cfg)
    } else {
      await sync($, cfg)
    }
  } catch {
    // a failed timed read is shown by the next one
  } finally {
    isTicking = false
  }
}

const startTimers = ($: Dollar, cfg: Config, seconds: number, minutes: number): void => {
  stopTimers()
  if (seconds > 0) {
    timers.push($.clock.every(seconds * 1000, () => void tick($, cfg, 'local')))
  }
  if (minutes > 0) {
    timers.push($.clock.every(minutes * 60000, () => void tick($, cfg, 'sync')))
  }
}

export const register: Register = (on, options) => {
  const repo = text(options.repoPath).trim().replace(/\/+$/, '')
  const projectPaths = text(options.projectPaths)
  const cfg: Config = { repo, isOffline: options.offline === true }

  on('session.start', async ($, e, next) => {
    const isProject = isProjectDir(e.cwd, repo, projectPaths)
    await update($, isActive, () => isProject)
    if (!isProject) {
      $.ui.status(undefined)
      stopTimers()

      return next(e)
    }
    await $.command.register({
      name: 'carto-decisions',
      description: 'Open the Decisions pane and list the open carto-flow items',
    })
    await load($, cfg)
    if (options.openPane === true) {
      void $.ui.open({ id: PANE, title: 'Decisions' })
    }
    // The file is shown first; the pull and the second read follow.
    void sync($, cfg).catch(() => undefined)
    startTimers($, cfg, interval(options.refreshSeconds, 30), interval(options.syncMinutes, 5))

    return next(e)
  })

  on('session.end', async ($, e, next) => {
    clearOutbox()
    clearIssueBox()
    stopTimers()

    return next(e)
  })

  on('turn.complete', async ($, e, next) => {
    if (await read($, isActive)) {
      await load($, cfg)
    }

    return next(e)
  })

  on('command.run', { command: 'carto-decisions' }, async ($, e, next) => {
    if (!(await read($, isActive))) {
      return next(e)
    }
    await load($, cfg)
    void $.ui.open({ id: PANE, title: 'Decisions' })

    return {
      text: commandText(await read($, data), await read($, loadError)),
    }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e, next) => {
    if (!(await read($, isActive))) {
      return next(e)
    }
    const { Box, Button, Input, Link, Text } = $.ui.resolve(e)
    const pending = await read($, data)
    const error = await read($, loadError)
    const results = await read($, outcomes)
    const open = await read($, expanded)
    const asking = await read($, noting)
    const draft = await read($, drafts)
    const ahead = await read($, unpushed)
    const late = await read($, behind)
    const recorded = await read($, answered)
    const isSyncing = await read($, syncing)
    const stamped = await read($, refreshedAt)
    const synced = await read($, syncedAt)
    const isPaused = await read($, paused)
    const tabNow = await read($, tab)
    const askStartFor = await read($, confirming)
    const quickNow = await read($, quick)

    const toggle = (list: string[], id: string) =>
      list.includes(id) ? list.filter(x => x !== id) : [...list, id]

    const note = (id: string) => {
      const out = results[id]

      if (out === undefined) {
        return null
      }
      if (!out.isError) {
        return <Text dimColor>{out.text}</Text>
      }
      const step = nextStep(out.text)

      return (
        <Box key={`error:${id}`} flexDirection="column">
          <Text color="error">{out.text}</Text>
          {step !== '' && <Text dimColor>{step}</Text>}
          <Box gap={1}>
            <Button
              key={`details:${id}`}
              label="Copy details"
              dimColor
              onPress={press => copyDetails($, cfg, id, out, press.surface)}
            />
          </Box>
        </Box>
      )
    }

    const header = (
      <Box gap={1}>
        <Text bold>{pending === null ? headerText(null) : headerText(pending, answeredRows(pending, recorded).length)}</Text>
        <Button
          key="refresh"
          label="Refresh"
          dimColor
          onPress={() => refresh($, cfg)}
        />
      </Box>
    )

    const ageLine = (
      <Box flexDirection="column">
        <Text dimColor>
          {isSyncing ? 'pulling... ' : ''}
          {ageText(pending, late)}
          {stampText(stamped, synced) === '' ? '' : ` · ${stampText(stamped, synced)}`}
        </Text>
        {isPaused && <Text dimColor>automatic sync paused after a failure; press Refresh</Text>}
        {note('_sync')}
      </Box>
    )

    const pushRow =
      ahead > 0 || results._push !== undefined ? (
        <Box flexDirection="column">
          <Box gap={1}>
            <Text>
              {ahead} commit{ahead === 1 ? '' : 's'} not pushed
              {recorded.length > 0
                ? ` (${recorded.length} answer${recorded.length === 1 ? '' : 's'})`
                : ''}
            </Text>
            <Button key="push" label="Push" onPress={() => push($, cfg)} />
          </Box>
          {note('_push')}
        </Box>
      ) : null

    if (pending === null) {
      return (
        <Box flexDirection="column" gap={1}>
          {header}
          {note('_sync')}
          <Text dimColor>{error || 'No data.'}</Text>
        </Box>
      )
    }

    // Text and Link are both inline: a line with links is one Text holding strings and Links.
    const inline = (line: string, refs: Record<string, string>, key: string, lead = '') => {
      const parts = segments(line, refs)
      if (!parts.some(part => part.href !== undefined)) {
        return <Text key={key}>{lead + line}</Text>
      }

      return (
        <Text key={key}>
          {lead}
          {parts.map((part, n) =>
            part.href === undefined ? (
              part.text
            ) : (
              <Link key={`${key}:${n}`} href={part.href} label={part.text} />
            ),
          )}
        </Text>
      )
    }

    const briefTree = (brief: string, refs: Record<string, string>) => {
      const blocks = parseBrief(brief)
      if (brief.trim() === '') {
        return <Text>No brief recorded.</Text>
      }
      if (blocks.length === 0) {
        return <Text>{brief}</Text>
      }
      const bullets = (items: string[], key: string) =>
        items.map((item, n) => inline(item, refs, `${key}:${n}`, '  • '))

      return blocks.map((block, n) =>
        block.type === 'rows' ? (
          <Box key={`brief:${n}`} flexDirection="column">
            {block.rows.map((row, m) => (
              <Box key={`row:${n}:${m}`} flexDirection="column">
                <Text bold>{row.label}</Text>
                <Box flexDirection="column" paddingLeft={2}>
                  {row.lines.map((line, k) => inline(line, refs, `line:${n}:${m}:${k}`))}
                  {bullets(row.items, `item:${n}:${m}`)}
                </Box>
              </Box>
            ))}
          </Box>
        ) : block.type === 'list' ? (
          <Box key={`brief:${n}`} flexDirection="column">
            {bullets(block.items, `list:${n}`)}
          </Box>
        ) : (
          <Box key={`brief:${n}`} flexDirection="column">
            {block.lines.map((line, k) => inline(line, refs, `para:${n}:${k}`))}
          </Box>
        ),
      )
    }

    const card = (one: Item) => {
      const isOpen = open.includes(one.id)
      const isAsking = asking.includes(one.id)
      const yes = one.kind === 'task' ? one.reply || 'done' : 'yes'
      const tone = kindColor(one)
      const waits = one.waits ?? []

      return (
        <Box
          key={`card:${one.id}`}
          flexDirection="column"
          gap={0}
          borderStyle="round"
          borderColor={tone}
          paddingX={1}
        >
          <Box gap={1}>
            <Text bold color={tone}>
              {kindLabel(one)}
            </Text>
            <Text bold>{one.id}</Text>
            {unblocksText(one) !== '' && (
              <Text dimColor>{unblocksText(one)}</Text>
            )}
          </Box>
          <Text bold>{one.title}</Text>
          {one.stale && (
            <Text color="warning">
              The linked item is closed: resolve this entry.
            </Text>
          )}
          {one.kind === 'question' && one.recommendation !== '' && (
            <Text>Recommendation: {one.recommendation}</Text>
          )}
          {one.kind === 'task' && one.expect !== '' && (
            <Text>Expected: {one.expect}</Text>
          )}
          {one.blocked && (
            <Text color="warning">Blocked until {waits.join(', ') || one.after} is done.</Text>
          )}
          {!one.blocked && waits.length > 0 && (
            <Text dimColor>
              Can be answered now; work starts after {waits.join(', ')}.
            </Text>
          )}
          {one.kind === 'task' && (one.pr ?? '') !== '' && (
            <Text dimColor>
              Review, then press merge. An agent merges it and the card closes when GitHub shows it merged.
            </Text>
          )}
          {one.on_yes !== '' && (
            <Text dimColor>
              {one.kind === 'task' ? 'Then' : 'Yes'}: {one.on_yes}
            </Text>
          )}
          {one.on_no !== '' && <Text dimColor>No: {one.on_no}</Text>}
          {one.default_if_unanswered !== '' && (
            <Text dimColor>If unanswered: {one.default_if_unanswered}</Text>
          )}
          <Box gap={1}>
            {(one.link as { url?: string }).url !== undefined && (
              <Link
                href={(one.link as { url: string }).url}
                label={`${(one.link as { label: string }).label} (${(one.link as { state: string }).state})`}
              />
            )}
            <Link href={one.thread_url} label="thread page" />
          </Box>
          {note(one.id)}
          {isOpen && (
            <Box flexDirection="column" gap={0}>
              {briefTree(one.brief, itemRefs(one))}
              <Box gap={1}>
                <Button
                  key={`copybrief:${one.id}`}
                  label="Copy brief"
                  dimColor
                  onPress={press => copyBrief($, one, press.surface)}
                />
              </Box>
            </Box>
          )}
          {isAsking && (
            <Box gap={1}>
              <Input
                key={`reason:${one.id}`}
                label="No, because:"
                placeholder="reason (Enter records No; empty is fine)"
                value={draft[one.id] ?? ''}
                submitLabel="record No"
                onInput={value =>
                  update($, drafts, list => ({ ...list, [one.id]: value }))
                }
                onSubmit={value => answer($, cfg, one, 'no', value)}
              />
            </Box>
          )}
          <Box gap={1} justifyContent="flex-end">
            <Button
              key={`yes:${one.id}`}
              label={one.kind === 'task' ? `Done (${yes})` : 'Yes'}
              onPress={() => answer($, cfg, one, yes, '')}
            />
            {one.kind === 'question' && (
              <Button
                key={`no:${one.id}`}
                label="No"
                onPress={() => update($, noting, list => toggle(list, one.id))}
              />
            )}
            <Button
              key={`discuss:${one.id}`}
              label="Discuss"
              onPress={press => discuss($, one, press.surface)}
            />
            <Button
              key={`brief:${one.id}`}
              label={isOpen ? 'Hide brief' : 'Brief'}
              dimColor
              onPress={() => update($, expanded, list => toggle(list, one.id))}
            />
          </Box>
        </Box>
      )
    }

    const groups = componentGroups(pending.items)
    const attentionList = (pending.attention ?? []).filter(one => !isIssueFinding(one))
    const issueFindings = (pending.attention ?? []).filter(isIssueFinding)
    const counted = tabCounts(pending)

    const pick = (which: 'decisions' | 'issues') => {
      confirmTimer?.cancel()
      void update($, confirming, () => '')

      return update($, tab, () => which)
    }

    const tabs = (
      <Box gap={1}>
        <Button key="tab:decisions" label={`Decisions (${counted.decisions})`} onPress={() => pick('decisions')}>
          {tabNow === 'decisions' ? <Text bold>{`Decisions (${counted.decisions})`}</Text> : <Text dimColor>{`Decisions (${counted.decisions})`}</Text>}
        </Button>
        <Button key="tab:issues" label={`Issues (${counted.issues})`} onPress={() => pick('issues')}>
          {tabNow === 'issues' ? <Text bold>{`Issues (${counted.issues})`}</Text> : <Text dimColor>{`Issues (${counted.issues})`}</Text>}
          {counted.issueAttention > 0 && <Text color="warning">{` ${counted.issueAttention} need attention`}</Text>}
        </Button>
      </Box>
    )

    const hint = `Threads: ${pending.threads.map(t => `${t.slug} (${t.component})`).join(', ')}`

    const findingBox = (one: Attention) => {
      const number = one.issue ?? 0
      const id = `finding:${number}`
      const key = `track:${number}`
      const suggested = one.suggested_thread ?? ''
      const asksSlug = asking.includes(key) || (one.kind === 'open-pr' && suggested === '')

      return (
        <Box key={`finding:${one.id}`} flexDirection="column" borderStyle="round" borderColor="warning" paddingX={1}>
          <Text color="warning">{one.text}</Text>
          {note(id)}
          {asksSlug && (
            <Box flexDirection="column">
              <Input
                key={`trackinput:${number}`}
                label="Thread:"
                placeholder="slug of an existing thread (Enter adds the issue)"
                value={draft[key] ?? ''}
                submitLabel="track"
                onInput={value => update($, drafts, list => ({ ...list, [key]: value }))}
                onSubmit={value => trackIssue($, cfg, number, value)}
              />
              <Text dimColor>{hint}</Text>
            </Box>
          )}
          <Box gap={1}>
            {one.kind === 'open-pr' && suggested !== '' && (
              <Button key={`addthread:${number}`} label="Add to thread" onPress={() => trackIssue($, cfg, number, suggested)} />
            )}
            {one.kind === 'open-pr' && suggested !== '' && <Text dimColor>{`its PR is in thread ${suggested}`}</Text>}
            {one.kind === 'untracked' && (
              <Button
                key={`track:${number}`}
                label="Track in thread"
                onPress={() => update($, noting, list => toggle(list, key))}
              />
            )}
            {one.kind === 'untracked' && (
              <Button key={`defer:${number}`} label="Defer 30 days" onPress={() => deferIssue($, cfg, number)} />
            )}
            {one.kind === 'untracked' && (
              <Button
                key={`close:${number}`}
                label={askStartFor === `close:${number}` ? 'Confirm close' : 'Close, not planned'}
                dimColor
                onPress={() => (askStartFor === `close:${number}` ? closeIssue($, cfg, number) : askConfirm($, `close:${number}`))}
              />
            )}
          </Box>
        </Box>
      )
    }

    const issueRow = (one: Issue) => {
      const id = `issue:${one.number}`
      const claim = one.claim
      const isClaimed = claim !== null && (claim.state === 'in-progress' || claim.state === 'approved')
      const tone = STATE_COLOR[one.state]

      return (
        <Box key={`issue:${one.number}`} flexDirection="column" borderStyle="round" borderColor={tone} paddingX={1}>
          <Box gap={1}>
            <Link href={one.url} label={`#${one.number}`} />
            <Text bold color={tone}>
              {STATE_LABEL[one.state]}
            </Text>
          </Box>
          <Text bold>{one.title}</Text>
          <Box gap={1}>
            <Text dimColor>{[one.labels.join(', '), `${one.age_days} d`].filter(x => x !== '').join(' · ')}</Text>
            {one.thread !== '' && <Link href={one.thread_url} label={`thread ${one.thread}`} />}
            {one.pr !== null && <Link href={`https://github.com/bright-fakl/carto-flow/pull/${one.pr}`} label={`PR #${one.pr}`} />}
            {isClaimed && <Text dimColor>{`claimed by ${claim.by}`}</Text>}
            {one.deferred_until !== '' && <Text dimColor>{`deferred until ${one.deferred_until}`}</Text>}
          </Box>
          {note(id)}
          <Box gap={1}>
            {!isClaimed && (
              <Button
                key={`start:${one.number}`}
                label={askStartFor === `start:${one.number}` ? 'Confirm start' : 'Start'}
                onPress={() => (askStartFor === `start:${one.number}` ? startIssue($, cfg, one) : askConfirm($, `start:${one.number}`))}
              />
            )}
            <Button
              key={`discussissue:${one.number}`}
              label="Discuss"
              onPress={press => fillPrompt($, id, discussIssuePrompt(one.number), press.surface)}
            />
            {isClaimed && (
              <Button key={`release:${one.number}`} label="Release" dimColor onPress={() => releaseIssue($, cfg, one)} />
            )}
          </Box>
        </Box>
      )
    }

    const issuesBody = (
      <Box flexDirection="column" gap={1}>
        <Text dimColor>{ISSUE_LEGEND}</Text>
        <Box gap={1}>
          <Button
            key="newissue"
            label="New issue"
            onPress={press => fillPrompt($, '_new', NEW_ISSUE_PROMPT, press.surface)}
          />
          <Button
            key="quickadd"
            label={quickNow.isOpen ? 'Close quick add' : 'Quick add'}
            dimColor
            onPress={() => update($, quick, q => ({ isOpen: !q.isOpen, preview: '', argv: [] }))}
          />
        </Box>
        {note('_new')}
        {quickNow.isOpen && (
          <Box flexDirection="column">
            <Input
              key="quick:title"
              label="Title:"
              placeholder="one line"
              value={draft['quick:title'] ?? ''}
              submitLabel="keep"
              onInput={value => update($, drafts, list => ({ ...list, 'quick:title': value }))}
              onSubmit={value => update($, drafts, list => ({ ...list, 'quick:title': value }))}
            />
            <Input
              key="quick:body"
              label="Body:"
              placeholder="one line; Enter shows the draft"
              value={draft['quick:body'] ?? ''}
              submitLabel="preview"
              onInput={value => update($, drafts, list => ({ ...list, 'quick:body': value }))}
              onSubmit={value => quickPreview($, cfg, value)}
            />
            {quickNow.preview !== '' && (
              <Box flexDirection="column">
                <Text>{quickNow.preview}</Text>
                <Box gap={1}>
                  <Button key="quick:create" label="Create" onPress={() => quickCreate($, cfg, quickNow.argv)} />
                  <Button
                    key="quick:cancel"
                    label="Cancel"
                    dimColor
                    onPress={() => update($, quick, q => ({ ...q, preview: '', argv: [] }))}
                  />
                </Box>
              </Box>
            )}
            {note('_quick')}
          </Box>
        )}
        {results._issues !== undefined && (
          <Box flexDirection="column">
            {note('_issues')}
            <Box gap={1}>
              <Button key="tellissues" label="Tell again" onPress={() => tellStarts($, issueBox.failed)} />
            </Box>
          </Box>
        )}
        {issueFindings.map(findingBox)}
        <Text dimColor>
          Start claims the issue and tells the session (press twice). Discuss fills the prompt box.
        </Text>
        {(pending.issues ?? []).length === 0 && <Text dimColor>No open issues in the list.</Text>}
        {issueGroups(pending.issues ?? []).map(group => (
          <Box key={`issuegroup:${group.name}`} flexDirection="column" gap={1}>
            <Text bold color="suggestion">
              {group.name} ({group.items.length} open)
            </Text>
            {group.items.map(issueRow)}
          </Box>
        ))}
      </Box>
    )

    // One list: the answers that wait for an action or are not pushed, one row per id (see answerRows).
    const answerRows = answeredRows(pending, recorded)

    const answeredRow = (row: AnswerRow) => {
      const one = row.approval
      const mine = row.recorded
      const actedKey = `acted:${row.id}`
      const withdrawKey = `withdraw:${row.id}`
      const age =
        one === undefined ? '' : one.age_hours < 48 ? `${one.age_hours} h` : `${Math.floor(one.age_hours / 24)} d`
      const state =
        one === undefined
          ? row.isActed
            ? 'acted'
            : 'no action needed'
          : one.state === 'in-progress'
            ? `in progress${one.started_by === '' ? '' : ` by ${one.started_by}`}`
            : one.note !== ''
              ? 'approved, noted'
              : 'approved'
      const verdict = one?.verdict ?? mine?.verdict ?? ''
      const title = (one?.title ?? mine?.text ?? '').slice(0, 90)
      const isActed = row.isActed || (one?.acted_what ?? '') !== ''
      const undoable = canUndo(row)

      return (
        <Box key={`answered:${row.id}`} flexDirection="column">
          <Box gap={1}>
            <Text bold color={one?.stale === true ? 'warning' : undefined}>
              {row.id} {verdict} · {state}
              {age === '' ? '' : ` · ${age}`}
              {one?.stale === true ? ' · stale' : ''}
            </Text>
            {mine !== undefined && <Text dimColor>not pushed</Text>}
          </Box>
          {title !== '' && <Text>{title}</Text>}
          {one !== undefined && <Text dimColor>Missing: {one.missing}</Text>}
          {one !== undefined && one.note !== '' && <Text>Note: {one.note}</Text>}
          {one !== undefined && one.action !== '' && <Text dimColor>Action: {one.action.slice(0, 120)}</Text>}
          {one !== undefined && (one.link as { url?: string }).url !== undefined && (
            <Link
              href={(one.link as { url: string }).url}
              label={`${(one.link as { label: string }).label} (${(one.link as { state: string }).state})`}
            />
          )}
          {mine !== undefined && !undoable && (
            <Text dimColor>
              {isActed
                ? row.actedText === undefined
                  ? 'acted: needs a new question'
                  : `acted: ${row.actedText}`
                : 'in progress or noted: use Withdraw instead of Undo'}
            </Text>
          )}
          {note(row.id)}
          {one !== undefined && asking.includes(actedKey) && (
            <Input
              key={`actedtext:${row.id}`}
              label="Done:"
              placeholder="what was done (Enter records it)"
              value={draft[actedKey] ?? ''}
              submitLabel="mark acted"
              onInput={value => update($, drafts, list => ({ ...list, [actedKey]: value }))}
              onSubmit={value => approvalCommand($, cfg, row.id, '--acted', value)}
            />
          )}
          {one !== undefined && asking.includes(withdrawKey) && (
            <Input
              key={`withdrawtext:${row.id}`}
              label="Withdraw because:"
              placeholder="reason (Enter reopens the question)"
              value={draft[withdrawKey] ?? ''}
              submitLabel="withdraw"
              onInput={value => update($, drafts, list => ({ ...list, [withdrawKey]: value }))}
              onSubmit={value => approvalCommand($, cfg, row.id, '--withdraw', value)}
            />
          )}
          <Box gap={1}>
            {undoable && mine !== undefined && (
              <Button key={`undo:${row.id}`} label="Undo" dimColor onPress={() => undo($, cfg, mine)} />
            )}
            {one !== undefined && (
              <Button
                key={`tellagain:${row.id}`}
                label="Tell again"
                dimColor
                onPress={() => tell($, [{ id: row.id, verdict: one.verdict, comment: one.comment }])}
              />
            )}
            {one !== undefined && (
              <Button
                key={`markacted:${row.id}`}
                label="Mark acted"
                dimColor
                onPress={() => update($, noting, list => toggle(list, actedKey))}
              />
            )}
            {one !== undefined && !isActed && (
              <Button
                key={`withdraw:${row.id}`}
                label="Withdraw"
                dimColor
                onPress={() => update($, noting, list => toggle(list, withdrawKey))}
              />
            )}
          </Box>
        </Box>
      )
    }

    if (tabNow === 'issues') {
      return (
        <Box flexDirection="column" gap={1}>
          {header}
          {ageLine}
          {tabs}
          {pushRow}
          {issuesBody}
        </Box>
      )
    }

    return (
      <Box flexDirection="column" gap={1}>
        {header}
        {ageLine}
        {tabs}
        {pushRow}
        {results._tell !== undefined && (
          <Box flexDirection="column">
            {note('_tell')}
            {results._tell.isError && (
              <Box gap={1}>
                <Button
                  key="tellagain"
                  label="Tell again"
                  onPress={() => tell($, outbox.failed)}
                />
              </Box>
            )}
          </Box>
        )}
        {attentionList.length > 0 && (
          <Box flexDirection="column">
            <Text bold color="warning">
              Needs attention ({attentionList.length})
            </Text>
            {attentionList.map(one => (
              <Box key={`attention:${one.id}:${one.text.slice(0, 20)}`} flexDirection="column">
                <Text>{one.text}</Text>
                <Text dimColor>Fix: {one.fix}</Text>
              </Box>
            ))}
          </Box>
        )}
        {answerRows.length > 0 && (
          <Box flexDirection="column" gap={1}>
            <Text bold>Answered ({answerRows.length})</Text>
            {answerRows.map(answeredRow)}
          </Box>
        )}
        <Text dimColor>
          Decision (yes or no), Recommended (proposed, not decided), Task (do it, then reply). {ORDER_RULE}
        </Text>
        {groups.length === 0 && (
          <Text dimColor>No open decisions or tasks.</Text>
        )}
        {groups.map(group => (
          <Box key={`component:${group.name}`} flexDirection="column" gap={1}>
            <Text bold color="suggestion">
              {group.name} ({group.items.length} open)
            </Text>
            {group.items.map(card)}
          </Box>
        ))}
      </Box>
    )
  })
}
