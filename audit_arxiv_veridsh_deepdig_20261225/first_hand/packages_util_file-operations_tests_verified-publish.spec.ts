import * as fs from 'node:fs/promises'
import * as path from 'node:path'
import { tmpdir } from 'node:os'
import { expect, it } from 'vitest'
import { fileOperation } from '../src/index.ts'

it.each(['replace', 'modify', 'wrong digest'])('refuses a changed edit basis before publication (%s)', async (fault) => {
  const cwd = await fs.mkdtemp(path.join(tmpdir(), 'verified-edit-'))
  const file = path.join(cwd, 'target')
  const env = { fs, path, cwd, platform: process.platform }
  const target = { path: file, display: file, verb: 'edit' }
  try {
    await fs.writeFile(file, 'old')
    const basis = await fileOperation({ ...target, op: 'load', expected: undefined }, env)
    expect(basis.sha256).toMatch(/^[a-f0-9]{64}$/)
    const inspectTemp = async () => {
      if (fault === 'replace') await fs.unlink(file)
      if (fault !== 'wrong digest') await fs.writeFile(file, 'new')
    }
    await expect(fileOperation({
      ...target, op: 'store', ...basis, content: 'replacement',
      sha256: fault === 'wrong digest' ? '0'.repeat(64) : basis.sha256,
    }, { ...env, hooks: { inspectTemp } })).rejects.toMatchObject({ code: 'FS_STALE_VERSION' })
    expect(await fs.readFile(file, 'utf8')).toBe(fault === 'wrong digest' ? 'old' : 'new')
    expect(await fs.readdir(cwd)).toEqual(['target'])
  } finally {
    await fs.rm(cwd, { recursive: true, force: true })
  }
})
