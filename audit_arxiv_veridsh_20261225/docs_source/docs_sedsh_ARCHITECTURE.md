# How veriDSH checks an action

The [upstream architecture](../architecture.md) describes the host. veriDSH keeps that host and delegates decisions to a synchronous WebAssembly module. Between kernel calls the host can wait for a model, a hook or a file. Every continuation must present its live authority before the kernel accepts the next operation.

## Three guarantees

- **G1 · Context.** The session store maps history to kernel handles. It keeps tool calls paired through cancellation and compaction. A writer publishes a checkpoint only after the journal reaches the required sequence. Framed control records carry a byte length and CRC32. Recovery distinguishes a torn tail from corruption inside the log.
- **G2 · Actions.** The tool pipeline validates the request, invokes hooks and binds the approved bytes to a single-use claim. A late reply cannot revive a cancelled run. Registry identity links nested programs to parent grants. The filesystem adapter resolves paths on the selected backend before asking PathJail to check containment.
- **G3 · Extensions.** Cordis sends ownership, dependencies and ordered hook snapshots to the kernel. Disposal starts synchronously. Cleanup receipts guard the next generation and missed deadlines quarantine resources. A staged replacement stays hidden until publication.

## Source map

| Boundary | Files to inspect during a sync | Acceptance condition |
|---|---|---|
| Module loading | `scripts/sedsh/prepare.mjs`, `apps/cli/src/kernel.ts`, `vendor/cordis/src/index.ts` | The manifest digest, ABI and embedded bytes agree. |
| Cordis and profiles | `vendor/cordis/src/{fiber,events,reflect,service}.ts`, `packages/core/scope`, `vendor/hmr`, `packages/boot/{app-boot,hmr,plugin-manager}` | Start disposers synchronously, quarantine failed cleanup, re-enable only drained owners and isolate staged replacements. |
| Sessions | `packages/core/session-store/src/{index,surface,tool-history}.ts`, `packages/session/session-persistence-jsonl/src/{storage,generation,index}.ts`, `packages/compaction/compaction-basic` | Match publication to the writer generation and durable prefix. Check framed control records and reject interior corruption. |
| Turn ownership | `packages/core/agent-loop/src/{agent,inbox,assistant-stream}.ts`, `packages/llm/llm/src/assistant-stream.ts` | Keep one active lane, distinguish retries from completion, fence cancelled callbacks and drain before idle. |
| Tool dispatch | `packages/core/tools/src/{entries,pipeline,batch}.ts`, `packages/core/tool-registry-ptc`, `packages/ptc-runtime/ptc-runtime-node`, `packages/subagent/subagent` | Identify the program entry by registry ownership, retain byte-bound claims and join child work before reuse. |
| File access | `packages/fs/{tool-fs,tool-fs-search,tool-str-replace-editor,fs-local,fs-exec-host}`, `packages/util/file-operations`, `packages/experimental/exec-host/src/worker-loop.ts`, `packages/spill/spill-local` | Resolve on the selected backend. Stage data privately on the destination filesystem, sync, compare version and digest, publish and sync the parent on POSIX. |

## What the checks cover

The Verus badge refers to the kernel proof with no project-added axioms. The nine-crate check discharged 1,995 checks with Verus `0.2026.08.23.fbbbbcf` and Rust `1.97.1`. The compiler, solver, scalar ABI, WebAssembly runtime and host observations remain trusted. The default checkout includes the runtime distribution. It can check byte identity locally. The distribution contains compiled JavaScript, type declarations and Wasm. The kernel and adapter sources are private. This checkout can verify the pinned artifacts but cannot rerun the proofs.

For a local edit or a connected host edit, the host writes a private file in the destination directory, syncs it, compares file identity and SHA-256, renames it and syncs the parent on POSIX. A separate process could still write between the last comparison and rename. See [security differences](../SECURITY_DIFFERENCES.md).

## Verify the binary

| Input | Value |
|---|---|
| Target | `wasm32-unknown-unknown` |
| Size | 240,571 bytes |
| SHA-256 on Linux x64 and macOS x64 | `4103c7928065dc27773b42233f013c89d9dd7a9775fdb740e01c7b454c4ff41e` |

[Kernel manifest](../../vendor/vharness-dist/sdk/dsh/wasm-manifest.json) · [Runtime inventory](../../vendor/vharness-dist/runtime.json) · [Build instructions](../UPSTREAM_SYNC.md)

```sh
pnpm vh:prepare
pnpm vdsh --vh-verify
pnpm vh:smoke
```

Preparation verifies each exported adapter and the binary. The CLI compares the embedded bytes against its receipt and the local distribution when present. A checksum detects mismatches within a checkout. Obtain the checkout itself from a trusted revision.
