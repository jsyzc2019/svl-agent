import { brandString } from '@deepseek-ai/dsh-brand'
import { mkdtemp, readFile, rm, symlink, unlink, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { Context } from '@deepseek-ai/cordis'
import AgentLoop from '@deepseek-ai/dsh-agent-loop'
import { mountAgentLoopTestDependencies, provideWorkingDirectoryFixture } from '@deepseek-ai/dsh-agent-loop-testkit'
import LocalFileSystem from '@deepseek-ai/dsh-fs-local'
import type { ToolCallId } from '@deepseek-ai/dsh-llm'
import type { SessionId } from '@deepseek-ai/dsh-session'
import LocalSpillStore from '@deepseek-ai/dsh-spill-local'
import * as ToolFs from '@deepseek-ai/dsh-tool-fs'
import { executeToolFixture } from '@deepseek-ai/dsh-tool-testkit'
import { expect, it } from 'vitest'

it('authorizes only the issuing session to read the saved spill through the tool pipeline', async () => {
  const ctx = new Context()
  const tree = await mkdtemp(join(tmpdir(), 'sedsh-read-'))
  try {
    const workspace = await mkdtemp(join(tree, 'work-'))
    await mountAgentLoopTestDependencies(ctx)
    provideWorkingDirectoryFixture(ctx, workspace)
    await ctx.plugin(LocalFileSystem, { cwd: workspace })
    await ctx.plugin(LocalSpillStore, { root: join(tree, 'private'), cleanupPeriodDays: 0 })
    await ctx.plugin(ToolFs)
    await ctx.plugin(AgentLoop, {})
    const create = (id: string) => ctx.agentLoop.create(brandString<SessionId>(id), { provider: 'mock', model: 'mock' })
    const owner = await create('owner')
    const other = await create('other')
    const { locator } = await ctx.spillStore.saveText({
      owner: { sessionId: owner.session.id }, suggestedName: 'reference.txt', content: 'transcript',
      source: { kind: 'session-reference', sessionId: other.session.id, label: 'ref' },
    })
    let seq = 0
    const call = (agent: typeof owner, name = 'read', path = locator as string) => executeToolFixture(ctx, {
      agent, name, callId: brandString<ToolCallId>('spill-' + String(++seq)), signal: new AbortController().signal,
      arguments: { file_path: path, ...name === 'write' ? { content: 'changed' } : {} },
    })
    expect((await call(owner)).isError).toBe(false)
    expect((await call(other)).isError).toBe(true)
    expect((await call(owner, 'write')).isError).toBe(true)
    expect(await readFile(locator, 'utf8')).toBe('transcript')
    await writeFile(locator + '.other', 'unissued')
    expect((await call(owner, 'read', locator + '.other')).isError).toBe(true)
    await unlink(locator)
    await symlink(locator + '.other', locator)
    expect((await call(owner)).isError).toBe(true)
  } finally {
    await ctx.fiber.dispose()
    await rm(tree, { recursive: true, force: true })
  }
})
