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
      open: items.map(one => one.id),
      stale: false,
    },
  ],
})

/** The engine beneath the mod: a JSON file that can change, a process runner, the rest recorded. */
const engine = (
  on: On,
  state: { json: string | null; exit: number; stderr: string },
) => {
  const ran: (readonly string[])[] = []
  const statuses: (string | undefined)[] = []
  const registered: string[] = []
  const filled: string[] = []
  on('fs.read', () => {
    if (state.json === null) {
      throw new Error('ENOENT')
    }

    return { value: state.json }
  })
  on('process.run', (_, e) => {
    ran.push(e.argv)
    const isAnswer = e.argv.includes('scripts/answer.py')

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
    expect(await ui.find({ type: 'Text', text: /D-1 Build the kernel/ })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /Recommendation: Yes/ })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /Demo thread/ })).toBeDefined()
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
  expect(await ui.find({ type: 'Text', text: /D-1 Build the kernel/ })).toBeUndefined()
  expect(await ui.find({ type: 'Text', text: /T-1 Review/ })).toBeDefined()
  expect(seen.statuses.at(-1)).toBe('0 decisions, 1 task')
  await ui.unmount()
})

test('a task is answered with its own reply word', { options: OPTIONS }, async ($, on) => {
  const state = { json: JSON.stringify(pending([T1])), exit: 0, stderr: '' }
  const seen = engine(on, state)
  await start($, PROJECT_CWD)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  await ui.press({ key: 'yes:T-1' })

  expect(seen.ran.at(-2)?.at(-1)).toBe('T-1 merge')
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
  expect(await ui.find({ type: 'Text', text: /D-1 Build the kernel/ })).toBeDefined()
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

  expect(seen.ran.at(-2)?.at(-1)).toBe('D-1 no, use 0.5')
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

test('/carto-decisions answers with the digest', { options: OPTIONS }, async ($, on) => {
  engine(on, { json: JSON.stringify(pending([D1, T1])), exit: 0, stderr: '' })
  await start($, PROJECT_CWD)

  const ran = await $.command.run({
    command: 'carto-decisions',
    args: '',
    origin: { kind: 'composer' },
    presentation: { isFullscreen: false, columns: 80 },
  })

  expect(ran.text).toContain('D-1 [demo] Build the kernel?')
  expect(ran.text).toContain('T-1 [demo] Review PR 5')
  expect(ran.text).toContain('if unanswered: Do nothing.')
})
