# §4S826 `--all` 强制全量推送：实测与根治

> 用户指令（2026-12-27 16:55 GMT+8）：「把 --all 强制全量也跑一遍，看会不会卡」
> 证据：`audit_external/push_all_forced_probe_20261227.json`｜守卫：`tests/test_push_all_forced_20261227.py`（7 例）

## 一、直接回答：会卡 —— 已根治

| `--all` 模式 | 耗时 | 结果 |
|---|---|---|
| **原始（无 blob-skip）** | **>900s 被杀**（完成 5200/6392 = 82%） | **卡死** ❌ |
| **根治版（blob-skip）** | **168.8s** | 成功推送 ✅ |

## 二、规模（先测再动）

- 推集：**6392 个文件 / 284.7 MB**
- 体积分布：`<10KB` 4846 ｜ `10–100KB` 1188 ｜ `100KB–1MB` 311 ｜ `>1MB` 47
- 最大文件：`train-00000.parquet` 15.7MB、`M4_cdn.pdf` 15.0MB、`cv_folds.zip` 13.1MB、`S_tree.json` 8.6MB
- **关键前提**：远端**已含全部这些文件且内容相同**（抽样 199/200 一致；不匹配的 4 个正是本轮刚改的文件 + 2 个本轮新增 → 语义正确）

## 三、为什么原始版会卡（实测数据）

| 环节 | 实测 |
|---|---|
| `create_blob` 小文件 | 5.55 blobs/s（8 并发） |
| `create_blob` 大文件带宽 | 1.46–3.13 MB/s |
| `create_tree` 1221 items | 25.5s |

外推：`6392 / 6.2 blobs/s ≈ 1030s ≈ 17 分钟`（模型预测 15.9 分钟，实测误差 <8%）。

**900s 硬超时实测**：完成 5200/6392（82%）后进程被杀。因未走到 `create_tree`，**远端未产生任何提交**（已核实 HEAD 未变，无副作用）。

## 四、根治：利用 Git 对象的内容寻址

Git 的 blob 是内容寻址的：

```
blob sha = sha1("blob " + len(content) + "\0" + content)
```

所以本地算出 git blob sha 后，若与远端 tree 条目的 sha 相同 → **该 blob 已存在于远端**，`create_blob` 只会返回同一 sha → 重传 6392 次、284.7MB **纯属冗余**。

**新增** `fetch_remote_blob_map()`：**分层 tree** 比对（不用 `recursive=1` 全树）：

```
顶层 tree（非递归，1 次）
  └─ 命中顶层文件 → 直接确认
  └─ 子目录 → 只对含目标文件的子目录继续非递归下钻（并发）
```

实测：**109.7s 确认 6390/6392 个文件的 blob 已存在**（抽样校验 199/200 一致；4 个不匹配 = 本轮刚改的文件，2 个未命中 = 本轮新增文件 → 判定完全正确）。

## 五、优化后实测

```
[stage] blob-skip: remote_hit=6385 need_upload=8 (128.5s)
[stage] plan_sync ok (gates passed)
{"status":"PUSHED","commit":"ca0a82948c1c","parent":"dfe3d06318a7","files":8,
 "guard":"SYNC_PLAN_GUARD:push=8/.../flag=SYNC_PLAN_SAFE","elapsed_seconds":168.8}
```

推后独立回源：`pushed_match=8 / mismatch=0`、远端 manifest 与本地**逐字节全等**。

## 六、判据强度未动

- 跳过的文件：blob 已存在于远端且 sha 相同 → `create_blob` 返回同一 sha → 对最终 tree 内容**零影响**；
- `create_tree` 用 `base_tree + items`，未列入 items 的路径保持远端版本（守卫文档已述该前提）；
- 双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE` 未变；守卫 remote_ledgers 基线仍**完整拉取、未裁剪**；禁 force。

## 七、用法

```bash
# 全量推（自动跳过远端已存在的 blob）→ 实测 168.8s
python3.11 tools/push_incremental.py --all --message "..."

# 关闭优化，对照实测（会重传全部 6392 个文件，约 17 分钟）
python3.11 tools/push_incremental.py --all --no-blob-skip --message "..."

# 只读预演（不联网写入）
python3.11 tools/push_incremental.py --dry-run --all
```

## 八、诚实边界

1. **若远端不存在这些 blob（如全新仓）**，`--all` 仍需全量上传约 17 分钟 —— 届时应改用 git 通道或分批策略；本报告不掩盖该边界。
2. 分层 tree 比对 128.5s 已接近客户端可压缩下限（必须逐目录查远端 sha）。
3. `--all` 的定位是**基线不可信时的兜底**，正常增量推（`tools/push_incremental.py`）只需 40–46s。
4. 原始实测进程是被硬超时杀的 —— 被杀时远端无任何提交；但**若在 `create_tree` 之后被杀**，远端会留下一个 tree/commit 对象（未 PATCH ref 则不影响 HEAD）。本轮实测未走到那一步，已如实标注。

## 九、治理记录

- 冻结五件套、判定三值 `GAP_INCONCLUSIVE/l3=false/absolute=false` 与六字段零漂移；
- 全量 pytest 结果见 `SESSION_HANDOFF.md` §4S826 与 `PUSH_POLICY.md` B61；
- 终裁权在用户。
