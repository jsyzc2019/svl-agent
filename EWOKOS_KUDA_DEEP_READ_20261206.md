# EwokOS / KUDA 深度精读与借鉴（2026-12-06）

> 用户请求：「这两天，一个开源项目 EwokOS 在各大社区疯狂刷屏。它还带着一套 CUDA 兼容框架，名字狂到没边，直接叫 KUDA。请去 github 检索、下载，然后精研、借鉴。」
> 一手：github.com/MisaZhu/ewokos（默认分支 master，commit `c409974`，Apache-2.0，检索时 3140 stars，仓库 size 286913 KB）
> 本轮按纪律：GitHub 检索 → tarball 下载解压 → 一手精读 → 严格去重 → prereg 先锁后改 → 只读探针 → 全量 pytest → 用户裁定。

---

## 一、检索与下载取证（一手）

| 项目 | 结果 |
|---|---|
| GitHub 检索 | `MisaZhu/ewokos` 真实存在；`KUDA CUDA compatible` 单独检索零命中——KUDA 不是独立仓库，是 EwokOS 内置 `projects/kuda` |
| 默认分支 | `master`（非 main；首轮 main 的 codeload 返回 `404: Not Found`，如实纠正） |
| 下载 | codeload tarball 85 MB / 解压约 230 MB，`gzip -t` 通过，commit `c409974` |
| 一手文档 | `README.md`（sha12 `de28256ce20d`）、`README.zh.md`（`9972acaef545`）、`docs/wiki/28-kuda.md`（`8de9406f28fa`）、`28-kuda.zh.md`（`7c7f3a3009d4`） |
| KUDA 源码 | `projects/` 与 `hardwares/` 是 git 子模块，tarball 内为空；经 API 取子模块 `MisaZhu/ewokos.projects`（commit `10ad462790b4`）核心源码：`internal.h`（`b534c1058faa`,196 行）、`kuda.h`（`f57b1239ca14`,225 行）、`api.c`（`f37743e315a9`,341 行）、`backend_sim.c`（`91fd0b31dd77`,396 行）、`bsp_default.c`（`5c0ba0e2f17c`,79 行）、`launch.c`（`e2cc3d1de4ea`,172 行）、`module.c`（`485e4b98b1d7`,303 行） |
| unavailable | `hardwares` 子模块（commit `3af01f15a816`）板级 BSP 源码未逐文件精读，仅经 wiki/README 一手描述；不以媒体二手补细节 |

### 关键一手纠正（媒体说法 ≠ 事实）

媒体标题「CUDA 被开源」「二进制免改」「CPU/GPU 统一内存共享权重」与一手文档**冲突**，以一手为准：

> 一手 `28-kuda.zh.md` §28.1：「KUDA 让 CUDA driver API 代码在 EwokOS 上**源码级原样**编译运行……只有前缀从 `cu*`/`CU_*` 换成 `ku*`/`KU_*`（一次机械改名）。**没有 PTX JIT，也不承诺超出各 BSP 接受范围的 NVIDIA 二进制兼容**；契约是一个定义清晰子集的*源码*兼容，其余地方一律诚实返回 `KUDA_ERROR_NOT_SUPPORTED`。」
> 一手 README：「PTX JIT（请用 `nvcc -cubin` 离线编译）、array/texture、图形互操作、**统一内存**、IPC 和 graph **不在范围内**。」

即：**开源的是驱动源码 + KUDA 兼容层 + 微内核 OS，不是 CUDA 本体；是源码级兼容（需编译适配），不是二进制免改；统一内存明确不在范围。** 性能数字（50 tok/s / 15.6 tok/s / 1.46–1.53× llama.cpp / 1.10–1.48× TensorRT / 330 MB 常驻）全部 self-reported 或媒体二手，按 KB-RSI07 **不采信、不映射判定**。

---

## 二、一手机制精读（逐字锚点）

### 2.1 问题与定位

> README.zh：「EwokOS 是一个**为 AI 时代边缘计算准备的**轻量级微内核操作系统……**不是 Linux 或任何其他现有操作系统的改造或分支**——内核、用户空间服务、GUI/窗口系统和原生 C 库全部从零编写。」8 年、约 60 万行、近 8000 次提交（作者/媒体自述，不采信为判定依据）。

### 2.2 核心/BSP 分层（一手 `internal.h` 逐字）

> "The core (api/module/mem/launch/stream/occupancy) owns handle validation, object lifetime and launch parameter packing. **Everything touching a device or an image format lives in a BSP library** (libkudabsp.a, built per machine)."

- `struct kuda_backend` 虚表 27 个函数指针：probe/device_name/device_attr/ctx_create/ctx_destroy/module_load_image/mem_*/launch/stream_*/event_* 等。核心只经虚表与后端对话。
- **四符号链接契约**：`kuda_backend_bsp`（硬件后端选择器，返回 NULL → `kuInit` 走模拟器）、`kuda_sim_module_ops`、`kuda_sim_device_attr`、`kuda_sim_arch_ok`。`bsp_default.c` 提供**弱符号兜底**，只链核心也能活；机器 Makefile 用 `-u kuda_backend_bsp -u kuda_sim_module_ops` + `--start-group BSP_LIB KUDA_LIB` 强制拉出强定义。
- **所有权**：上下文（侵入式链表）拥有模块/流/事件，模块拥有它发出的函数句柄，销毁拥有者即销毁其所拥有。
- **句柄诚实**："A handle is valid iff it is reachable from the live context list (`kuda_*_live`): **validation never dereferences the handle**, so a stale handle to a destroyed object is rejected without touching freed memory."

### 2.3 API 面 M0 子集（一手 `kuda.h` / wiki §28.1）

`KUDA_VERSION 12000`，镜像 NVIDIA driver API 的 M0 子集：`kuInit`/`kuDeviceGet*`/`kuCtx*`/`kuModuleLoad`/`kuLaunchKernel`/stream/event/occupancy 等；平名别名（`#define kuMemAlloc kuMemAlloc_v2`）与 NVIDIA 头一致，既有源码只改前缀。**刻意不实现**：PTX JIT、array/纹理、图形互操作、统一/托管内存、IPC 句柄、CUDA graph。**已声明偏差**：上下文进程级非线程级、库非线程安全、销毁上下文连带释放其全部资源。

### 2.4 CPU 模拟后端（一手 `backend_sim.c` / wiki §28.4）

- **显存即宿主内存**：每笔分配带 16 字节跟踪头 `malloc`；`sim_range` 校验每次 memcpy/memset/launch，重复释放被拒；模拟设备报告 8 GB。
- **kernel 是 GPU 算子的 C 孪生体**，经 `kuda_sim.h` 描述符表注册；harness 按 grid×block 逐线程调用，喂与 GPU 路径**完全相同的打包参数窗口**；`sim_abi_matches` 拒绝 cubin 参数布局与孪生体不一致的发射（廉价 ABI 交叉校验）。
- **真 cubin 可绑定孪生体**；流是空操作但事件用 `CLOCK_MONOTONIC` 打时间戳仍可测；模拟设备模型来自 BSP，8gen3 上报告 Adreno 形态限制而非泛型数值。
- 无 BSP / probe 零设备 → `kuInit` 透明落到模拟器，同一份源码照跑。

### 2.5 每机器 BSP：Adreno 690 与 GA10B（wiki §28.5/§28.6）

- Adreno 690 BSP 吃 `ops.q8b` 镜像（magic `"KUDQ"`），宿主端 `tools/generate.c` 把 GLSL compute `.comp` 经 mesa/ir3 编译打包；launch 走 `g2dd` CL 路径，延迟批处理（≤128 workgroup 攒批，8 条一批 flush）+ 链式 IB + ring 排队；64 MB 物理连续 shm 池，零拷贝 CB0 恒等映射。
- 算子集就是一套 LLM decode 栈：gemv/rmsnorm/silu/rope/argmax/attention_decode_gqa + q4k/q6k 量化 GEMV。
- GA10B（Orin Nano）是 M1 计算路径非 KUDA BSP：消费真实 nvcc sm_87 cubin，共用 cubin 解析器与 QMD 构建器及 cbank0 参数窗口（`param_base` 0x160）。

---

## 三、严格去重划界（已覆盖不重建）

| 锚点 | 判定 | 依据 |
|---|---|---|
| 1 分层 GPU 兼容 | **真空缺 → HCL** | `interface_contract_honesty` 别名路由≠实际后端、`proof_boundary_honesty` 证明边界、`contract_authority_boundary` 静态文本vs机器结果，均非核心/BSP 虚表解耦；`DEEPINFER_DEEP_READ` 多厂商但明言范畴不同 |
| 2 源码级≠二进制兼容 | **并入 HCL/CSH** | 全仓无「源码级 vs 二进制免改 vs 重新编译适配」编码 |
| 3 CPU 兜底/统一内存声明 | **真空缺 → UMF** | `memory_scope_probe` 记忆作用域、`adaptive_compute_routing_probe` 难度分诊、`self_sustain_chain_probe` dispatch fallback、`contract_authority_boundary` 禁止 fallback（语义相反） |
| 4 自报吞吐倍数 | **已覆盖，不重建** | `secondary_source_probe`/`claim_rigor_probe`/`control_coverage_probe`/`benchmark_claim_probe` self-reported 折扣族 |
| 5 全栈自研微内核 OS | **不代码化** | 属项目溯源事实，写报告即可；`DEEPINFER_DEEP_READ` 明写工程系统类比不证成 AI 设计 |
| 6 无 GPU 回退 | **并入 UMF** | 无「无 BSP 透明回退且结果等价」专门判据 |
| 7 轻量化重于峰值算力 | **已覆盖，不重建** | `adaptive_compute_routing_probe`/`compute_saturation_honesty`/`benchmark_maintenance_debt_probe` 已覆盖 |

全仓 `ewokos/kuda/GA10B/Adreno/VideoCore` 专名零命中。

---

## 四、三只读探针落点（可迁移借鉴）

| 探针 | sha8 | 判据 | selfcheck | live |
|---|---|---|---|---|
| `svagent/hardware_compat_layering.py` | `a34e00e6` | 设备逻辑在 BSP 不在核心 / backend 虚表 / 换硬件源码不变 / 源码级≠二进制 / 子集范围声明 | 27/27 `HCL_PROBE_SCORED` | `HCL_LIVE_GREEN` |
| `svagent/unified_mem_fallback.py` | `388c4a32` | CPU 兜底永远在场 / 无 BSP 透明回退结果等价 / 不虚报统一内存 / 零拷贝声明绑实测 | 27/27 `UMF_PROBE_SCORED` | `UMF_LIVE_GREEN` |
| `svagent/compat_scope_honesty.py` | `b2c962e3` | 承诺/不承诺面成对 / 不支持返回明确 NOT_SUPPORTED / 陈旧句柄拒绝不解引用 | 23/23 `CSH_PROBE_SCORED` | `CSH_LIVE_GREEN` |

三探针均受控枚举 + 真 bool、字面串伪装 `INVALID_INPUT`、中文锚点集中、`blocked_at` 短路、六字段边界固定、flag 不自封 GREEN、不注册 `_LAZY`、用 `live_shots()`。测试 `tests/test_ewokos_kuda_20261206.py`（sha8 `1e5e4d76`）34 项逐类反向注入全过。prereg `prereg_ewokos_kuda_20261206.json`（sha8 `bf69c299`）先锁后改，回读一致。

**可迁移的方法论借鉴**（非数字、非代码、非自报结论）：
1. **核心/BSP 虚表解耦**：机器无关逻辑与设备相关逻辑用显式接口切开，弱符号兜底保证"纯核心也能活"——对任何多后端系统（含 Agent 的多模型/多工具后端）是直接可借的架构纪律。
2. **源码级兼容要如实画边界**：`cu*→ku*` 机械改名 + M0 子集 + 不支持处显式 `NOT_SUPPORTED`，比"号称全兼容但静默误编译"诚实得多；本仓 `compat_scope_honesty` 即把这条固化为判据。
3. **CPU 兜底永远在场**：无 GPU 透明回退、结果等价、GPU 只增速度不改结果——"降级路径不是补丁而是一等公民"。
4. **句柄存活判定不解引用句柄**：遍历存活链表验证，陈旧句柄拒绝而不触碰已释放内存——防御性设计，可直接映射到本仓对象生命周期纪律。
5. **ABI 交叉校验**：GPU 版与 CPU 孪生体参数布局一致性校验（`sim_abi_matches`）——双实现一致性的廉价判据。

---

## 五、诚实结论与边界

- 只借结构纪律，**不采信任何 self-reported 或媒体二手数字**；不承认"CUDA 被开源"的媒体叙事，以一手文档为准。
- 未安装、未执行 EwokOS/KUDA 任何代码；源码仅在 artifact 临时区只读精读，未入仓、未推远端。未承诺真有 GPU/兼容层在跑（存在≠有效性 KB-META01/KB-RSI07）。
- 工程系统（OS/GPU 驱动）类比不证成 AI 设计（KB-STRUCT05）。
- 未改权威口径/门禁/判定；四冻结锚点全等（2cd9fdbe/46a99d2c/fadd8e7b/38de9b64）；盲区 98/98/98、自检 100/6/0、`_LAZY` 279 未变；token 敏感 0。
- 未自封 L3/L5、未开 WMA、未删仓；生产级复审未重跑，不宣布生产放行。

固定六字段：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
