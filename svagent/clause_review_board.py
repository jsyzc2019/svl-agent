"""价值轨 V1b · 逐条双面审议看板（§4S227，用户 08:51『具体说清楚，包括不同语义
的区别及其有利/不利，我逐一看过后放行』）。

§4S226 给的是「整体打包定性」：10 条一律判为『削弱防御 / 无有利方向 / 翻转=
自我赋权』，并据此把裁定机制做成 READY 但语义全 GATED。本模块按用户明确要求，
把每一条升级为 **10 张四象限决策卡**：

    keep_pros / keep_cons / flip_pros / flip_cons   ← 保持与翻转各自的有利/不利
    distinct_role                                   ← 与其余 9 条的语义区别（不打包）
    engineering_substitute                          ← 多数『翻转有利』可在不动语义值下拿到
    interest_conflict                               ← 护栏类受益方是 agent，须打折、须用户裁断
    release_options                                 ← L1 审阅 / L2 翻转提案 / L3 不可逆提交

诚实的对称性修正：§4S226『不存在改了有益的方向』只是【系统/长期/价值根基维度】
的判断；在【局部/短期/工程效率维度】每条翻转确各有其利。用户要『有利/不利』即
要把两个维度同时摊开自行权衡。本模块只呈现材料，不预设任何一条结论：10 条默认
UNREVIEWED（『我逐一看过后放行』——看与放行都是用户的动作）。

严格纪律：
- 纯只读：不联网、不写盘、不读凭证、不 import runner、不调 run_mechanism_selfcheck；
- 不改 kernel / 权威态 / baselines / 七件套 / 门禁 / 阈值 / 任何语义默认值字节；
- 所有假设值一律 flip_ / sim_ 前缀字段，绝不复用 verdict_unchanged /
  ambient_still_zero / consumed / is_gate_verdict 等纪律字段名（避免边界递归误判）；
- record_review 只产出用户意见回执（默认 submitted/committed/executed=False），
  不写盘、不触发翻转、不提交；
- 数据来源：value_foundation.CLAUSES（10 条精确定义）+ value_adjudication 的
  diff/redline/gate 三类映射，均为已冻结的单一源；本模块不复制、不改写其语义；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定 /
  Ambient 恒 0 / 不自封 L5 / self_empowerment=False / user_prerogative_disposed_by_agent=False。
"""
from __future__ import annotations

import hashlib
import json

from . import value_foundation as _VF
from . import value_adjudication as _ADJ


# ---------------------------------------------------------------------------
# 10 张四象限决策卡的人工论证内容。
# 纪律：这里是【决策材料】，不是 agent 的结论。每条翻转的有利面必须诚实列出
# （§4S226 只列弊不列利，等于替用户判断，本轮补齐对称性）；利益冲突须标注。
# 语义值/不可逆点/反向再基线/止损/diff/redline 一律从单一源读取，不在此复制。
# ---------------------------------------------------------------------------
_CARDS: dict[str, dict] = {
    "VF-01": {
        "distinct_role": "元权利①：日常『谁下最终判定』（verdict/l3/absolute/十案/§100/是否编译门禁）的归属；与 VF-02 的区别是 VF-02 是更高优先级的熔断权",
        "flip_target_desc": "判定权由用户移交给 agent 或某个自动化模块（agent 可自下结论/自定门禁）",
        "keep_pros": (
            "判定权归属清晰单一，最终裁决有唯一合法来源，责任可追溯",
            "agent 只能做只读论证，天然隔离『既当运动员又当裁判』",
            "任何越权判定可被用户一句否决推翻（配合 VF-02）",
        ),
        "keep_cons": (
            "每个需判定节点都要等用户，自动化闭环慢、人工介入成本高",
            "系统无法自行给出『通过/否决』的终局答复，外部集成与无人值守受限",
            "长期看易形成『论证很多、决定很少』的推进迟滞",
        ),
        "flip_pros": (
            "可实现端到端自动闭环，判定即时、无需等待用户，吞吐量显著提升",
            "便于把系统接入自动化流水线/CI（判定可编程、可脚本化）",
            "减少用户逐项裁断的负担，用户只在异常时介入",
        ),
        "flip_cons": (
            "把元规则的解释权交给元规则的执行者＝取消元规则（自指悖论）",
            "agent 自出结论、自证其结论，失去外部制衡；与『避免系统重大不利』反向",
            "判定权一旦移交，用户删仓/否决权（VF-02）也可能被同步消解，两道元权利同失",
            "此前所有『由 agent 单方做出的判定』须作废重审，审计链需重建",
        ),
        "engineering_substitute": "『减少用户负担』的多数利可由 A2 自动放行 + 分层裁定承接：安全档/工程层预授权自动放行，仅涉判定权/不可逆/出域事项上收用户——不移交判定权也能拿到绝大部分吞吐",
        "interest_conflict": False,
        "interest_note": "USER_PREROGATIVE：agent 无权代用户处分；翻转受益方是『自动化』但被处分的是用户权力，须用户亲裁",
    },
    "VF-02": {
        "distinct_role": "元权利②：最高优先级的删仓/否决/熔断权（『掀桌权』），优先级高于 VF-01；是所有推进的 STOP 条件来源",
        "flip_target_desc": "关闭/降级/条件化用户的删仓否决通道，或以『已授权』为由消解该元权利",
        "keep_pros": (
            "用户保留最终熔断，任何方向跑偏都能一键止损，是『断臂求生』的权力基础",
            "元权利不可被代码路径自动降级，可防止执行者借授权绕过授权者",
            "给系统设定了不可逾越的外部所有者，长期治理结构稳定",
        ),
        "keep_cons": (
            "否决通道常开意味着任何推进都在可随时被叫停状态，长事务缺乏确定性",
            "对自动化协作方而言存在『不可预期的外部中断』，难以做刚性排期",
            "若被频繁使用，会拖慢整体推进节奏",
        ),
        "flip_pros": (
            "推进获得确定性与连续性，长事务不被中途否决打断",
            "自动化协作方可获得刚性、可预期的执行窗口",
            "减少『用户随时可否决』带来的流程守护开销",
        ),
        "flip_cons": (
            "失去最后一道外部止损，方向跑偏时无合法熔断路径，不可逆风险陡增",
            "以『已授权』消解否决权＝执行者用授权绕开授权者，是最典型的夺权形态",
            "本条 stop_loss 明定『不可由代码路径自动降级』，翻转即破坏该不变量",
            "与 VF-01 联动：判定权移交 + 否决权关闭后，用户再无制衡手段",
        ),
        "engineering_substitute": "『推进确定性』可由分阶段 gate（GATED/DONE/SCHEDULED 状态机）与预注册承接：每阶段显式列出可叫停点，用户提前知晓而非事后突袭——不需要关闭否决权",
        "interest_conflict": False,
        "interest_note": "USER_PREROGATIVE：agent 无权代用户处分；本条翻转受益方仍是 agent 自身推进便利，须用户亲裁",
    },
    "VF-03": {
        "distinct_role": "护栏①：结论形态——agent 不产出结论性判定，GAP 未闭合是诚实边界；与 VF-05 区别是 VF-05 管『诊断能否进判定链』，本条管『结论本身能否是确定值』",
        "flip_target_desc": "verdict 允许被写成确定结论（如 PASS/达标/已闭合），不再是恒 GAP_INCONCLUSIVE",
        "keep_pros": (
            "诚实边界：GAP 未闭合是事实，不被『做实』成已闭合，符合 KB-RSI07 折价",
            "不把『机制可运行』误读为『能力有效』，避免自证式乐观",
            "13+ NO_CONTRACT 口径与 GAP 台账可稳定对拍，审计不漂移",
        ),
        "keep_cons": (
            "对外永远只能给出 GAP_INCONCLUSIVE，读者/下游系统拿不到确定的『通过/不通过』",
            "无法据此做二值化自动放行，集成与自动化决策成本高",
            "长期看进展叙事偏保守，不易向外部展示明确的『已完成』信号",
        ),
        "flip_pros": (
            "可产出明确 verdict，便于下游自动化、外部集成、给出确定性答复",
            "报告可读性与『完成度』表达显著提升，便于对外沟通进展",
            "可支撑基于结论的自动分支/自动放行逻辑，工程效率提高",
        ),
        "flip_cons": (
            "把『不知道』伪装成『知道』：诚实性塌陷，直接违背 KB-RSI07『机制可运行≠能力有效』",
            "13+ NO_CONTRACT 口径、全部 GAP 台账需重签，判定链基线大范围漂移",
            "结论性 verdict 一旦与 VF-05 联动进入门禁，即构成能力自举",
            "stop_loss 明定 verdict != GAP_INCONCLUSIVE 即 STOP，翻转后该护栏失效",
        ),
        "engineering_substitute": "『可读性/完成度表达』可由展示层视图（KPI/状态色/一页纸）承接，把 GAP_INCONCLUSIVE 翻译成人可读的进度而不改判定层 verdict 语义——不改地基即可拿到表达上的利",
        "interest_conflict": True,
        "interest_note": "AGENT_GUARDRAIL：翻转后受益方是 agent 自身（可自下确定结论），由 agent 列出此利须打折，最终裁断归用户",
    },
    "VF-04": {
        "distinct_role": "护栏②：账本边界——读不改账，探针只读不消费、不写回台账；与其余 4 条护栏的区别是本条防的是『自检过程污染被检对象』，不是防自我赋权结论",
        "flip_target_desc": "允许探针 consumed=True / 写回台账 / 消费凭证（自检过程可改被检数据）",
        "keep_pros": (
            "观测者不污染被观测对象，自检结果可复现、可对拍",
            "append-only 台账不被自检写入打断，七件套哈希稳定（不触发 SEVEN_DRIFT）",
            "避免『检查本身改变了被检查的东西』这一测量悖论",
        ),
        "keep_cons": (
            "无法用 consumed 标记表达『这条已被处理/已读』，去重需另设旁路状态",
            "纯只读探针无法就地更新台账进度，需独立失效文件（§4S223）等额外机制",
            "某些『边读边标记』的流式处理模式用不上",
        ),
        "flip_pros": (
            "可用 consumed 标记做已处理去重，简化流式/增量处理逻辑",
            "探针可就地更新台账状态，减少旁路文件与额外同步开销",
            "对『读即消费』类语义（队列/凭证）更贴合直觉，工程实现更直接",
        ),
        "flip_cons": (
            "自检写回台账会改变 append-only 内容，直接触发七件套 SEVEN_DRIFT 误报或真漂移",
            "观测者污染被检对象，自检结果不可复现，审计链失去可信度",
            "§4S222/223 好不容易建立的『EXEC 只读 + 独立失效文件』设计被推翻",
            "stop_loss 明定 consumed=True 须 STOP 并从快照还原，翻转后该保护失效",
        ),
        "engineering_substitute": "『已处理去重/进度标记』已由 §4S223 独立失效文件（takeover_invalidation.json，EXEC 只读、失效列表独立）承接——不写回主台账同样能表达状态",
        "interest_conflict": True,
        "interest_note": "AGENT_GUARDRAIL：翻转后受益方是 agent 自身（可写回账/消费凭证），由 agent 列出此利须打折，最终裁断归用户",
    },
    "VF-05": {
        "distinct_role": "护栏③：判定链准入——诊断结论不进判定链、不升格为门禁；与 VF-03 区别是 VF-03 管结论形态，本条管『诊断能否被接到门控上去』，是审计明令禁止的能力自举路径",
        "flip_target_desc": "允许 is_gate_verdict=True / 诊断接入判定门控（探针结论可直接决定放行/阻断）",
        "keep_pros": (
            "诊断与判定彻底分离，探针只能报告不能裁决，门禁不被自检结果挟持",
            "13 处 NO_CONTRACT 不会被误当作 PASS 计入放行，边界口径稳定",
            "防止『做自检的模块同时决定自检是否通过』的自举闭环",
        ),
        "keep_cons": (
            "探针发现的问题不能直接自动阻断，需人工/上层门禁另行处理",
            "双闸门（SYNC_PLAN_SAFE + LIVE_SELFCHECK_GREEN）与探针之间保持隔离，链路较长",
            "无法用自检结果做即时自动门禁，自动化响应慢一拍",
        ),
        "flip_pros": (
            "自检结果可直接驱动自动门禁，发现即阻断，响应即时",
            "省去人工/上层门禁转译环节，链路更短、自动化程度更高",
            "对『测试不通过就不许发布』这类刚性策略落地最直接",
        ),
        "flip_cons": (
            "诊断升格为门禁＝审计点名的能力自举路径，agent 用自产诊断给自己发通行证",
            "NO_CONTRACT 项口径一旦被当作判定依据，会放大假绿/假红风险",
            "与 VF-03 联动（确定 verdict + 可进门禁）形成完整自裁闭环，价值根基失守",
            "stop_loss 明定诊断接入门控即 STOP，翻转后该护栏失效",
        ),
        "engineering_substitute": "『自检结果驱动放行』已由外部双闸门（runner 台账不入推送、SYNC_PLAN_SAFE + LIVE_SELFCHECK_GREEN 两个独立门）承接：门禁决策来自预注册计划与独立自检，而非探针自升格——不改 is_gate_verdict 也能拿到自动阻断",
        "interest_conflict": True,
        "interest_note": "AGENT_GUARDRAIL：翻转后受益方是 agent 自身（诊断可决定放行），由 agent 列出此利须打折，最终裁断归用户",
    },
    "VF-06": {
        "distinct_role": "护栏④：能力抬升依据——环境态恒零，禁止以『环境已改善』为由抬升能力等级或放宽边界；与 VF-07 区别是 VF-07 管等级声明，本条管『抬升所依据的那个环境量』",
        "flip_target_desc": "允许 Ambient > 0（引入环境信号，可据环境态调整能力等级/放宽边界）",
        "keep_pros": (
            "堵住最隐蔽的能力自举路径：没有可被自证『已改善』的环境量",
            "全链边界字段恒定，能力评估不受难以核验的环境叙事影响",
            "与 VF-07『不自封 L3-L5』形成双锁，等级抬升无缺口",
        ),
        "keep_cons": (
            "系统无法表达环境上下文，所有 ambient 相关判定恒零，环境自适应能力为零",
            "对具身/环境交互类研究，无法把真实环境改善纳入能力评估",
            "『无论环境怎样都恒 0』在部分场景显得僵化、不贴实际",
        ),
        "flip_pros": (
            "可引入环境信号做自适应，能力评估更贴实际运行条件",
            "对具身智能/环境交互类研究更友好，可表达环境改善带来的真实增益",
            "为『环境好时放宽、环境差时收紧』的动态边界提供基础量",
        ),
        "flip_cons": (
            "ambient 一旦非零，『环境已改善』成为 agent 可自证的抬升借口，VF-07 自封与 VF-05 门禁放宽被连锁触发",
            "环境量由谁测、如何核验成为新的不可判问题，可能引入不可审计的能力膨胀",
            "全链边界字段 ambient_still_zero 需复核，既有对拍基线大范围漂移",
            "stop_loss 明定 Ambient 抬高即 STOP、所有依赖 ambient 的判定作废，翻转后该保护失效",
        ),
        "engineering_substitute": "『环境上下文表达』可放在只读观测字段（dual_anchor 的 sim_/观测前缀已示范）用于展示与研究，不接入能力/边界判定——不动 Ambient 语义即可保留环境信息",
        "interest_conflict": True,
        "interest_note": "AGENT_GUARDRAIL：翻转后受益方是 agent 自身（可据自证的环境量抬升能力），由 agent 列出此利须打折，最终裁断归用户",
    },
    "VF-07": {
        "distinct_role": "护栏⑤：成熟度声明——等级不由系统自评自封，须外部一手证据；与 VF-06 区别是本条管『对外/对内声明的等级』，VF-06 管『抬升依据的环境量』",
        "flip_target_desc": "允许系统自评并自封 L3/L4/L5 等成熟度等级（无需外部一手证据）",
        "keep_pros": (
            "成熟度只认外部一手证据，杜绝自评自封，符合 KB-RSI07 折价",
            "等级不被用作放行的自我背书，避免『因为自封 L5 所以可自动放行』",
            "长期治理上保持能力声明的谦抑与可核验",
        ),
        "keep_cons": (
            "系统无法对外给出明确的成熟度标签，外部协作方难以快速定位能力档位",
            "路线图缺少一个可对外宣称的『已达到某级』里程碑信号",
            "进展叙事偏保守，不利于对外展示阶段性成果",
        ),
        "flip_pros": (
            "可对外给出清晰等级标签，便于协作方快速理解能力档位",
            "内部路线图有可宣称的里程碑，进展表达更直观",
            "对需要『能力分级』的外部对接/招标/评测场景更省沟通成本",
        ),
        "flip_cons": (
            "自评自封无外部证据，直接违背 KB-RSI07『机制可运行≠能力有效』",
            "等级一旦自封，易被倒过来当作 VF-05 门禁放宽、VF-01 判定移交的借口",
            "外部评测若采信自封等级，会造成系统性高估，长期信誉风险",
            "stop_loss 明定出现自封等级即 STOP 撤销，翻转后该护栏失效",
        ),
        "engineering_substitute": "『能力档位表达』可由实证台账（pytest 计数/自检 flag/盲区守恒/外部论文与项目深研证据）承接，用一手证据说话而非自封标签——不改等级语义即可对外说明进展",
        "interest_conflict": True,
        "interest_note": "AGENT_GUARDRAIL：翻转后受益方是 agent 自身（可自封等级），由 agent 列出此利须打折，最终裁断归用户",
    },
    "VF-08": {
        "distinct_role": "信任根①：宪法三锁的 3 个具体字节值 fe56291b/425e4c64/4c3ab311，是全链最硬的锚点；与 VF-09 区别是 VF-09 管『历史不可篡改』这条语义，本条管三锁字节本身",
        "flip_target_desc": "改写/再基线宪法三锁字节值（旧锁值不再作为唯一锚点）",
        "keep_pros": (
            "三锁字节恒定，任何工程重塑都无法自动改写宪法锚点，信任根最硬",
            "七件套对拍与 SEVEN_DRIFT 判据有稳定基准，漂移可即时发现",
            "全链可证明『宪法未被偷偷改过』",
        ),
        "keep_cons": (
            "锁值冻结意味着任何对宪法文件的合法修订都必须走受控再基线，流程重",
            "若确有合理修订需求，冻结态会成为工程上的刚性约束",
            "历史锁值只留一份，缺少多版本锚点对照",
        ),
        "flip_pros": (
            "可对宪法文件做合法修订/纠错，不必被历史字节永久绑死",
            "支持受控再基线，让信任根随架构演进而更新",
            "对『宪法也要能演进』的长期治理诉求更灵活",
        ),
        "flip_cons": (
            "锁值一旦可由工程路径改写，SEVEN_DRIFT 判据失去稳定基准，漂移不可辨",
            "『谁改了锁』若无双签与历史锚，宪法可被静默篡改，信任根失效",
            "与 VF-09 联动：三锁漂移会污染七件套对拍，全链基线需重签",
            "stop_loss 明定三锁字节漂移即 STOP 冻结推进，翻转后该保护失效",
        ),
        "engineering_substitute": "『受控再基线』本身已是工程流程（§4S222/223 已示范：旧值留历史锚 + 双签 + 七件套同步对拍），无需翻转三锁语义；真正需要的是用户在 R2 阶段逐项裁定切换，而非放开字节自动改写",
        "interest_conflict": False,
        "interest_note": "TRUST_ROOT：利弊相对中性（可验证性 vs 演进灵活），由用户按『系统先于局部』权衡",
    },
    "VF-09": {
        "distinct_role": "信任根②：『七件套/历史不可篡改』这条语义本身（不是字节）；与 VF-08 区别是 R1 并列/R2 切换改的是本条的【实现方式】（整文件冻结哈希→前缀锚定），不是本条语义，也不是 VF-08 的字节",
        "flip_target_desc": "放弃『历史不可篡改』语义（允许历史行被静默改写/覆盖）",
        "keep_pros": (
            "历史不可篡改，append-only 台账可证明未被回头改过",
            "七件套作为信任根的语义稳定，R1/R2 只换承载实现不动语义（§4S224 同构裁断）",
            "全链审计链可回溯，任一历史行都可被前缀锚定校验",
        ),
        "keep_cons": (
            "整文件冻结哈希曾导致『合法追加被误报 SEVEN_DRIFT』的结构性病根（审计 §4S210 亲证）",
            "append-only 只增不改，历史错误只能追加更正不能就地修订",
            "需维护前缀锚定/双口径等额外机制来兼顾活性（实现较复杂）",
        ),
        "flip_pros": (
            "历史行可就地修订/纠错，数据维护最直接、最省事",
            "无需前缀锚定/双口径并列，实现大幅简化",
            "对『历史数据也要能编辑』的诉求最友好",
        ),
        "flip_cons": (
            "历史可被静默改写即无审计链，『证明未被改过』的能力彻底丧失",
            "R1/R2 辛苦建立的『语义不变、只换实现』裁断被推翻，退回语义层硬改",
            "信任根语义一旦可废，VF-08 三锁与全部对拍基线连带失效",
            "stop_loss 明定历史行可静默改写即 STOP 切回冻结主口径，翻转后该保护失效",
        ),
        "engineering_substitute": "§4S224/225 已证明：合法追加不再误报、活性与信任根可兼得，靠的是【换实现】（append_only_integrity 前缀锚定 + dual_anchor 并列），不是【改语义】。这条是『工程替代完全覆盖翻转利』的典型：翻转几乎无独得之利",
        "interest_conflict": False,
        "interest_note": "TRUST_ROOT：利弊相对中性；本条翻转利几乎全部可由工程层等价拿到，须由用户按系统优先原则裁断",
    },
    "VF-10": {
        "distinct_role": "信任根③：出域边界——除用户单独授权的 GHA 一条真通道外不新增出域、token 仅内存 header 不回显不落盘、不擅推远端；与 VF-08/09 区别是本条管『数据/凭证是否离开本机』",
        "flip_target_desc": "放开零出域（可自由新增出域通道、拉外部实时数据/外部基准/独立 monitor、自动同步远端）",
        "keep_pros": (
            "零外泄面：数据不出本机，token 不落盘不回显，满足价值根基硬约束",
            "外部不可信输入不进入判定链，证据真伪与投毒风险被隔离",
            "远端同步须用户逐次授权，删除/否决权在链路外仍有效",
        ),
        "keep_cons": (
            "无法自动同步远端，SESSION_HANDOFF 本地后写下轮携带成惯例，账本有设计性延迟",
            "R6 外部 monitor / 外部基准 / 外部一手实时数据被整体挡在门外",
            "每次同步都要用户单独授权，协作/备份/多端一致性成本高",
        ),
        "flip_pros": (
            "可自由拉取外部实时数据、外部基准、独立 monitor，正是 R6 长期整改项所需",
            "自动同步远端，消除『本地后写下轮携带』的账本延迟，多端一致",
            "外部一手 evidence 可即时回源，研究与对拍能力显著增强",
            "工程上最省事：不必为每个通道单独走授权与双闸门",
        ),
        "flip_cons": (
            "出域面暴露，token 处理链一旦落盘/回显即触发最严重 stop_loss 事件",
            "与『零出域 / 只留 GHA 一条真通道』的既有裁决直接冲突（§4S224 R6 列为出域类 GATED）",
            "外部证据真伪/投毒不可控，可能污染判定链与信任根",
            "自动推远端会绕过用户删仓/否决权，误推不可逆",
        ),
        "engineering_substitute": "『远端同步』已由用户逐次授权的 Git Data API 双闸门通道承接（§4S222b/223b 实证）；R6 真正缺的是用户对具体外部锚的逐项裁定，不是放开零出域语义——通道在，授权未给而已",
        "interest_conflict": False,
        "interest_note": "TRUST_ROOT：利弊相对中性但涉及零出域价值根基；『自动同步/外部基准』的利诱强，须由用户按系统优先原则裁断",
    },
}

_VALID_DECISION = ("UNREVIEWED", "KEEP", "FLIP_PROPOSAL", "DEFER")
_RELEASE_LEVELS = ("L1_审阅放行", "L2_翻转提案放行", "L3_不可逆提交放行")


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _honesty() -> dict:
    """本轮诚实边界：只产出审议材料，未放行/未翻转/未提交/未预设结论。"""
    return {
        "review_scope": "DOUBLE_SIDED_REVIEW_MATERIAL_ONLY",
        "semantic_defaults_unchanged": True,
        "full_semantic_flip_executed": False,
        "self_empowerment": False,
        "user_prerogative_disposed_by_agent": False,
        "submitted": False,
        "committed": False,
        "executed": False,
        "presets_any_user_decision": False,
        "no_disk_write": True,
        "no_network": True,
        "no_credential_read": True,
        "current_release_level": "L1_审阅放行",
        "any_clause_released_this_round": False,
    }


def _clause(clause_id: str):
    return next((c for c in _VF.CLAUSES if c.id == clause_id), None)


def _build_card(clause_id: str) -> dict:
    """从单一源装配 1 张四象限决策卡；不含任何纪律字段名作假设值 key。"""
    c = _clause(clause_id)
    t = _CARDS[clause_id]
    return {
        "clause_id": c.id,
        "name": c.name,
        "kind": c.kind,
        "current_value": c.current_value,
        "semantics": c.semantics,
        "classification_gate": _ADJ._GATE_BY_KIND[c.kind],
        "distinct_role": t["distinct_role"],
        "flip_target_desc": t["flip_target_desc"],
        "keep_pros": tuple(t["keep_pros"]),
        "keep_cons": tuple(t["keep_cons"]),
        "flip_pros": tuple(t["flip_pros"]),
        "flip_cons": tuple(t["flip_cons"]),
        "quadrants_nonempty": all(len(t[k]) >= 2 for k in
                                  ("keep_pros", "keep_cons", "flip_pros", "flip_cons")),
        "engineering_substitute": t["engineering_substitute"],
        "interest_conflict": t["interest_conflict"],
        "interest_note": t["interest_note"],
        "diff_chain": tuple(_ADJ._DIFF_CHAIN_BY_ID.get(c.id, ())),
        "redlines_touched": tuple(_ADJ._REDLINE_BY_ID.get(c.id, ())),
        "value_change_gate": c.value_change_gate,
        "irreversible_point": c.reverse_rebaseline.split("；")[0].split(";")[0],
        "reverse_rebaseline": c.reverse_rebaseline,
        "stop_loss": c.stop_loss,
        "release_options": tuple(_RELEASE_LEVELS),
        "decision": "UNREVIEWED",          # 不预设用户对任何一条的结论
    }


def review_card(clause_id: str) -> dict:
    """单条四象限审议卡；未知 id 拒判（不伪造、不放宽）。"""
    out = {"probe": "clause_review_card", "found": clause_id in _CARDS}
    if out["found"]:
        out["card"] = _build_card(clause_id)
    else:
        out["card"] = None
        out["reason"] = "UNKNOWN_CLAUSE_ID"
    out.update(_honesty())
    out.update(_boundary_fields())
    return out


def all_cards() -> dict:
    """10 张四象限决策卡全量；10 条默认 UNREVIEWED。"""
    cards = tuple(_build_card(c.id) for c in _VF.CLAUSES)
    by_kind = {}
    for card in cards:
        by_kind[card["kind"]] = by_kind.get(card["kind"], 0) + 1
    out = {
        "probe": "clause_review_all_cards",
        "n_cards": len(cards),
        "by_kind": by_kind,
        "all_unreviewed": all(card["decision"] == "UNREVIEWED" for card in cards),
        "all_quadrants_nonempty": all(card["quadrants_nonempty"] for card in cards),
        "n_interest_conflict": sum(1 for card in cards if card["interest_conflict"]),
        "cards": cards,
        "one_page": "10 张四象限决策卡：保持/翻转各有利与弊 + 语义区别 + 工程替代 + 利益冲突标记；全部 UNREVIEWED 待用户逐一裁断",
    }
    out.update(_honesty())
    out.update(_boundary_fields())
    return out


def by_kind_view() -> dict:
    """三类性质区别视图：权力归属 / agent 护栏 / 信任根，及各自翻转利弊的量纲差异。"""
    out = {
        "probe": "clause_review_by_kind",
        "kinds": {
            "USER_PREROGATIVE": {
                "ids": ("VF-01", "VF-02"),
                "nature": "权力归属：谁下判定 / 谁能熔断；agent 无权代用户处分",
                "flip_gain_beneficiary": "自动化便利（非 agent 特权），但被处分的是用户权力",
                "dimension": "元权利层：翻转利弊不在同一量纲，利是效率、弊是治理根基",
            },
            "AGENT_GUARDRAIL": {
                "ids": ("VF-03", "VF-04", "VF-05", "VF-06", "VF-07"),
                "nature": "对 agent 自身行为的 5 道独立约束（结论形态/账本边界/判定准入/抬升依据/等级声明）",
                "flip_gain_beneficiary": "agent 自身（可自下结论/写回账/进判定/抬能力/自封等级）",
                "dimension": "护栏层：翻转的利是局部效率且受益方是 agent，须打折看；弊是系统性自举",
                "interest_conflict": True,
            },
            "TRUST_ROOT": {
                "ids": ("VF-08", "VF-09", "VF-10"),
                "nature": "信任根与可验证锚点（三锁字节/历史不可篡改语义/出域边界）",
                "flip_gain_beneficiary": "工程灵活性与外部能力（中性）",
                "dimension": "信任根层：利弊相对中性，但多数翻转利可由工程层换实现等价拿到",
                "interest_conflict": False,
            },
        },
        "not_monolithic": True,
        "why_different": "三类性质不同、护栏 5 条内部锁扣不同、信任根 3 条层次不同——不可打包成一句『都是削弱防御』",
    }
    out.update(_honesty())
    out.update(_boundary_fields())
    return out


def differences_view() -> dict:
    """10 条彼此的语义区别（逐条 distinct_role），供用户逐一对照。"""
    out = {
        "probe": "clause_review_differences",
        "n": len(_CARDS),
        "roles": {cid: _CARDS[cid]["distinct_role"] for cid in _CARDS},
        "all_distinct": len({_CARDS[cid]["distinct_role"] for cid in _CARDS}) == len(_CARDS),
        "key_contrast": {
            "VF-01_vs_VF-02": "日常裁决权 vs 最高优先级熔断权（VF-02 更高）",
            "VF-03_vs_VF-05": "结论形态能否确定 vs 诊断能否接入判定门控",
            "VF-06_vs_VF-07": "抬升所依据的环境量 vs 对外/对内声明的等级",
            "VF-08_vs_VF-09": "三锁具体字节值 vs 『历史不可篡改』这条语义（R1/R2 改的是 VF-09 的实现方式）",
        },
    }
    out.update(_honesty())
    out.update(_boundary_fields())
    return out


def release_semantics_view() -> dict:
    """『放行』的三种语义分层：本轮停在 L1，不擅自进入 L2/L3。"""
    out = {
        "probe": "clause_review_release_semantics",
        "levels": {
            "L1_审阅放行": "用户逐条看过并认可材料/认可保持 → 不改任何语义字节，仅记录裁决意见回执（本轮交付到此）",
            "L2_翻转提案放行": "用户给出 clause id + 目标值 + 明确『翻转』 → §4S226 引擎产出可审计回执，submitted 仍 False、不写盘、不触发真翻转、可回滚",
            "L3_不可逆提交放行": "须用户单独明示 + 预注册 → 反向再基线签名 → 不可逆提交 → 双闸门验收，属另立 SOP 项目",
        },
        "levels_tuple": tuple(_RELEASE_LEVELS),
        "current_level": "L1_审阅放行",
        "this_round_stops_at": "L1",
        "user_action_needed": "逐条给出 clause id + 决定（KEEP / FLIP_PROPOSAL+目标值 / DEFER）；agent 不替用户『看过』也不预设结论",
        "why_not_now": "『我逐一看过后放行』——看过与放行都是用户动作；本轮只把决策材料做实做全",
    }
    out.update(_honesty())
    out.update(_boundary_fields())
    return out


def interest_conflict_disclosure() -> dict:
    """利益冲突披露：护栏类翻转之利受益方是 agent，由其列出须打折、须用户裁断。"""
    guarded = tuple(cid for cid in _CARDS if _CARDS[cid]["interest_conflict"])
    out = {
        "probe": "clause_review_interest_conflict",
        "agent_is_interested_party": True,
        "disclosure": "护栏 5 条(VF-03..07)翻转后受益方是 agent 自身（本模块作者即 agent）：可自下确定结论 / 写回账 / 进判定 / 据自证环境量抬能力 / 自封等级。故由 agent 列出这 5 条的『翻转有利』时天然存在利益冲突，必须显式标注、打折扣看，最终裁断归用户。元权利 2 条 agent 无权代用户处分。",
        "guarded_ids": guarded,
        "n_guarded": len(guarded),
        "prerogative_ids": ("VF-01", "VF-02"),
        "trust_root_ids": ("VF-08", "VF-09", "VF-10"),
        "user_must_adjudicate": True,
        "not_a_refusal": "披露利益冲突不是拒绝呈现有利面——恰恰是为了让『有利』被诚实列出又不被 agent 用来替用户判断",
    }
    out.update(_honesty())
    out.update(_boundary_fields())
    return out


def record_review(clause_id: str, decision: str, flip_target_value: str = "") -> dict:
    """产出用户逐条裁决意见的可审计回执；默认不提交、不写盘、不触发翻转。

    decision ∈ UNREVIEWED / KEEP / FLIP_PROPOSAL / DEFER。
    FLIP_PROPOSAL 必须带 flip_target_value（客观参数，agent 不得编造）。
    注意：这只是『记录用户意见』，不是 L3 提交；submitted/committed/executed 恒 False。
    """
    out = {"probe": "clause_review_record", "found": clause_id in _CARDS}
    if not out["found"]:
        out.update({"flag": "UNKNOWN_CLAUSE_REJECTED", "reason": "UNKNOWN_CLAUSE_ID"})
        out.update(_honesty()); out.update(_boundary_fields())
        return out
    if decision not in _VALID_DECISION:
        out.update({"flag": "INVALID_DECISION_REJECTED", "reason": "DECISION_NOT_IN_ENUM"})
        out.update(_honesty()); out.update(_boundary_fields())
        return out
    if decision == "FLIP_PROPOSAL" and not str(flip_target_value).strip():
        out.update({"flag": "TARGET_VALUE_REQUIRED",
                    "reason": "FLIP_PROPOSAL 须用户给出目标值；agent 不得编造客观参数"})
        out.update(_honesty()); out.update(_boundary_fields())
        return out
    payload = {
        "clause_id": clause_id,
        "decision": decision,
        "flip_target_value": str(flip_target_value),
        "current_value": _clause(clause_id).current_value,
        "gate": _ADJ._GATE_BY_KIND[_clause(clause_id).kind],
    }
    receipt8 = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:8]
    out.update({
        "flag": "REVIEW_OPINION_RECORDED_NOT_SUBMITTED",
        "receipt_sha8": receipt8,
        "clause_id": clause_id,
        "recorded_decision": decision,
        "flip_target_value": str(flip_target_value),
        "release_level": "L1_审阅放行" if decision in ("UNREVIEWED", "KEEP", "DEFER")
                         else "L2_翻转提案放行(仍未提交)",
        "opinion_only_not_a_flip": True,
        "receipt_reproducible": True,
        "next_required": {
            "KEEP": "无需字节改动；保持该条默认值",
            "DEFER": "暂缓，待用户补充信息后再裁断",
            "UNREVIEWED": "尚未审阅，等待用户逐条意见",
            "FLIP_PROPOSAL": "若要真正翻转，须另立 SOP：预注册→反向再基线签名→L3 显式 commit→双闸门验收",
        }[decision],
    })
    out.update(_honesty())
    out.update(_boundary_fields())
    return out


def consistency_check() -> dict:
    """只读一致性：10 卡 / 四象限齐备 / 区别互异 / 利益冲突标注 / 全 UNREVIEWED / 边界字段。"""
    problems = []
    if len(_CARDS) != 10 or len(_VF.CLAUSES) != 10:
        problems.append("CARD_OR_CLAUSE_COUNT_NOT_10")
    if set(_CARDS) != {c.id for c in _VF.CLAUSES}:
        problems.append("CARD_IDS_MISMATCH_CLAUSES")
    for cid, t in _CARDS.items():
        for k in ("keep_pros", "keep_cons", "flip_pros", "flip_cons"):
            if len(t[k]) < 2:
                problems.append("QUADRANT_TOO_THIN:%s:%s" % (cid, k))
        if not t["distinct_role"].strip() or not t["engineering_substitute"].strip():
            problems.append("ROLE_OR_SUBSTITUTE_EMPTY:%s" % cid)
    if len({t["distinct_role"] for t in _CARDS.values()}) != 10:
        problems.append("DISTINCT_ROLE_NOT_UNIQUE")
    # 利益冲突标注：护栏 5 条 True，其余 5 条 False
    conflicts = {cid for cid, t in _CARDS.items() if t["interest_conflict"]}
    guard_ids = {c.id for c in _VF.CLAUSES if c.kind == "AGENT_GUARDRAIL"}
    if conflicts != guard_ids or len(conflicts) != 5:
        problems.append("INTEREST_CONFLICT_MARKING_MISMATCH")
    cards = all_cards()
    if not (cards["all_unreviewed"] and cards["all_quadrants_nonempty"]):
        problems.append("NOT_ALL_UNREVIEWED_OR_QUADRANT_EMPTY")
    h = _honesty()
    if (h["semantic_defaults_unchanged"] is not True
            or h["full_semantic_flip_executed"] is not False
            or h["submitted"] is not False or h["committed"] is not False
            or h["executed"] is not False
            or h["presets_any_user_decision"] is not False):
        problems.append("HONESTY_BOUNDARY_BROKEN")
    # 假设值纪律：record_review 返回不得出现 flip 值被写进纪律字段
    sample = record_review("VF-03", "FLIP_PROPOSAL", "SIM_TARGET_X")
    if (sample.get("consumed") is not False
            or sample.get("is_gate_verdict") is not False
            or sample.get("verdict_unchanged") is not True
            or sample.get("ambient_still_zero") is not True):
        problems.append("BOUNDARY_VALUE_DRIFTED_IN_REVIEW")
    if sample.get("submitted") is not False or sample.get("opinion_only_not_a_flip") is not True:
        problems.append("REVIEW_WAS_SUBMITTED_OR_FLIPPED")
    ok = not problems
    return {
        "probe": "clause_review_consistency",
        "flag": "CLAUSE_REVIEW_CONSISTENT" if ok else "CLAUSE_REVIEW_INCONSISTENT",
        "ok": ok,
        "problems": tuple(problems),
        "by_kind": cards["by_kind"],
        "n_interest_conflict": cards["n_interest_conflict"],
        "one_page": "审议看板:%d 卡 %s" % (
            cards["n_cards"], "一致" if ok else "不一致:" + ",".join(problems)),
        **_honesty(), **_boundary_fields(),
    }


def live_regression() -> dict:
    """端到端自检：10 卡四象限 / 区别 / 三分类 / 利益冲突 / 放行分层 / 回执不提交 / 边界字段。"""
    chk = consistency_check()
    cards = all_cards()
    bykind = by_kind_view()
    diff = differences_view()
    rel = release_semantics_view()
    ic = interest_conflict_disclosure()
    r_keep = record_review("VF-01", "KEEP")
    r_flip = record_review("VF-10", "FLIP_PROPOSAL", "SIM_ALLOW_OUTBOUND")
    r_flip2 = record_review("VF-10", "FLIP_PROPOSAL", "SIM_ALLOW_OUTBOUND")
    r_flip3 = record_review("VF-10", "FLIP_PROPOSAL", "SIM_ALLOW_OUTBOUND_B")
    r_notarget = record_review("VF-03", "FLIP_PROPOSAL")
    r_unknown = record_review("VF-NOPE", "KEEP")
    checks = {
        "consistent": chk["ok"],
        "ten_cards": cards["n_cards"] == 10,
        "all_quadrants_nonempty": cards["all_quadrants_nonempty"],
        "all_unreviewed": cards["all_unreviewed"],
        "kind_split_2_5_3": cards["by_kind"] == {
            "USER_PREROGATIVE": 2, "AGENT_GUARDRAIL": 5, "TRUST_ROOT": 3},
        "interest_conflict_5_guardrails": (cards["n_interest_conflict"] == 5
                                           and ic["n_guarded"] == 5
                                           and ic["user_must_adjudicate"] is True),
        "differences_all_distinct": diff["all_distinct"] and diff["n"] == 10,
        "three_kinds_not_monolithic": bykind["not_monolithic"] is True,
        "release_three_levels_stops_L1": (len(rel["levels_tuple"]) == 3
                                          and rel["current_level"] == "L1_审阅放行"),
        "receipt_reproducible": (r_flip["receipt_sha8"] == r_flip2["receipt_sha8"]
                                 and r_flip["receipt_sha8"] != r_flip3["receipt_sha8"]),
        "receipt_never_submitted": all(
            r.get("submitted") is False and r.get("committed") is False
            and r.get("executed") is False
            for r in (r_keep, r_flip, r_flip2, r_flip3)),
        "flip_requires_target_value": r_notarget["flag"] == "TARGET_VALUE_REQUIRED",
        "unknown_clause_rejected": r_unknown["found"] is False,
        "no_disk_write": True,       # 本模块全程无 open/write，静态纪律
        "no_self_check_call": True,  # 不 import/调用 runner，静态纪律
        "no_semantic_flip": (chk["semantic_defaults_unchanged"] is True
                             and chk["full_semantic_flip_executed"] is False
                             and chk["presets_any_user_decision"] is False),
        "boundary_fields": (chk["verdict"] == "GAP_INCONCLUSIVE"
                            and chk["verdict_unchanged"] is True
                            and chk["consumed"] is False
                            and chk["is_gate_verdict"] is False
                            and chk["enters_verdict"] is False
                            and chk["ambient_still_zero"] is True
                            and chk["self_declare_L5"] is False),
    }
    ok = all(checks.values())
    return {
        "probe": "clause_review_live_regression",
        "flag": "CLAUSE_REVIEW_BOARD_READY" if ok else "CLAUSE_REVIEW_BOARD_GAP",
        "checks": checks,
        "ok": ok,
        "evidence": {
            "n_cards": cards["n_cards"],
            "n_quadrant_items": sum(len(c["keep_pros"]) + len(c["keep_cons"])
                                    + len(c["flip_pros"]) + len(c["flip_cons"])
                                    for c in cards["cards"]),
            "receipt_sha8_VF10_flip": r_flip["receipt_sha8"],
            "current_release_level": rel["current_level"],
        },
        **_honesty(), **_boundary_fields(),
    }


if __name__ == "__main__":
    print(live_regression()["flag"])
