import { createHash } from 'node:crypto'
import { existsSync, readFileSync } from 'node:fs'
import { kernelBytes, kernelReceipt } from '@deepseek-ai/cordis'

/** Validate the embedded module even when the CLI is distributed without Git. */
export function checkKernel(flag: string | undefined): boolean {
  const hash = (bytes: Uint8Array) => createHash('sha256').update(bytes).digest('hex')
  const digest = hash(kernelBytes())
  const sdk = new URL('../../../vendor/vharness-dist/sdk/dsh/', import.meta.url)
  const manifest = new URL('wasm-manifest.json', sdk)
  if (digest !== kernelReceipt.sha256 || (existsSync(manifest) && (
    JSON.parse(readFileSync(manifest, 'utf8')).sha256 !== digest
    || hash(readFileSync(new URL('vh_dsh_wasm.wasm', sdk))) !== digest
  ))) throw new Error('veriDSH kernel integrity failure. Check vendor/vharness-dist and rebuild.')
  if (flag !== '--vh-status' && flag !== '--vh-verify') return false
  console.log('veriDSH verified SHA-256', digest)
  if (flag === '--vh-status') {
    console.log('Kernel bytes', kernelReceipt.bytes)
    console.log('Verus', kernelReceipt.verus, 'Rust', kernelReceipt.rust)
  }
  return true
}
