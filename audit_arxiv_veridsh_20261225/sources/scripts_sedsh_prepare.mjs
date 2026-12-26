import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { dist, manifest, verifiedBytes, verifyRuntime } from './runtime.mjs'

const root = fileURLToPath(new URL('../../', import.meta.url))
const layout = verifyRuntime()
const bytes = verifiedBytes()

function emit(relative, data) {
  const dest = join(root, relative)
  const content = Buffer.from(data)
  if (existsSync(dest) && readFileSync(dest).equals(content)) return
  mkdirSync(dirname(dest), { recursive: true })
  writeFileSync(dest, content)
}

// Source tests and the host bundler resolve different roots. Use the same
// checked JS and declaration bytes in both, with a typed forwarding export.
for (const [dest, name] of Object.entries(layout)) {
  for (const extension of ['.min.js', '.min.d.ts']) {
    const data = readFileSync(join(dist, 'adapters', name + extension))
    emit(dest + extension, data)
    emit(dest.replace('/src/', '/lib/types/') + extension, data)
  }
  emit(dest + '.ts', `export * from './${name}.min.js'\n`)
}
emit('vendor/cordis/src/verified/wasm.ts', `
export const kernelReceipt = ${JSON.stringify(manifest)} as const
export function kernelBytes() { return Uint8Array.from(atob('${bytes.toString('base64')}'), c => c.charCodeAt(0)) }
let compiled: WebAssembly.Module | undefined
export function dshModule() { return compiled ??= new WebAssembly.Module(kernelBytes()) }
`)
console.log('veriDSH kernel', manifest.sha256)
