# Maintaining veriDSH

English | [中文](UPSTREAM_SYNC.zh.md)

## Branches and compatibility

The [veriDSH fork](https://github.com/vharness/veriDSH) maintains the verified edition on `veriDSH`. For regression comparisons against this source tree, use the merge commit of [DeepSeek Harness PR #10732](https://github.com/deepseek-ai/deepseek-harness/pull/10732), 258 commits beyond [RC.4](https://github.com/deepseek-ai/deepseek-harness/tree/dsh-v0.3.0-rc.4). The published RC.4 binaries still use the release tag.

## Check the distribution

The [runtime inventory](../vendor/vharness-dist/runtime.json) pins the compiled modules, declarations, kernel, manifest and notices. The workspace prepare hook checks the inventory digest and file set, then generates local entrypoints for tools that import Cordis before a build. If install scripts are disabled, run `pnpm vh:prepare` before using these tools. The build repeats the integrity check. The [kernel manifest](../vendor/vharness-dist/sdk/dsh/wasm-manifest.json) records the toolchain and binary digest. The checks establish consistency with the selected revision. Obtain that revision from a trusted source.

```sh
pnpm install --frozen-lockfile
pnpm vh:verify
pnpm build
pnpm vdsh --vh-verify
pnpm vdsh --vh-status
pnpm vh:smoke
```

Use `pnpm vh:pack-release` after a clean build to create a platform archive and checksum in `dist/`. The package step checks the staged runtime before creating the archive. Publish only the checked files. Never add an SDK checkout, source maps or build directories to an archive.

Before publishing the draft, use `veriDSH-<tag>-SHA256SUMS.txt` to verify the CLI archives, Desktop files, standalone Wasm kernel and kernel manifest for that tag.

## Integrate an upstream revision

Start in a clean fork checkout. Add the fetch remote once. Set `REF` to the selected release ref (for example, `refs/tags/dsh-v0.3.0-rc.4`) or `refs/heads/master` for a source-only update.

```sh
git remote add upstream https://github.com/deepseek-ai/deepseek-harness.git
git remote set-url --push upstream file:///dev/null
git fetch origin veriDSH
git switch -c integrate-dsh origin/veriDSH
git fetch --no-tags upstream "$REF"
git rev-parse FETCH_HEAD
git diff --stat HEAD...FETCH_HEAD
git merge --no-ff FETCH_HEAD
```

For [Desktop](../apps/desktop/README.md#package), check the veriDSH identity, installer numbering and shared profile. Confirm that the upstream packaging, publication and rollout jobs still skip this repository. The veriDSH workflow runs focused plugin and Session migration tests on pull requests. It reserves installer builds for release candidate branches, release tags and selected manual runs.

Check each integration point in `docs/sedsh/ARCHITECTURE.md` and regenerate affected catalogs. Run the build and checks above, then `pnpm test`. Compare failed cases with the exact fetched commit and the documented policy differences in `docs/SECURITY_DIFFERENCES.md` before advancing the branch.

## Runtime updates

Accept only a compiled distribution with the approved Wasm digest and adapter inventory. Check the binary and adapter changes together before updating the inventory pin. Keep development repositories separate. A browser can inspect the JavaScript it executes. Minification does not provide confidentiality.
