import type { On } from 'claude-code'
import { expect, test } from 'claude-code/testing'
import type { Engine } from 'claude-code/testing'

import type { Item, Pending } from '../types'

const OPTIONS = { repoPath: '/data/dev', projectPaths: 'carto-flow' }
const PROJECT_CWD = '/work/user/carto-flow/src'

const PANE = {
  plugin: 'carto-decisions',
  component: 'Pane',
  requestId: 'carto-decisions',
  props: {
    title: 'Decisions',
    isFocused: false,
    bodyColumns: 60,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 30 },
    view: {},
  },
} as const

const item = (fields: Partial<Item>): Item => ({
  id: 'D-1',
  kind: 'question',
  rank: 1,
  component: 'flow',
  components: ['flow'],
  unblocks: 0,
  waits: [],
  recommended_only: false,
  thread: 'demo',
  thread_title: 'Demo thread',
  title: 'Build the kernel?',
  question: 'Build the kernel?',
  recommendation: 'Yes, it is faster.',
  default_if_unanswered: 'Do nothing.',
  expect: '',
  reply: '',
  on_yes: 'Build it.',
  on_no: 'Skip it.',
  after: '',
  blocked: false,
  asked: '2026-12-01',
  link: {},
  thread_url: 'https://example.invalid/threads/demo/',
  stale: false,
  brief: 'Full brief text.',
  ...fields,
})

const D1 = item({})
const T1 = item({
  id: 'T-1',
  kind: 'task',
  title: 'Review PR 5 and merge it.',
  expect: "Say 'T-1 merge'.",
  reply: 'merge',
  on_yes: '',
  on_no: '',
  recommendation: '',
})

const pending = (items: Item[]): Pending => ({
  generated: '2026-12-21',
  items,
  threads: [
    {
      slug: 'demo',
      title: 'Demo thread',
      status: 'waiting',
      status_label: 'Waiting for you',
      components: [],
      component: 'flow',
      open: items.map(one => one.id),
      stale: false,
    },
  ],
})

/** The engine beneath the mod: a JSON file that can change, a process runner, the rest recorded. */
const engine = (
  on: On,
  state: {
    json: string | null
    exit: number
    stderr: string
    /** Answers of git calls by their arguments; unlisted ones exit 1, except fetch. */
    git?: Record<string, { exitCode: number; stdout?: string; stderr?: string }>
    /** Called on every file read, to show what the order of calls was. */
    onRead?: () => void
  },
) => {
  const ran: (readonly string[])[] = []
  const statuses: (string | undefined)[] = []
  const registered: string[] = []
  const filled: string[] = []
  on('fs.read', () => {
    state.onRead?.()
    if (state.json === null) {
      throw new Error('ENOENT')
    }

    return { value: state.json }
  })
  on('process.run', (_, e) => {
    ran.push(e.argv)
    const isAnswer = e.argv.includes('scripts/answer.py')
    if (e.argv[0] === 'git' || e.argv.includes('scripts/sync.py')) {
      const known = state.git?.[e.argv[0] === 'git' ? e.argv.slice(1).join(' ') : 'sync.py']
      const out = known ?? { exitCode: e.argv[1] === 'fetch' ? 0 : 1 }

      return {
        value: {
          exitCode: out.exitCode,
          stdout: out.stdout ?? '',
          stderr: out.stderr ?? '',
          isStdoutTruncated: false,
          isStderrTruncated: false,
        },
      }
    }

    return {
      value: {
        exitCode: isAnswer ? state.exit : 1,
        stdout: '',
        stderr: isAnswer ? state.stderr : '',
        isStdoutTruncated: false,
        isStderrTruncated: false,
      },
    }
  })
  on('command.register', (_, e) => {
    registered.push(e.name)

    return { value: { command: e.name } }
  })
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('ui.status', (_, e) => {
    statuses.push(e.text)

    return { value: undefined }
  })
  on('ui.toast', () => ({ value: undefined }))
  on('prompt.fill', (_, e) => {
    filled.push(e.text)

    return { isFilled: true, text: e.text, cursor: e.text.length }
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  return { ran, statuses, registered, filled }
}

const start = ($: Engine, cwd: string) =>
  $.session.start({ cwd, surface: 'desktop', isInteractive: true })

test('inactive outside the configured paths', { options: OPTIONS }, async ($, on) => {
  const seen = engine(on, {
    json: JSON.stringify(pending([D1])),
    exit: 0,
    stderr: '',
  })
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>engine</Text>
  })

  await start($, '/work/user/other-project')

  expect(seen.registered).toEqual([])
  expect(seen.ran).toEqual([]) // no git, no script outside the project
  expect(seen.statuses.filter(one => one !== undefined)).toEqual([])
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Button', text: /Yes/ })).toBeUndefined()
  expect((await ui.find({ type: 'Text', text: /engine/ }))?.text).toBe('engine')
  await ui.unmount()
})

test('inactive without a threads checkout', { options: { repoPath: '' } }, async ($, on) => {
  const seen = engine(on, { json: JSON.stringify(pending([D1])), exit: 0, stderr: '' })

  await start($, PROJECT_CWD)

  expect(seen.registered).toEqual([])
})

test('a folder named like a project does not match a longer name', { options: OPTIONS }, async ($, on) => {
  const seen = engine(on, { json: JSON.stringify(pending([D1])), exit: 0, stderr: '' })

  await start($, '/work/user/carto-flow-dev-notes/src')

  expect(seen.registered).toEqual([])
})

test('active inside the project: command, status line and cards', { options: OPTIONS }, async ($, on) => {
  const seen = engine(on, {
    json: JSON.stringify(pending([D1, T1])),
    exit: 0,
    stderr: '',
  })

  await start($, PROJECT_CWD)

  expect(seen.registered).toEqual(['carto-decisions'])
  expect(seen.statuses.at(-1)).toBe('1 decision, 1 task')
  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    expect(await ui.find({ type: 'Text', text: /Build the kernel/ })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /Recommendation: Yes/ })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /flow \(2 open\)/ })).toBeDefined()
    expect(await ui.find({ key: 'yes:T-1' })).toBeDefined()
    await ui.unmount()
  }
})

test('Yes runs answer.py; the card goes when the JSON no longer lists it', { options: OPTIONS }, async ($, on) => {
  const state = { json: JSON.stringify(pending([D1, T1])), exit: 0, stderr: '' }
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  // The script rebuilds the JSON without D-1.
  state.json = JSON.stringify(pending([T1]))
  await ui.press({ key: 'yes:D-1' })

  expect(seen.ran).toContainEqual([
    'python3',
    'scripts/answer.py',
    '--root',
    '/data/dev',
    'D-1 yes',
  ])
  expect(await ui.find({ type: 'Text', text: /Build the kernel/ })).toBeUndefined()
  expect(await ui.find({ type: 'Text', text: /Review PR 5/ })).toBeDefined()
  expect(seen.statuses.at(-1)).toBe('0 decisions, 1 task')
  await ui.unmount()
})

test('a task is answered with its own reply word', { options: OPTIONS }, async ($, on) => {
  const state = { json: JSON.stringify(pending([T1])), exit: 0, stderr: '' }
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  await ui.press({ key: 'yes:T-1' })

  expect(seen.ran.findLast(argv => argv.includes('scripts/answer.py'))?.at(-1)).toBe('T-1 merge')
  await ui.unmount()
})

test('a failing script shows its error on the card and keeps the card', { options: OPTIONS }, async ($, on) => {
  const state = {
    json: JSON.stringify(pending([D1])),
    exit: 1,
    stderr: 'error: D-1 is unknown',
  }
  engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  await ui.press({ key: 'yes:D-1' })

  expect(await ui.find({ type: 'Text', text: /error: D-1 is unknown/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /Build the kernel/ })).toBeDefined()
  await ui.unmount()
})

test('No asks for a reason and passes it to the script', { options: OPTIONS }, async ($, on) => {
  const state = { json: JSON.stringify(pending([D1])), exit: 0, stderr: '' }
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  await ui.press({ key: 'no:D-1' })
  state.json = JSON.stringify(pending([]))
  await ui.input({ key: 'reason:D-1', text: 'use 0.5' })

  expect(seen.ran.findLast(argv => argv.includes('scripts/answer.py'))?.at(-1)).toBe('D-1 no, use 0.5')
  expect(await ui.find({ type: 'Text', text: /No open decisions/ })).toBeDefined()
  await ui.unmount()
})

test('Discuss puts a self-contained prompt in the box', { options: OPTIONS }, async ($, on) => {
  const seen = engine(on, {
    json: JSON.stringify(pending([D1])),
    exit: 0,
    stderr: '',
  })
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  await ui.press({ key: 'discuss:D-1' })

  expect(seen.filled).toHaveLength(1)
  expect(seen.filled[0]).toContain('D-1')
  expect(seen.filled[0]).toContain('Build the kernel?')
  expect(seen.filled[0]).toContain('threads/digest.md')
  await ui.unmount()
})

test('a missing pending.json says so and clears the status line', { options: OPTIONS }, async ($, on) => {
  const seen = engine(on, { json: null, exit: 0, stderr: '' })

  await start($, PROJECT_CWD)

  expect(seen.statuses.at(-1)).toBeUndefined()
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /pending\.json could not be read/ })).toBeDefined()
  await ui.unmount()
})

test('/carto-decisions opens the pane and answers with one line', { options: OPTIONS }, async ($, on) => {
  engine(on, { json: JSON.stringify(pending([D1, T1])), exit: 0, stderr: '' })
  await start($, PROJECT_CWD)

  const ran = await $.command.run({
    command: 'carto-decisions',
    args: '',
    origin: { kind: 'composer' },
    presentation: { isFullscreen: false, columns: 80 },
  })

  expect(ran.text).toBe('Decisions pane opened: 1 decision, 1 task open.')
})

test('cards are grouped by component, in the order of the data, with kind labels and buttons inside the card', { options: OPTIONS }, async ($, on) => {
  const items = [
    item({ id: 'D-2', component: 'flow', rank: 1, unblocks: 5, unblocks_ids: ['D-3', 'T-2', 'T-3', 'D-7', 'T-9'].map(id => ({ id, title: `Title of ${id}`, direct: true })) }),
    item({ id: 'D-9', component: 'flow', rank: 2, recommended_only: true }),
    item({ ...T1, id: 'T-1', component: 'flow', rank: 3 }),
    item({ ...T1, id: 'T-2', component: 'sphere', rank: 4, blocked: true, waits: ['T-1'], after: 'T-1' }),
    item({ id: 'D-3', component: 'sphere', rank: 5, waits: ['T-1'] }),
  ]
  const seen = engine(on, { json: JSON.stringify(pending(items)), exit: 0, stderr: '' })
  await start($, PROJECT_CWD)
  expect(seen.registered).toEqual(['carto-decisions'])

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    const words = (await ui.findAll({ type: 'Text' }))
      .map(one => one.text)
      .filter(text => /^(Decision|Task|Recommended|D-\d|T-\d|\w+ \(\d open\))$/.test(text))
    expect(words).toEqual([
      'flow (3 open)',
      'Decision', 'D-2',
      'Recommended', 'D-9',
      'Task', 'T-1',
      'sphere (2 open)',
      'Task', 'T-2',
      'Decision', 'D-3',
    ])
    expect(await ui.find({ type: 'Text', text: /^unblocks D-3, T-2, T-3 \+2$/ })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /Blocked until T-1/ })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /Can be answered now; work starts after T-1/ })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /Ordered by component/ })).toBeDefined()
    // decisions get Yes and No, a task its own reply word
    expect(await ui.find({ key: 'no:D-2' })).toBeDefined()
    expect(await ui.find({ key: 'no:T-1' })).toBeUndefined()
    expect((await ui.find({ key: 'yes:T-1' }))?.text).toBe('Done (merge)')
    await ui.unmount()
  }
})

test('the card is a bordered box in the colour of its kind, and the buttons are its last row', { options: OPTIONS }, async ($, on) => {
  engine(on, { json: JSON.stringify(pending([D1, T1])), exit: 0, stderr: '' })
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  const cards = JSON.stringify(await ui.drawn())
  expect(cards).toContain('"borderColor":"permission"')
  expect(cards).toContain('"borderColor":"success"')
  expect(cards.indexOf('"key":"discuss:D-1"')).toBeLessThan(cards.indexOf('"key":"card:T-1"'))
  await ui.unmount()
})

const BEHIND = 'rev-list --count HEAD..@{u}'
const PULL = 'sync.py'
// The pull is one call of scripts/sync.py, which runs git pull --rebase --autostash and resolves generated-file conflicts.
const gitCalls = (ran: (readonly string[])[]) =>
  ran
    .filter(argv => argv[0] === 'git' || argv.includes('scripts/sync.py'))
    .map(argv => (argv[0] === 'git' ? argv.slice(1).join(' ') : PULL))

test('Refresh fetches, syncs (pull with rebase), then reads the file again', { options: OPTIONS }, async ($, on) => {
  const state = {
    json: JSON.stringify(pending([D1])),
    exit: 0,
    stderr: '',
    git: { [BEHIND]: { exitCode: 0, stdout: '2\n' }, [PULL]: { exitCode: 0 } },
    onRead: () => events.push('read'),
  }
  const events: string[] = []
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  events.length = 0
  seen.ran.length = 0

  state.json = JSON.stringify(pending([D1, T1]))
  await ui.press({ key: 'refresh' })

  const calls = gitCalls(seen.ran)
  expect(calls.slice(0, 3)).toEqual(['fetch', BEHIND, PULL])
  expect(calls.indexOf(PULL)).toBeLessThan(calls.indexOf('rev-list --count @{u}..HEAD'))
  expect(events).toEqual(['read'])
  expect(await ui.find({ type: 'Text', text: /Review PR 5/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /pending.json of 2026-12-21 · up to date with origin/ })).toBeDefined()
  await ui.unmount()
})

test('a failing sync shows the script text and still reads the file', { options: OPTIONS }, async ($, on) => {
  const state = {
    json: JSON.stringify(pending([D1])),
    exit: 0,
    stderr: '',
    git: {
      [BEHIND]: { exitCode: 0, stdout: '3\n' },
      [PULL]: { exitCode: 1, stderr: 'error: conflict in threads/x/thread.toml (not a generated file): resolve it by hand' },
    },
    onRead: () => reads.push(1),
  }
  const reads: number[] = []
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  reads.length = 0
  seen.ran.length = 0

  await ui.press({ key: 'refresh' })

  expect(reads.length).toBe(1)
  expect(await ui.find({ type: 'Text', text: /sync failed: .*conflict in threads\/x\/thread.toml/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /3 commits behind origin/ })).toBeDefined()
  await ui.unmount()
})

test('the header says nothing about behind without an upstream, and one commit is singular', { options: OPTIONS }, async ($, on) => {
  const state = { json: JSON.stringify(pending([D1])), exit: 0, stderr: '', git: {} as Record<string, { exitCode: number; stdout?: string }> }
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  seen.ran.length = 0

  await ui.press({ key: 'refresh' })
  expect(gitCalls(seen.ran)).not.toContain(PULL)
  expect(await ui.find({ type: 'Text', text: /^pending.json of 2026-12-21$/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /behind|up to date/ })).toBeUndefined()

  state.git = { [BEHIND]: { exitCode: 0, stdout: '1\n' }, [PULL]: { exitCode: 1 } }
  await ui.press({ key: 'refresh' })
  expect(await ui.find({ type: 'Text', text: /1 commit behind origin/ })).toBeDefined()
  await ui.unmount()
})

test('Push pulls first and then pushes; a rejected push shows the error', { options: OPTIONS }, async ($, on) => {
  const state = {
    json: JSON.stringify(pending([D1])),
    exit: 0,
    stderr: '',
    git: {
      'rev-list --count @{u}..HEAD': { exitCode: 0, stdout: '1\n' },
      [BEHIND]: { exitCode: 0, stdout: '0\n' },
      [PULL]: { exitCode: 0 },
      push: { exitCode: 1, stderr: '! [rejected] main -> main (fetch first)' },
    } as Record<string, { exitCode: number; stdout?: string; stderr?: string }>,
  }
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  seen.ran.length = 0

  await ui.press({ key: 'push' })

  const calls = gitCalls(seen.ran)
  expect(calls.indexOf(PULL)).toBeGreaterThanOrEqual(0)
  expect(calls.indexOf(PULL)).toBeLessThan(calls.indexOf('push'))
  expect(await ui.find({ type: 'Text', text: /git push was rejected or failed: .*rejected/ })).toBeDefined()

  // A failing pull stops before the push.
  state.git[PULL] = { exitCode: 1, stderr: 'cannot pull' } as never
  seen.ran.length = 0
  await ui.press({ key: 'push' })
  expect(gitCalls(seen.ran)).not.toContain('push')
  expect(await ui.find({ type: 'Text', text: /Not pushed: the pull failed/ })).toBeDefined()
  await ui.unmount()
})

test('at session start the file is read first, then pulled, then read again', { options: OPTIONS }, async ($, on) => {
  const order: string[] = []
  const state = {
    json: JSON.stringify(pending([D1])),
    exit: 0,
    stderr: '',
    git: { [BEHIND]: { exitCode: 0, stdout: '1\n' }, [PULL]: { exitCode: 0 } },
    onRead: () => order.push('read'),
  }
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.unmount()
  const calls = gitCalls(seen.ran)
  expect(calls).toContain(PULL)
  expect(order.length).toBeGreaterThanOrEqual(2)
})

const LOG = [
  '\x1edecision D-1: yes\x1fD-1: Build the kernel?\n',
  '\x1edecisions D-2: no, T-1: merge\x1fD-2: Second?\nT-1: Review PR 5 and merge it.\n',
  '\x1eundo decision D-2\x1f',
].join('')

test('answered, not pushed: the list is read from git and Undo runs answer.py --undo', { options: OPTIONS }, async ($, on) => {
  const state = {
    json: JSON.stringify(pending([D1])),
    exit: 0,
    stderr: '',
    git: { 'log --reverse --format=%x1e%s%x1f%b @{u}..HEAD': { exitCode: 0, stdout: LOG } } as Record<string, { exitCode: number; stdout?: string; stderr?: string }>,
  }
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  expect(await ui.find({ type: 'Text', text: /Answered, not pushed \(2\)/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /D-1 yes · Build the kernel\?/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /T-1 merge · Review PR 5/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /D-2/ })).toBeUndefined() // undone in a later commit
  expect(await ui.find({ key: 'undo:D-1' })).toBeDefined()

  // The script moves the answer back; the next read of the log no longer lists it.
  state.git['log --reverse --format=%x1e%s%x1f%b @{u}..HEAD'] = { exitCode: 0, stdout: LOG + '\x1eundo decision D-1\x1f' }
  seen.ran.length = 0
  await ui.press({ key: 'undo:D-1' })
  expect(seen.ran).toContainEqual(['python3', 'scripts/answer.py', '--root', '/data/dev', '--undo', 'D-1'])
  expect(await ui.find({ key: 'undo:D-1' })).toBeUndefined()
  expect(await ui.find({ key: 'undo:T-1' })).toBeDefined()
  await ui.unmount()
})

test('a refused undo shows the script error and keeps the row', { options: OPTIONS }, async ($, on) => {
  const state = {
    json: JSON.stringify(pending([D1])),
    exit: 1,
    stderr: 'error: D-1 is pushed (commit abc): reversing it needs a new question, not an undo',
    git: { 'log --reverse --format=%x1e%s%x1f%b @{u}..HEAD': { exitCode: 0, stdout: LOG } } as Record<string, { exitCode: number; stdout?: string; stderr?: string }>,
  }
  engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  await ui.press({ key: 'undo:D-1' })
  expect(await ui.find({ type: 'Text', text: /is pushed .* new question/ })).toBeDefined()
  expect(await ui.find({ key: 'undo:D-1' })).toBeDefined()
  await ui.unmount()
})

test('without an upstream the list is empty', { options: OPTIONS }, async ($, on) => {
  engine(on, { json: JSON.stringify(pending([D1])), exit: 0, stderr: '' })
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /Answered, not pushed/ })).toBeUndefined()
  await ui.unmount()
})

test('Discuss lists what the item unblocks', { options: OPTIONS }, async ($, on) => {
  const seen = engine(on, {
    json: JSON.stringify(pending([item({ unblocks: 2, unblocks_ids: [{ id: 'T-2', title: 'Review PR 6', direct: true }, { id: 'D-3', title: 'Third?', direct: false }] })])),
    exit: 0,
    stderr: '',
  })
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'discuss:D-1' })
  expect(seen.filled[0]).toContain('Unblocks: T-2 (Review PR 6); D-3 (Third?)')
  expect(await ui.find({ type: 'Text', text: /^unblocks T-2, D-3$/ })).toBeDefined()
  await ui.unmount()
})

test('the pull is one scripts/sync.py call, with --offline like the answer buttons', { options: { ...OPTIONS, offline: true } }, async ($, on) => {
  const state = {
    json: JSON.stringify(pending([D1])),
    exit: 0,
    stderr: '',
    git: { [BEHIND]: { exitCode: 0, stdout: '1\n' }, [PULL]: { exitCode: 0, stdout: 'rebased local answers onto upstream (generated-file conflicts resolved in 2 steps); committed the rebuilt pages (4 files)' } } as Record<string, { exitCode: number; stdout?: string; stderr?: string }>,
  }
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  seen.ran.length = 0
  await ui.press({ key: 'refresh' })
  expect(seen.ran).toContainEqual(['python3', 'scripts/sync.py', '--root', '/data/dev', '--offline'])
  expect(seen.ran.some(argv => argv.includes('pull'))).toBe(false)
  expect(await ui.find({ type: 'Text', text: /sync failed/ })).toBeUndefined()
  await ui.unmount()
})
