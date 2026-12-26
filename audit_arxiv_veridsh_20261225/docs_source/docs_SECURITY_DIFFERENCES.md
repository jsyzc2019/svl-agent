# Security differences

veriDSH checks managed operations. A cancelled turn loses authority to start new work. An operation already issued to the operating system may still complete. Treat native plugins, shell commands and host credentials as trusted. Read the [upstream safety notice](../SAFETY.md) before granting access.

Workspace checks apply to managed file tools, including LiveShare owners.
A private transcript spill grants a read to the issuing session for that
specific file identity. The store retains at most 4,096 receipts. A sibling
path, replaced file or different session does not inherit the receipt.

## Checks in a standalone checkout

```sh
pnpm vh:smoke
node apps/cli/lib/bin.js --vh-verify
pnpm test
```

The [maintenance guide](UPSTREAM_SYNC.md) explains how to check the runtime inventory, build the CLI and compare the fork with upstream.

## Compatibility at RC.4

The upstream test command retains the original assertions and can return a nonzero status for the nine cases below. Compare with upstream `22a53e17f6` under the same user, filesystem and operating system.

| Upstream fixture | Cases | veriDSH behavior |
|---|---:|---|
| `experimental/liveshare` • `readonly-fork-tool-execution`, `source-write-observation`, `viewer-tier-scope` | 3 + 1 + 1 | Refuse paths outside the configured workspace even on owner turns and after removing the viewer layer. Recheck symlink targets. |
| `context/session-reference` • `loader-composition` | 1 | A detached fixture has no session receipt for reading a private spill. The owning session can read it. |
| `fs/fs-exec-host` • `exec-host` | 2 | Both local and daemon publication require a readable basis to compare the file digest. A nonprivileged user cannot replace an unreadable file this way. |
| `experimental/claude-code-mods` • `bridge` | 1 | Reject malformed input before dispatch. A callback waiting for an empty argument object receives no call. |

The [spill test](../scripts/sedsh/spill.spec.ts) and
[publication tests](../packages/util/file-operations/tests/verified-publish.spec.ts)
exercise session identity, replacement and conflicting writes.

## License

[MIT](../LICENSE) · [Third-party notices](../THIRD_PARTY_NOTICES.md) ·
[VeriHarness notices](../vendor/vharness-dist/THIRD_PARTY_NOTICES.md)
