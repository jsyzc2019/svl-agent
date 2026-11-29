# 综述合集索引（专知 2026-11-21 · 回源核实版书库）

> 源帖：微信公众号「专知」《2026必看AI干货!〈大模型/AIGC/GPT-4/Transformer/DL/KG/NLP/CV AI+X〉集合》2026-11-21 21:46。
> 该帖为**导航合集**，正文 = 436 条唯一微信二级链接（204 综述 / 96 博士论文 / 74 论文 / 17 书籍手册 / 15 教程PPT / 13 报告 / 13 资讯榜单 / 4 技术报告），**帖内不含 arXiv 编号**。
> **纪律**：本索引记录的是「出处链接」本身，绝大多数为**微信二次解读（S2/S3）**，原论文 arXiv 一手出处需逐条回源；仅标注 `【已回源】` 的条目核对过原论文。标签≠事实，self-reported 按 KB-RSI07 折 1 档。

## 使用说明
- 每条格式：`标题 — 类型 — [微信出处](url)`；ID = 微信 sn 前 8 位（去重用）。
- `【已回源】` = 已打开微信文章核对原论文一手出处；无标注 = 仅收录帖内链接，原论文未逐一回源。
- 与 `READING_LIBRARY.md`（机构报告/测评书库）、`ARXIV_ID_REGISTRY.md`（arXiv 论文编号纠错表）分工：本书库专收**综述合集导航**这类批量二手出处。

## 主题统计

| 主题 | 条数 |
|---|---:|
| 其他 | 101 |
| 多模态/视觉 | 70 |
| LLM/NLP | 38 |
| 智能体 | 30 |
| 评测/基准 | 27 |
| LLM推理 | 25 |
| AI4Science | 23 |
| 具身/世界模型 | 22 |
| 安全/对齐 | 21 |
| RL/后训练 | 20 |
| 数据 | 15 |
| 训练效率/适配 | 11 |
| 因果推断 | 6 |
| 幻觉/真实性 | 6 |
| RAG/检索 | 6 |
| 图/知识图谱 | 6 |
| 智能体记忆 | 5 |
| RSI/自我改进 | 2 |
| 推荐系统 | 2 |
| **合计** | **436** |

## 与本仓纪律直接相关的高价值条目（已单列）

| 条目 | 类型 | 本仓关联 | 回源状态 |
|---|---|---|---|
| 综述｜迈向能够自我改进的AI：递归自我改进（RSI） | 综述 | 原论文《Towards AI That Improves Itself: A Survey of Recursive Self-Improvement》· OpenReview I3fKQbRUGy · 仓库 github.com/Lee1003-lee/Awesome-RSI-Research（2026-09-17 解读，已回源）；与本仓 §91 rsi_claim_audit_honesty 直接相关 | 已回源 |
| 深度强化学习中的可塑性损失：综述 | 综述 | 与本仓 JANUS stability-plasticity 锚相关（可塑性-稳定性张力）；微信解读 2024-11-09，原论文 arXiv 未逐字回源 | 仅识别 |

## 全量分主题索引

### 其他（101）

- ACL 2026 杰出论文奖 | PALU：在关键前缀上最大化局部熵，让大模型精准“失忆” — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675760&idx=1&sn=fe20f75522bcdcbdffa97e9e000c5f38&scene=21#wechat_redirect)
- 综述 | 生成式物理人工智能：五类模型、系统架构与落地挑战 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675740&idx=2&sn=c711a1070b076e6f1505434f9902fc76&scene=21#wechat_redirect)
- 论文 | Gemini 走进真实科研：从假设生成到实验验证的 Co-Scientist 系统 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675609&idx=1&sn=d05195ee7ae416a5d6eb99078a5ba814&scene=21#wechat_redirect)
- 综述 | 基础模型无监督后训练：方法、边界与未来 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675599&idx=1&sn=5cc6b3c999f37ef897958c27e2cd6754&scene=21#wechat_redirect)
- ICML 2026教程：用KET统一Attention与Diffusion — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675291&idx=1&sn=e9a964aaa6a6c6ebccfc013c7d35e7bf&scene=21#wechat_redirect)
- AI遇见量子信息：一篇综述看懂双向融合路线图 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675263&idx=1&sn=c7926aac3fddcb063b55f3453f874cc1&scene=21#wechat_redirect)
- ICML 2026 Spotlight | WBMM：让大感受野卷积摆脱散乱访存瓶颈 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675263&idx=2&sn=c8d3a772ee777728820197ed27d0b6ca&scene=21#wechat_redirect)
- CVPR2026奖项公布，谷歌D4RT最佳论文获奖，何恺明ResNet、YOLO获时间检验奖！ — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674975&idx=1&sn=251b430d8f505dc9cac46d9265d13b70&scene=21#wechat_redirect)
- 前馈式三维场景建模 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674031&idx=1&sn=d70a170fdb004954148550cd81dbe960&scene=21#wechat_redirect)
- OpenClaw完全指南：从入门到精通｜附629页PDF文件下载 — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673698&idx=2&sn=4c87ab473f5558d03f5baa92104ef8d9&scene=21#wechat_redirect)
- 如何画好论文框架图？北大谷歌发布PaperBanana：面向人工智能学者的学术论文绘图自动化系统 — 技术报告/发布 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673181&idx=1&sn=a08f568c14cc4fd774aebf7df9c3c405&scene=21#wechat_redirect)
- 降解语音：通过输入操控实现鲁棒性语音转换的全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673068&idx=1&sn=c87f1f3eef61dc49c2ee788587e5631b&scene=21#wechat_redirect)
- Vibe Coding 实践：探讨心流、技术债及可持续应用规范 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672618&idx=1&sn=bded03b4c9efd0de880456bab265d20d&scene=21#wechat_redirect)
- 观点动力学：全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672333&idx=1&sn=79b0f001fcef7fdd3621ac0d5ccf9eaf&scene=21#wechat_redirect)
- AI生成代码缺陷综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672317&idx=1&sn=eb8955292b52757c9c8f84200edff2ca&scene=21#wechat_redirect)
- 【NeurIPS2025教程】人类–AI 对齐：基础、方法、实践与挑战 — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672297&idx=2&sn=ae4467e25c3765e1837a7ac601beb661&scene=21#wechat_redirect)
- Deep Research（深度研究）：系统性综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672214&idx=1&sn=9e1bd8274b88adab4492e590b53b17cd&scene=21#wechat_redirect)
- 【斯坦福博士论文】基础模型后训练的新方法 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671800&idx=2&sn=1f2a6f4eb520798a9961fd241ff6f36e&scene=21#wechat_redirect)
- Transformers 出现以来关系抽取任务的系统综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671800&idx=1&sn=27feae14096076052e14ce6b8f1b134c&scene=21#wechat_redirect)
- 组合式零样本学习综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671784&idx=1&sn=5aa85df43edd71c014aec98451f7b7d5&scene=21#wechat_redirect)
- 多媒体顶会ACM Multimedia 2025各大奖项揭晓！格拉斯哥大学等获最佳论文，中科院自动化所等获最佳学生论文 — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671668&idx=1&sn=d914fbc808c5df4ef5fbc35173cc4cfd&scene=21#wechat_redirect)
- 【新书】机器学习系统，2620页pdf — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671620&idx=1&sn=f7a6e7594fa1f8acb3cb25dd983b45b6&scene=21#wechat_redirect)
- 三维与四维世界建模综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670846&idx=1&sn=7c30a6705d7c9528c351b6e855e99e23&scene=21#wechat_redirect)
- 清华朱文武团队图机器学习新进展：首个自动图基础模型 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670590&idx=1&sn=1c7988b665a0598cb2aba0f61f511b06&scene=21#wechat_redirect)
- 【IJCAI2025教程】联邦组合优化与双层优化 — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670569&idx=4&sn=d21d8815d90e6f955c9cef51f7d01432&scene=21#wechat_redirect)
- 必看！百篇“AI+军事” 智能防务报告资料汇编！ — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670412&idx=4&sn=2268382e76e9fabadf57086a83e85ba3&scene=21#wechat_redirect)
- 【斯坦福博士论文】迈向用于序列建模的结构化智能 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670399&idx=2&sn=177eff9b35ae880f5ab7fd3945a7b37c&scene=21#wechat_redirect)
- 【牛津博士论文】无限维空间中的广义变分推断 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670199&idx=2&sn=b3855c668822142b542d4b9919bd70a0&scene=21#wechat_redirect)
- 新书册《几何深度学习的数学基础》 — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670156&idx=2&sn=2242c9c421bf2b759d841dcf75084bed&scene=21#wechat_redirect)
- 【斯坦福博士论文】为人类使用优化 AI 模型 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669930&idx=3&sn=b52cf02964ff63de64e49c368419423b&scene=21#wechat_redirect)
- 【新书】行动，规划与学习，622页pdf — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669906&idx=2&sn=630d3fb06a767679a3505603f81b8de3&scene=21#wechat_redirect)
- 【CMU博士论文】可解释的图与时间序列挖掘：算法与应用 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669818&idx=2&sn=369e80d421ef576fbca9016eb1e14a90&scene=21#wechat_redirect)
- 【阿姆斯特丹博士论文】表示学习中的信息理论 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669645&idx=2&sn=2c4d4288045723eaaf7dd217557a83ab&scene=21#wechat_redirect)
- 《人工智能知识工程指南（1.0）》正式发布，44页pdf — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669593&idx=2&sn=f73edc4d21bc3d12fb43a06b4b1bb913&scene=21#wechat_redirect)
- 【剑桥博士论文】可扩展高斯过程：迭代方法与路径条件的进展 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669438&idx=2&sn=6979f4065418b15eb4e81050bca7bd95&scene=21#wechat_redirect)
- 【斯坦福博士论文】计算受限的持续学习：基础与算法 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668955&idx=2&sn=24210a751c6f568bca7824454953dde2&scene=21#wechat_redirect)
- 水声目标定位与跟踪综述：进展、挑战与展望 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668934&idx=1&sn=5f2e863234dd66e78996f590275076e9&scene=21#wechat_redirect)
- CVPR 2025奖项出炉：牛津&Meta博士生王建元获最佳论文，谢赛宁摘年轻研究者奖 — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668701&idx=2&sn=4f6b0df9499c9cc95b95e48f74fcb103&scene=21#wechat_redirect)
- 面向社会公益的自然语言处理：挑战、机遇与负责任部署综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668327&idx=1&sn=eaa1139b5c82d8709265092aac7f4d72&scene=21#wechat_redirect)
- TinyML 与 LargeML 的融合：面向 6G 及未来的综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668197&idx=1&sn=83354900138ecb84f9a506a6043e4de0&scene=21#wechat_redirect)
- 用于自动驾驶的生成式人工智能：前沿与机遇 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667961&idx=1&sn=9c889c2e5923ce50c564634a129b7bac&scene=21#wechat_redirect)
- 【EPFL博士论文】现代深度学习中的不确定性建模，169页pdf — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667925&idx=2&sn=2dfa9550483f718fc2227be8565c7987&scene=21#wechat_redirect)
- 物理引导的机器学习 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667822&idx=3&sn=ead1644e2357f896f7c6b2d6bbe0e29b&scene=21#wechat_redirect)
- 三维场景生成：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667760&idx=1&sn=d1cb7a6c3d9ebd632eece461e6d5a6b0&scene=21#wechat_redirect)
- ICLR 2025杰出论文奖出炉，中国科大论文、Meta「分割一切2」论文等获奖 — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667298&idx=2&sn=d17bae1e0b448c12a15340a8e5a4db65&scene=21#wechat_redirect)
- 三维物体与场景生成的最新进展：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667104&idx=1&sn=06dd3b57c8ec3c0070b803878b80a717&scene=21#wechat_redirect)
- 如何让你的论文被接收？从(2.5/3/3)被拒到一周(4/4.5/4.5)接受，Max Forbes如何写论文要点讲授 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667015&idx=1&sn=f368731cd6e4c3eeb7bb59fdbb39098c&scene=21#wechat_redirect)
- 电路基础模型综述：面向VLSI电路设计与EDA的基础AI模型 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666886&idx=2&sn=b4e6a579d11b3637232d8fa9f60f7242&scene=21#wechat_redirect)
- 456页pdf！斯坦福《2025 人工智能指数》报告来了：DeepSeek在全文中被提到45次 — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666856&idx=2&sn=e58415beefcb36bd215e631f9f649079&scene=21#wechat_redirect)
- 遥感时空融合深度学习的十年演进：进展、挑战与机遇 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666696&idx=1&sn=9ae37f79ac17847d579750d5dbe0c93c&scene=21#wechat_redirect)
- CVPR2025最新《条件可控生成》论文速读 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666363&idx=1&sn=0d5723f9585e58bdad00e37c20340ba6&scene=21#wechat_redirect)
- 大模型时代的个性化生成：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666022&idx=1&sn=ddb510cf813b4a5ba2df6bdf8ffd1d12&scene=21#wechat_redirect)
- CVPR2025接受论文列表出炉！2878篇都在这了！ — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665991&idx=1&sn=283e017f7dd74ef5bd190d3360df56c4&scene=21#wechat_redirect)
- 现代干扰技术：无人机、量子与人工智能 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665991&idx=2&sn=bec585a33845c0bb408d057e2826ab2f&scene=21#wechat_redirect)
- OpenAI GPT 4.5 报告 （中英文版） — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665703&idx=2&sn=53567667041e39722490ecd95c74e909&scene=21#wechat_redirect)
- 【博士论文】特征学习中的训练与适应理解：从两层网络到基础模型 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665188&idx=2&sn=b1e85ae4d190482ef1f26ffb11302c62&scene=21#wechat_redirect)
- 厦大团队：大模型概念、技术与应用实践（140页PPT读懂大模型） — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665111&idx=2&sn=8f117c92a61ddad43c52c52207f3e07e&scene=21#wechat_redirect)
- 【普林斯顿博士论文】大规模模型的迁移学习与优化理论 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665056&idx=2&sn=f86b6b05b966ad6d33f138fd0a913ed9&scene=21#wechat_redirect)
- 清华大学元宇宙实验室《DeepSeek：从入门到精通》文档，104页ppt — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664685&idx=2&sn=a7a0664ed091d12c845351c8056867bc&scene=21#wechat_redirect)
- 谱聚类与图结构学习的全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664150&idx=1&sn=ae5b82ad2aaefcaea0a6f4bd2237d5f2&scene=21#wechat_redirect)
- 《深度解析Palantir》报告，71页ppt — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663995&idx=2&sn=1ae2a0a195f910c73d9535947cdd8e3d&scene=21#wechat_redirect)
- 【博士论文】深度生成表示学习 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663566&idx=2&sn=f87a8c6e71a63847e40a1143ccaeae42&scene=21#wechat_redirect)
- 【博士论文】理解特征学习中的训练与适应：从两层网络到基础模型 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663430&idx=2&sn=c6c6c1a383a72b0f3406e8732259847b&scene=21#wechat_redirect)
- 【伯克利博士论文】在部分可观察性下的对齐问题 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663399&idx=2&sn=4ac76ee1c494eb98918d9c22db637a20&scene=21#wechat_redirect)
- 2024->2025必看的十大「人工智能领域综述」论文 — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663000&idx=1&sn=dc15d7cb2f0563f3948588d266720e5a&scene=21#wechat_redirect)
- 2023->2024必看的十大「大模型领域综述」论文 — 资讯/榜单 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247642742&idx=1&sn=af38ee40d94ddd055dac49fda2c6bfb8&chksm=fc884f65cbffc6738ff73641ad1aa746a8f9accbf233e4372e9f433c266dfe23ba8b015ad734&scene=21#wechat_redirect)
- 国产大模型DeepSeek-V3一夜火爆全球，《DeepSeek-V3技术报告》，53页pdf — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662817&idx=2&sn=474863650b5d6aa348c5898c1746dadf&scene=21#wechat_redirect)
- 《人工智能发展报告（2024年）》发布，64页pdf — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662023&idx=2&sn=69287eaf6ecb322ec58de7aa203fddbb&scene=21#wechat_redirect)
- NeurIPS 2024最佳论文出炉，北大字节VAR获最佳论文、厦大清华获亚军， — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661719&idx=2&sn=507468c9b18c35e5e52f4b874e3f1368&scene=21#wechat_redirect)
- 工业中的数字孪生：全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661665&idx=1&sn=65f7b18c0bafde8290a6d7ac2588b5fc&scene=21#wechat_redirect)
- 图深度学习在时间序列处理中的应用：预测、重构与分析 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661471&idx=1&sn=ead015a0e564a2551f0facb92c0d4d0b&scene=21#wechat_redirect)
- 如何高效识别新概念？香港理工等最新元素级零样本识别技术系统性综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661371&idx=1&sn=fbf4b8916c4b7d829ac2dfb5afc021a1&scene=21#wechat_redirect)
- 【LoG 2024教程】几何生成模型教程 — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661371&idx=2&sn=a893078eb3b0de2dd62e18721df44929&scene=21#wechat_redirect)
- 【博士论文】提高预训练文本生成音乐模型的可控性和可编辑性 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660916&idx=2&sn=ae82b0145d944ac9203bb0b143f40165&chksm=fc889467cbff1d712beb662606e8fb712018d43ed5a9810954a15983271c77e1e41faea81149&scene=21#wechat_redirect)
- 最高9.0分！这16篇最高分ICLR2025论文必看！从生成模型到MOE等 — 资讯/榜单 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660879&idx=1&sn=a41c63b2beffe3d672b81bf4629e3042&chksm=fc88945ccbff1d4aa40719c0f9ceaabf666b7507b89fe76ddca33bd4e69caf58829eee0d79ae&scene=21#wechat_redirect)
- 《武器目标分配：联合火力自动化中效应器分配问题的求解方法》最新43页报告 — 报告 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660879&idx=3&sn=e29fba69f379cedc98885e41ae133de6&chksm=fc88945ccbff1d4afafc09fcf10dede28507062fc58ae41df27cf2386513fafb44fc049c8181&scene=21#wechat_redirect)
- 【斯坦福博士论文】人类网络与高风险决策的计算方法 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660823&idx=2&sn=acd4321c5c24ad42e41e4e4c5fbaffa7&chksm=fc889404cbff1d12f91bb9a6f2857b3693fd859fac7b0c880153f74890b213f4cfc774ed9003&scene=21#wechat_redirect)
- 美军条令《陆军远征多式联运行动》最新版100页 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660637&idx=3&sn=b375a7a560d424a6ccdafea6611be3cd&chksm=fc88954ecbff1c58bc670abbf1392ad5e58aec1d393e9bb0242da238e159cbc0c83eb9c3eb0b&scene=21#wechat_redirect)
- 【NTU博士论文】将上下文融入开放信息抽取 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660504&idx=2&sn=585aedbeea627954526ef7d1c46e63fb&chksm=fc8892cbcbff1bdd1b30f2e23d60f54960a729d2370b57756051ada51bce5e0197e6d33e8408&scene=21#wechat_redirect)
- 《嵌入式计算系统的高效深度学习基础设施》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660230&idx=1&sn=b506f323c6735488c3b0c907a14d6d9a&chksm=fc8893d5cbff1ac30de68c25850469bceb6d7ee0df4ea6593bd276015699301806324a14bcc1&scene=21#wechat_redirect)
- 《机器学习超参数优化》最新综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660057&idx=1&sn=1bdd386d0d0a662c17d5aa47e8a4750a&chksm=fc88930acbff1a1ccd0bfd970f319b83667ebe25d537c5eb5a45d863d02506ee19ca4d2711d1&scene=21#wechat_redirect)
- 多媒体顶会ACM Multimedia 2024各大奖项揭晓！杭电等获最佳论文，莫纳什大学等获最佳学生论文 — 资讯/榜单 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660019&idx=1&sn=f2b69502f7ebebfe967b3af15eb52127&chksm=fc8890e0cbff19f6d347a57fa56125165517c30c76b575d351d8799d0aaa29ba28159b176a56&scene=21#wechat_redirect)
- 大模型如何用于遥感？最新《用于遥感与地球观测的基础模型》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659788&idx=1&sn=5019378cba2ddf210302b39c8ba2ada9&chksm=fc88901fcbff19090bce4cf5b512b7c9809aede924d48cef168b70425fa9b4f2213ac8609f27&scene=21#wechat_redirect)
- 会话式搜索综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659707&idx=2&sn=213d5be605a021de62528da0bbc62434&chksm=fc8891a8cbff18bede578c41841860266caccda3dba34606aecf027471923ed4a3a8674fbc87&scene=21#wechat_redirect)
- 《深度表格学习综述》 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659460&idx=1&sn=c9d54721665b82e77639c691248ffd2d&chksm=fc888ed7cbff07c1aa043418bd9cfa2819efb37affb327b19940717b8262a36d4713fb40f227&scene=21#wechat_redirect)
- 35篇 NeurIPS 2024 | 自动化所新作速览 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659460&idx=3&sn=0dc52d8e23d0544e20cd686d73a6e770&chksm=fc888ed7cbff07c15251c29431dc4cd1a75d871fb1d49537b4a9aaf999c8e5f8c44ad62ce680&scene=21#wechat_redirect)
- 【博士论文】随机逼近在黎曼流形和度量空间上的应用，257页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659316&idx=2&sn=9886f5511698f2637efb179bc641801d&chksm=fc888e27cbff07314d2e6a6244cf1384b212fbb45cecec0ef3f9f0dd6ae149087594e447dfb6&scene=21#wechat_redirect)
- 工业大模型：体系架构、关键技术与典型应用 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659280&idx=2&sn=8625d9d5cec45d29e9e6f9b599ed417f&chksm=fc888e03cbff07159538099d74cd7be67c4002eb9606dc6e536e9412a4d2324303dcf340a6e7&scene=21#wechat_redirect)
- 【普林斯顿博士论文】将负责任的机器学习落地：从平等走向公平 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658982&idx=2&sn=b9f072e7d5a9ded643b86b1c340cb121&chksm=fc888cf5cbff05e3ac2584d247ef22dc05ff0644bc57bb773e73816e2c6a892b3afe9ac77874&scene=21#wechat_redirect)
- 几何关系嵌入 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658855&idx=1&sn=789fae59516a3773ed917171f624e078&chksm=fc888c74cbff0562cd5897733301f9616657f64b3748eadd332bde1747bca842acf0d4de9763&scene=21#wechat_redirect)
- 【普林斯顿博士论文】深度学习优化的隐性偏差：数学考察，391页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658789&idx=2&sn=50f44926b98cf8b3c3a69fe4698c1253&chksm=fc888c36cbff05200e7aa74df10c336abf9a70b88295954b8794b1bfb0fe1ce2bc28682097fa&scene=21#wechat_redirect)
- 《无人机战略意义：远程战争概念》263页论文 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658375&idx=3&sn=886d4d1ba8738839d1fce24b4cf2db96&chksm=fc888a94cbff03826fba5311541dd37a76a8cfd366def12e66b6a157bc4b8bfd5e96d3fb1cd5&scene=21#wechat_redirect)
- 【斯坦福博士论文】超越最大似然估计：分布感知的机器学习 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658168&idx=2&sn=3fcd2a9e587716d4621a57e5a278d9ca&chksm=fc888babcbff02bd98f2f4695f2d7dc22b3767bcecc2b5a5bace14086bcde6c50bc1709b8e9f&scene=21#wechat_redirect)
- 《无源雷达入门》234页书籍 — 书籍/手册 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657956&idx=3&sn=04f8be59f45ac269e8e2535225931e62&chksm=fc8888f7cbff01e1df84ffa2a2ec8a943e79fbdccbff0a4b36277914f599e2c7e4d6b77a23c7&scene=21#wechat_redirect)
- 《技术复杂时代的核决策和风险缓解手册》200页 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657642&idx=3&sn=f3137c80219cf40bcf27584df63fae8b&chksm=fc8889b9cbff00af3786fb2431cdfd9c7d90517e1ad82394c3de49e5f27d91d8a4d32b6e384f&scene=21#wechat_redirect)
- 大模型新课来了！宾夕法尼亚大学最新《大模型》课程 — 教程/PPT — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657569&idx=2&sn=cb7e40bc0ab3032d5e0bbaac957cf53b&chksm=fc888972cbff0064681178661dd8c1dcfdf61c9f0b0a92a8423c542ba45479c36221672bf1ad&scene=21#wechat_redirect)
- 西电焦李成团队最新综述 | AI遇见物理学：综合调查，400+篇参考文献，85页pdf — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657454&idx=2&sn=781c79fef6c0695e433a1a009d83f1be&chksm=fc8886fdcbff0feb6845d378d52bc1728ff70309ae1fd3eb5b8166198282d8e84ecc68ca8fb2&scene=21#wechat_redirect)
- 【斯坦福博士论文】超越最大似然估计：分布感知机器学习 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657342&idx=2&sn=8d27d5ab0596fbe19aee5fdb3e925979&chksm=fc88866dcbff0f7b639b0b285818e8d0838c978e6a93b5c5f25bc51f367e08eb3d889b94a88d&scene=21#wechat_redirect)
- 物理如何用于生成式模型？MIT博士论文《物理启发的生成式模型》 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657276&idx=1&sn=bcaa84e03a18f085c009784a2d01ee39&chksm=fc88862fcbff0f390e05ce371323092331573d435e106ff10b1694b76310c48cf9e7c7db7f39&scene=21#wechat_redirect)
- 复旦等最新《静态与动态情感的面部表情识别》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247656929&idx=1&sn=77480f33b40c68dc8cfcd39ad07dd54e&chksm=fc8884f2cbff0de4dc6f66377444acd612e3c8a4309f05a7c2ba8db00c2535d2ae89ca7bd071&scene=21#wechat_redirect)
- 脑启发的人工智能：全面综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247656861&idx=3&sn=cb288046b2361212d4947f601d2b5a9d&chksm=fc88848ecbff0d985ecdd58084cc40853eecefbaa228177eef2b24ae00b7c860bf5cbc0e6cbf&scene=21#wechat_redirect)

### 多模态/视觉（70）

- 综述｜从模型到系统：高效多模态学习的全栈路线图 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675750&idx=1&sn=2110a905118a34cdd4fe60abd0daed79&scene=21#wechat_redirect)
- 综述 | 智能体式视觉生成：从生成模型到智能体控制 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675711&idx=1&sn=cea587830cb65b1b6c2a3ad59762b5f8&scene=21#wechat_redirect)
- 综述 | 多模态智能体框架基础与前沿 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675585&idx=1&sn=0b2f5052db3c23f4c70448233b1a2db4&scene=21#wechat_redirect)
- 综述｜学习式3D表征最新进展与趋势 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674975&idx=2&sn=11131693a896486db333d72c40f54d9d&scene=21#wechat_redirect)
- 【ICML2026】大型视觉语言模型在注意力中迷失 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674337&idx=2&sn=11656257db5fa187e5ae037209b9b5f1&scene=21#wechat_redirect)
- 音视频大数据基础模型全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674285&idx=1&sn=4bda7d9a42cd1304930d3f682aecd93e&scene=21#wechat_redirect)
- 无人机视觉语言导航：研究进展、挑战与技术路线图 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674020&idx=1&sn=d81419802a475673342202060944f235&scene=21#wechat_redirect)
- 内省扩散语言模型 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674000&idx=1&sn=e41f076926492c435e26e4421ff469a1&scene=21#wechat_redirect)
- 基于深度学习的草图 3D 建模研究综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673572&idx=1&sn=a18e41c83210c622648ea0cfb597681e&scene=21#wechat_redirect)
- 自动驾驶领域中基于深度学习的激光雷达超分辨率技术综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673340&idx=1&sn=33b93796f22bdb820037436a179c544d&scene=21#wechat_redirect)
- 视觉语义通信综述：分类体系、体系架构、关键赋能技术及应用现状 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673142&idx=2&sn=8656413acfe391638876c9ba1d5e1e35&scene=21#wechat_redirect)
- 【CMU博士论文】迈向数据高效的多模态学习 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672917&idx=2&sn=217c4fa08609e900f54a04da7bd93911&scene=21#wechat_redirect)
- 视觉-语言-动作模型解析：从模块构成到里程碑与挑战 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672430&idx=1&sn=b50ac5847724e109b12486d7e58cbf35&scene=21#wechat_redirect)
- 多模态大语言模型下游调优中“保持自我”的重要性 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672405&idx=1&sn=bbc15ab7d8b289e7dfa17191e11ae47a&scene=21#wechat_redirect)
- 用于三维医学影像理解的综合语言–图像预训练 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671732&idx=1&sn=e6fa5678f2bc08f65bb89e730e27814a&scene=21#wechat_redirect)
- 大规模视觉模型中的基于提示的适应：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671579&idx=1&sn=56947823512d65049532b2f36fa18b01&scene=21#wechat_redirect)
- 大规模视觉模型中的提示式适配：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671407&idx=1&sn=2479ae37835119fb0ce0b39cd4fedca0&scene=21#wechat_redirect)
- Video-LMM后训练：多模态大模型的视频推理深度解析 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671253&idx=1&sn=161b15924f747f1773605f302c535ff3&scene=21#wechat_redirect)
- 【Hugging Face】开源视频生成模型的发展现状，31页ppt — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670569&idx=3&sn=605e9b4f1593894c4653745f16704a70&scene=21#wechat_redirect)
- 面向视觉语言模型的持续学习：遗忘之外的综述与分类体系 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670156&idx=1&sn=b15c2055bd306c52cbd456569a55d3d9&scene=21#wechat_redirect)
- 用于语言生成的离散扩散模型 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669438&idx=4&sn=6e7c449b9ee3a8823145318282299175&scene=21#wechat_redirect)
- 视频场景解析综述：进展、挑战与前景 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668914&idx=1&sn=ba35fd54d2748f103ff7d8f459baf9e3&scene=21#wechat_redirect)
- 多模态大型语言模型：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668718&idx=1&sn=95bb69047444c3f3df8391a8942cd0e3&scene=21#wechat_redirect)
- CVPR2025开会了！《视觉基础模型》最新进展教程 — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668701&idx=1&sn=c4a0035c75342831d89e2102740cb6dc&scene=21#wechat_redirect)
- 深度学习图像匹配：综述与展望 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668512&idx=1&sn=8a52ded30e5e9b9bceacac6e864b337d&scene=21#wechat_redirect)
- 深度学习视频超分辨率综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668488&idx=1&sn=6b79152177bdfd39ce1536a8cbb37a65&scene=21#wechat_redirect)
- 遥感图像超分辨率技术进展：综合综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668358&idx=1&sn=40119b9fe181e98fdaf4f8826aa60a35&scene=21#wechat_redirect)
- 视觉语言建模遇见遥感：模型、数据集与前景展望 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668095&idx=1&sn=d3a7d13a2492c3de6c757bb2fea0a38e&scene=21#wechat_redirect)
- 【EPFL博士论文】在多模态基础模型中扩展模态能力，附185页slides — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667900&idx=2&sn=bf64d911271dc02700043b123e1bad40&scene=21#wechat_redirect)
- 文本生成与编辑图像：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667727&idx=2&sn=2e05b2878c751c51f4f82ae3fe514f7e&scene=21#wechat_redirect)
- 交互式生成视频综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667617&idx=1&sn=23e1cd34982261660e2b4accd5684fbf&scene=21#wechat_redirect)
- 强化多模态大语言模型：基于强化学习的推理综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667590&idx=1&sn=fdcdf0f9c289212c328c72b79810f68f&scene=21#wechat_redirect)
- 遥感中的视觉Mamba：技术、应用与前景的综合综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667553&idx=1&sn=befd8b14f0d97b4520c5bfaa1afba030&scene=21#wechat_redirect)
- 《高效推理的大模型研究综述：语言、多模态与前沿探索》 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666574&idx=1&sn=5333afd34723efab91aeeb88bb41368e&scene=21#wechat_redirect)
- CVPR2025最新《扩散模型》论文速读 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666185&idx=1&sn=030aa663a6a572d3bdf2528cddac5eaf&scene=21#wechat_redirect)
- 模拟真实世界：多模态生成模型的统一综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665948&idx=1&sn=a4c54e5cd47ce516209af4f656bd7481&scene=21#wechat_redirect)
- 【AAAI2025教程】面向科学发现的多模态基础模型：在化学、材料和生物学中的应用，176页ppt — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665912&idx=2&sn=32d1dd6b2f90ea7f519274838e21e6d4&scene=21#wechat_redirect)
- 【博士论文】结合图像与文本以提升医学图像理解 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665703&idx=3&sn=e97a21817f811474111c3687ded39861&scene=21#wechat_redirect)
- 多模态基础模型的机制可解释性综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665651&idx=1&sn=5ac8db12d2857eab112856e8a6c750c0&scene=21#wechat_redirect)
- 多模态推荐系统综述：近期进展与未来方向 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665606&idx=1&sn=5c8ceee2ccbb8f71800abf6da90a5c45&scene=21#wechat_redirect)
- 27页综述，354篇参考文献！最详尽的视觉定位综述来了 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665278&idx=1&sn=73ea1afc1769d198a4800b3105abb63e&scene=21#wechat_redirect)
- 3D点云基础模型：综述与展望 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664436&idx=1&sn=8f0d6c9a8623dbe2727cf997f5d3fd05&scene=21#wechat_redirect)
- 《多模态适应与泛化》进展综述：从传统方法到基础模型 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664396&idx=1&sn=28248892c23ec4bc0a81023097aa9086&scene=21#wechat_redirect)
- 【CUHK博士论文】构建高效且可扩展的视频理解AI模型 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664150&idx=2&sn=41ba0e3da6cb1d11f55bd794cdd76947&scene=21#wechat_redirect)
- 【HKUST博士论文】增强扩散采样与通过架构研究解读自监督学习 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663793&idx=2&sn=1c6d727dcf19c0a8ccd54a3e0bf85b82&scene=21#wechat_redirect)
- 【博士论文】开放集识别及其在计算机视觉中的应用 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663719&idx=2&sn=75d04c2acf92fccd3fc0b14d8da21eda&scene=21#wechat_redirect)
- 大规模视觉-语言模型的对齐与失齐：从可解释性的视角进行的综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663186&idx=1&sn=fcf02026df32e552ae1b39af901cf830&scene=21#wechat_redirect)
- 多模态可解释人工智能综述：过去、现在与未来 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662424&idx=1&sn=df96c454b86e92ee5cdb300dacc9d4b7&scene=21#wechat_redirect)
- 生成式人工智能的扩散模型概述 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661895&idx=1&sn=0901f77697dc467e74eb347bf97beed6&scene=21#wechat_redirect)
- 《遥感时序视觉语言模型》全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661719&idx=1&sn=5c748bc0bccbf52fa360d149086f2495&scene=21#wechat_redirect)
- 【ETHZ博士论文】超越像素深度：通过深度学习增强超分辨率技术，198页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660957&idx=2&sn=2fc93237f39e6e5618206612cb54caf7&chksm=fc88948ecbff1d98c7756ded39ab3d0ac44fe55e0f50d12586ee6a922a521d521a0c97f0be85&scene=21#wechat_redirect)
- 如何构建o1模型推理能力？清华北大等提出LLaVA-o1: 让视觉语言模型逐步推理 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660879&idx=2&sn=dc6b3cf203f6bc8ba672e13558bb5069&chksm=fc88945ccbff1d4aea49e5d5521620d4f798a64d4517cdc855eca18a2ab3cc27ccd06abc08b2&scene=21#wechat_redirect)
- 视觉自回归模型综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660637&idx=2&sn=b042fe844aa1b7086b8d56beb6ebc968&chksm=fc88954ecbff1c58fdf632a48126e74a0e04bd1d720601407fc457d7f11c51da0a8740c17348&scene=21#wechat_redirect)
- 从词向量到多模态嵌入：大型语言模型的技术、应用及未来方向 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660504&idx=1&sn=6df8302cc8f9d6644064330f84dc0c1d&chksm=fc8892cbcbff1bddff2fbc3e5f078c8d27516909fc848df82d63f810f3c39d51c350ca613ec7&scene=21#wechat_redirect)
- 【博士论文】基于车载3D LiDAR的几何与语义场景理解深度学习研究 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660332&idx=2&sn=1b8498b1512d2e264cb8b2eeb835c70e&chksm=fc88923fcbff1b296292b5e34d1e3b5c528e48d9e7cee569780d6801fee6f0b712da92186805&scene=21#wechat_redirect)
- 【阿姆斯特丹博士论文】在视觉挑战条件下的多模态学习 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660230&idx=2&sn=c10ade45bfb5b05da878944086890000&chksm=fc8893d5cbff1ac34afe904d9753d4fe13c6cc84ee4cc0bd79f79a41cb4d375742558bfe56eb&scene=21#wechat_redirect)
- 三维视觉中的扩散模型：综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659035&idx=1&sn=39e838c89a405ad1100e41bd13022ffe&chksm=fc888f08cbff061e1833f38c3b6ff3ff1440fcf652c10c4abb732ac9fc97c951a73886563b46&scene=21#wechat_redirect)
- 【NeurIPS 2024 Oral】用于多条件分子生成的图扩散Transformer — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658855&idx=2&sn=788035dca0ff73b873ddd30338840989&chksm=fc888c74cbff0562213833a23b9eb1f2c2899208d3a3e8bf764752faf374a667767caa467911&scene=21#wechat_redirect)
- Mamba 架构在医学图像分析中的全面综述：分类、分割、重建及其他应用 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658789&idx=1&sn=3aa2e4ec2cd58b9e98a87b3d9063a762&chksm=fc888c36cbff05208924f6d8283ae2abec304ce14625d18cfe6ceb57c232d02e99a1c700be45&scene=21#wechat_redirect)
- 《基于扩散模型的条件图像生成》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658627&idx=1&sn=e7a200fb9080846c0d07736022e30895&chksm=fc888d90cbff04866cbaaff37b00eb6f5f22528c2da3692de03b7a09d9d9060bdec7f9b9a03d&scene=21#wechat_redirect)
- 《扩散模型智能交通系统》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658431&idx=1&sn=e302bb12e8f55226be95599a5b127640&chksm=fc888aaccbff03ba35cb997fbbd5acd7a7e8c403d1ad323ecaf3a7be173ae0007b2b810b1a5b&scene=21#wechat_redirect)
- 【博士论文】可控图像与视频合成，201页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657956&idx=2&sn=87e75f0e2e67affc9e3eecddb872b0fc&chksm=fc8888f7cbff01e13ca1efed8228f78dab1395269af489b6bb7d31585622471eef5b9621d38b&scene=21#wechat_redirect)
- 《多模态情感计算》最新趋势：来自自然语言处理视角的综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657878&idx=1&sn=6b542d8cf95b5100ba9d888142bcd7d0&chksm=fc888885cbff0193d1b123f8e38a45a9ba7e17016c9be15500389523a3118342f136ff9a7246&scene=21#wechat_redirect)
- 如何处理模态缺失？首篇《缺失模态的深度多模态学习》全面综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657735&idx=1&sn=0ebbeb224ef2dccb14b1c8ecef71ec6f&chksm=fc888814cbff0102d888e5e0e40496c86080e15b0047ffa3da057e23763c3f8382c049f24eb7&scene=21#wechat_redirect)
- 迁移学习在计算机视觉问题中的应用：当前进展、局限性与机会综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657735&idx=2&sn=b7d3b98d8e5fbfb4c51e0891d41f5d8f&chksm=fc888814cbff010277a58e8247d3cdaafef1f7861948f9795757e95ba5c9006cdd5dc691790f&scene=21#wechat_redirect)
- 如何统一视觉理解与生成？清华MIT等《VILA-U：一个融合视觉理解与生成的统一基础模型》 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657454&idx=1&sn=4c584420900a0ba57c21778edc7b5d0d&chksm=fc8886fdcbff0feb17d5548d51da2093d713427878b0f28670514fb7019508ac9d2177d89026&scene=21#wechat_redirect)
- 《多模态持续预训练实用指南》，52页pdf — 书籍/手册 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657109&idx=1&sn=3c94198f980c7762d402d4e54f375dfc&chksm=fc888786cbff0e9031c98b379740884879b3f94fc87df2653c1047b856c3bafdf14966b928eb&scene=21#wechat_redirect)
- 【ETHZ博士论文】真实世界约束下的2D和3D生成模型 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657062&idx=2&sn=1759929f95f40ec38e2be7f981c9e6c4&chksm=fc888775cbff0e63c926510de65891aca0d4e22561931b15ce70224d16511fc53a39955daaef&scene=21#wechat_redirect)
- 《视觉Transformers自监督学习机制综述》 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657062&idx=3&sn=2f2744ed418efbc0cc04596bd688425f&chksm=fc888775cbff0e635cbb4418c32dabf29a9a1f939da2188149c84465477173eeef54e188984b&scene=21#wechat_redirect)
- 如何构建高效多模态大模型？伯克利博士论文《高效且可扩展的大规模多模态模型》 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247656861&idx=2&sn=4c21a7e3557dfd369c4332ef294b7797&chksm=fc88848ecbff0d9894570269f0d3c5a9fdcbf806610fcde2d48fd0706704a961eb87edbb923e&scene=21#wechat_redirect)

### LLM/NLP（38）

- 大语言模型时代下的模型合并：方法、应用与未来方向 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673668&idx=1&sn=f7e20bccf457b5c942ad7d2dd0b254d4&scene=21#wechat_redirect)
- 大语言模型辅助的无人机作业与通信：多维度综述与指南 — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673436&idx=1&sn=8d06126eb3e6f4eda592d83ea8753caf&scene=21#wechat_redirect)
- 定位、引导与改进：大语言模型中具实践意义的机械解释性综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672995&idx=1&sn=a6854bbf25c2d376956f2f5f34986392&scene=21#wechat_redirect)
- 跨越黑盒：大语言模型的理论与机制 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672791&idx=1&sn=bcab426bbab272f408452bcd602a1ece&scene=21#wechat_redirect)
- 大型语言模型赋能科研创意生成：创造力导向的研究综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671892&idx=1&sn=9df293983afcc2ddd34df5fb75748c1a&scene=21#wechat_redirect)
- 大型语言模型遇上文本属性图：一种融合框架与应用的综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671591&idx=1&sn=7ac3df8b6280ed3aa62164d3aa6dc85a&scene=21#wechat_redirect)
- 领域特定文本分类中的预训练语言模型新进展：系统综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671547&idx=2&sn=2c1cbb1d6daa98db39183eb0c2100840&scene=21#wechat_redirect)
- 大语言模型遇见法律人工智能：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670888&idx=1&sn=d9e0d8827d7f42af8cba89d490e0a860&scene=21#wechat_redirect)
- 面向无人机应用的 Transformer 与大语言模型最新进展 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670870&idx=1&sn=61851cedf9ede68010ec2d6037e15ef6&scene=21#wechat_redirect)
- 专门化大型语言模型综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670522&idx=1&sn=9fa93007b0485b907fd104dbd4cefbd5&scene=21#wechat_redirect)
- 2025必看AI干货!《大模型/AIGC/GPT-4/Transformer/DL/KG/NLP/CV AI+X》集合 — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670412&idx=5&sn=642ebcddf83303d0a8eb214b695b14bb&scene=21#wechat_redirect)
- 【伯克利博士论文】基于代码结构感知方法推进代码生成大型语言模型的发展 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669771&idx=2&sn=edccd081b72308054295657a9ef473ac&scene=21#wechat_redirect)
- 什么是上下文工程？中科院计算所等《大语言模型的上下文工程》综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669645&idx=1&sn=523a7d986167558132fc6b7e7a7ad9ed&scene=21#wechat_redirect)
- 如何对齐？北大最新271页ICML2025教程《语言模型的对齐方法：一种机器学习视角》 — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669593&idx=1&sn=3bcc3b23344fe25f78169e2c2f4ff864&scene=21#wechat_redirect)
- 【ETZH博士论文】语言模型编程 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668718&idx=2&sn=46db5435723d55d693e627ccc8fcc54a&scene=21#wechat_redirect)
- 投大模型岗？50道大型语言模型（LLM）面试问题汇总 — 资讯/榜单 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668539&idx=1&sn=31df360cc2493a9907204e98ec39e9c5&scene=21#wechat_redirect)
- PlanGenLLMs：大型语言模型规划能力的最新综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668017&idx=2&sn=622fc58145b877a74b2d6fadde49c883&scene=21#wechat_redirect)
- 大语言模型与小语言模型协同机制综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667925&idx=1&sn=ee9a35126535e99e300a43ef852b0bd6&scene=21#wechat_redirect)
- 结合知识增强的大型语言模型复杂问题求解综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667700&idx=3&sn=e0be16b19aa49c42ae5755610de235b6&scene=21#wechat_redirect)
- 大语言模型时代的城市计算 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666751&idx=1&sn=b94bbe20307313691d7733a2998b206a&scene=21#wechat_redirect)
- 面向交通与运输研究的大语言模型：方法论、前沿进展与未来机遇 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666609&idx=1&sn=fb2fc40b70deb8578af9f0d4f3829374&scene=21#wechat_redirect)
- 什么是后训练？大语言模型训练后优化方法综述，87页pdf — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666045&idx=1&sn=bec6c341226dc1f46b590ae0fd49fbcf&scene=21#wechat_redirect)
- 如何将领域知识注入大模型？最新《将领域特定知识注入大语言模型》综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665454&idx=1&sn=528a4121ce0ade8dd062da55caff8855&scene=21#wechat_redirect)
- 大规模语言模型在自动规划中的应用综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665360&idx=2&sn=0f481eaea81d0bac12c6c82fed7c9caf&scene=21#wechat_redirect)
- 【伯克利博士论文】语言模型的脆弱性 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665278&idx=2&sn=6206e2e19af7e29c1b95f3cd17564b97&scene=21#wechat_redirect)
- 个性化大型语言模型综述：进展与未来方向 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665188&idx=1&sn=c1db17f0a40f106f361701c337278fbb&scene=21#wechat_redirect)
- 【博士论文】朝向大规模语言模型的原则性训练与服务 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664861&idx=2&sn=4217bdaee250bca961eefff6b0a23a4d&scene=21#wechat_redirect)
- 231页pdf大模型新书！《大型语言模型基础》东北大学NLP实验室出品 — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663823&idx=1&sn=20de393f4d6c2f181cad99331dbf16bb&scene=21#wechat_redirect)
- 174页！《大语言模型》最新综述：能力与局限性分析 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663477&idx=1&sn=268f296a5ac4ce944c166230992a19b1&scene=21#wechat_redirect)
- 迈向可控语音合成：大语言模型时代的综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662110&idx=1&sn=f6552af3b42797568268857b420ef65a&scene=21#wechat_redirect)
- 《多语言大型语言模型：系统综述》 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660957&idx=1&sn=a9c94235e84bbb0aa8b51b22bfb673f1&chksm=fc88948ecbff1d980e806a291e4147755cc30089efcea44e56630a87b638e9ba74a69faf91c9&scene=21#wechat_redirect)
- 重新思考不确定性：大语言模型时代的关键综述与分析 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660916&idx=1&sn=879cafa823078d879c8d77428a20c49f&chksm=fc889467cbff1d715dfd0e4ef990da9d799b9fc7160c321a2deb1364824248373d9c4783f95e&scene=21#wechat_redirect)
- 【牛津大学博士论文】用于本体工程的语言模型 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659742&idx=2&sn=50a17f942c240ab428cd8612402b5c0c&chksm=fc8891cdcbff18db09f8f2d1ca8b2fe17609df27afde2bddba1f6e2a9f361bda6001bcdd8864&scene=21#wechat_redirect)
- 《语音大语言模型》最新进展综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658982&idx=1&sn=45523ff651e296a95c51d15de7f97804&chksm=fc888cf5cbff05e39a05fc768de4b9ffb8022760f46221b784335c95e9e9fc6f8775957acd89&scene=21#wechat_redirect)
- 《大型语言模型情感认知》最新进展 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658735&idx=1&sn=ec2699d821e47d788af37ffe9e3662f5&chksm=fc888dfccbff04ea7467de2b2cc27cd28209e9e02220e92bd737309aee84f35a19cd8167440c&scene=21#wechat_redirect)
- 小模型还有用么？帝国理工等《LLM 时代小模型的作用》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657642&idx=2&sn=4da8c427fa3cb49b7698d65125ca88f7&chksm=fc8889b9cbff00affa06d5d30d027441735211efdd435df3a6dbdf18dae4200916e7aaf45e20&scene=21#wechat_redirect)
- 如何深入理解偏好学习？北大等《迈向大语言模型偏好学习的统一视角》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657342&idx=1&sn=f59f3be0377c4795195925961941fe1d&chksm=fc88866dcbff0f7b003b2c1aa8c5007c20bf31f88a5658e68a1c1dc323de5b416a4c225260b1&scene=21#wechat_redirect)
- 【伯克利博士论文】《通过高效和自动化系统赋能大型语言模型》，154页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657109&idx=2&sn=9bf72990a1cf83413e9ec7953987d33e&chksm=fc888786cbff0e90851715066b1f8d47b99f71e772371441df4f776493a57c46c767e2140a2a&scene=21#wechat_redirect)

### 智能体（30）

- 博士论文 | AI for Science：从科学神经建模到语言模型智能体 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675629&idx=1&sn=eac6c11b06aff5a46c8a73b6a36dca3f&scene=21#wechat_redirect)
- 【ICML2026】MASPO：面向基于大语言模型的多智能体系统的联合提示词优化 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674327&idx=1&sn=328da17fe11db39a626f2796013d40fd&scene=21#wechat_redirect)
- GLM-5：从“氛围编程”（Vibe Coding）迈向智能体化工程（Agentic Engineering） — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673340&idx=2&sn=5fb389b7432daa21a768d923ada9c12c&scene=21#wechat_redirect)
- 【CMU博士论文】面向多智能体世界的机器学习 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673024&idx=2&sn=3f27faa8d77e719a56ae8e7eceff4674&scene=21#wechat_redirect)
- 法律领域中的大语言模型智能体：分类体系、应用场景与挑战 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672861&idx=1&sn=6f9aa321ddd285d39f1d31f9e039e163&scene=21#wechat_redirect)
- 智能体工程的发展现状 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672749&idx=2&sn=d52ffb692fa88f2af57959d991b31932&scene=21#wechat_redirect)
- 《Hello-Agents》项目正式发布，一起从零学习智能体！ — 技术报告/发布 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672715&idx=3&sn=90babeadb7e79e0e7322765d5ff25389&scene=21#wechat_redirect)
- 智能体 EDA 的曙光：自主数字芯片设计综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672703&idx=1&sn=753442695153449e11c62daf3d89381f&scene=21#wechat_redirect)
- 智能体工程（Agent Engineering） — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672688&idx=1&sn=e1eb931d50ae3ab0ed2ed13869694295&scene=21#wechat_redirect)
- 迈向智能体系统规模化的科学 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672379&idx=1&sn=157a0bcf1b582f45abdb0aff900d1737&scene=21#wechat_redirect)
- 【博士论文】面向开放式世界的鲁棒智能体 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672352&idx=2&sn=6dfac2737b2bc8a5e55433a6be50a5cf&scene=21#wechat_redirect)
- 迈向边缘通用智能：面向移动智能体 AI 的知识蒸馏 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672161&idx=1&sn=80239769a40ceb521c85fc4a9782a212&scene=21#wechat_redirect)
- 在从交互中学习时代面向大语言模型智能体的可扩展环境：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671935&idx=1&sn=036c49f2d87235bd4c09bcc7ae49b067&scene=21#wechat_redirect)
- 数据智能体综述：新兴范式还是被高估的炒作？ — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671604&idx=1&sn=36ef548d555160fa2defbabe38a5b044&scene=21#wechat_redirect)
- 【新书】AI智能体与应用：基于 LangChain、LangGraph 与 MCP — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670846&idx=2&sn=67cb245b16fad212690ee42c06c10fd9&scene=21#wechat_redirect)
- 从语言到行动：大语言模型作为自主智能体与工具使用者的综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670668&idx=1&sn=3d908b014e4fbab44836002fe2d1711f&scene=21#wechat_redirect)
- 从面向科学的人工智能到智能体科学：自主科学发现综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670399&idx=1&sn=4401f453bbd031d7a10c535c7c8ccf16&scene=21#wechat_redirect)
- AI智能体基础设施 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669489&idx=1&sn=aea5e1af21e708cc4b8c02594a57c84c&scene=21#wechat_redirect)
- 智能体引领未来：多智能体推荐系统的定义、视角与开放挑战 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669303&idx=1&sn=6f8f261e1e208af54d1fa73019023eff&scene=21#wechat_redirect)
- 图结构遇上智能体：分类方法、研究进展与未来机遇 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668986&idx=1&sn=e4386c41c13d6cd6863ae852e4aa27b1&scene=21#wechat_redirect)
- 《基于MCP的软件设计模式视角下的大型语言模型智能体通信研究综述》 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668588&idx=1&sn=49c1053530cd6415d0d1ec2c8492239a&scene=21#wechat_redirect)
- AI智能体与代理式AI：概念分类、应用与挑战 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667989&idx=1&sn=7c91e160aa979e0c7c33c7197b265d9d&scene=21#wechat_redirect)
- 【EPFL博士论文】大型语言模型时代的协作式智能体 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667961&idx=2&sn=827aec60f0125703e687302aa5f38300&scene=21#wechat_redirect)
- AI行业专题报告：工具生态逐步完善，通用Agent曙光已现 — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666531&idx=3&sn=143ae3a8a7efb693d39a683b6498cac2&scene=21#wechat_redirect)
- 多智能体协同决策研究全景透视：应用场景、研究方法、挑战与未来展望 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666329&idx=2&sn=efb27bb6f6cf781c465356e34add0697&scene=21#wechat_redirect)
- 多智能体协作机制：大语言模型综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665832&idx=1&sn=3d453be321ef8f4009abe0fee4392154&scene=21#wechat_redirect)
- 大规模语言模型智能体的终身学习：发展路线图 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663719&idx=1&sn=ce50f861c72197fedbb407a4b70d65f2&scene=21#wechat_redirect)
- 【AMD&霍普金斯】智能体实验室：将大语言模型（LLM）智能体作为研究助理 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663566&idx=1&sn=44dcdbb63f020a20fb7eb5a96397291c&scene=21#wechat_redirect)
- 【NUS博士论文】面向交互的多智能体行为预测，156页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660788&idx=2&sn=257b67072d3a2686b85e8d038f35aa78&chksm=fc8895e7cbff1cf10db422b85cc7afb759f1258ee8b4838bc9cf442398fd72597ae5b525d3f6&scene=21#wechat_redirect)
- 基于大型语言模型的软件工程智能体综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657276&idx=2&sn=80f23af1c9c79c4d1440d2a656688b04&chksm=fc88862fcbff0f39a1a4f42907183acce4d9896f6c8066c828252f8a641263cad78332a761e5&scene=21#wechat_redirect)

### 评测/基准（27）

- 综述 | 机器人策略验证器：为什么没有免费的检查器 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675677&idx=1&sn=9ba8d38237c61ff489a43a5832aeabbf&scene=21#wechat_redirect)
- 综述：多模态遗忘方法、数据集与基准 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675291&idx=2&sn=8bb4aa413cc4c50b9313266dbd15edd0&scene=21#wechat_redirect)
- 【CMU博士论文】可靠轨迹预测的分层基石：数据、评估与方法 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673449&idx=2&sn=7561e4a8858aeaeb7c7bd0bd419a9512&scene=21#wechat_redirect)
- 【博士论文】可解释机器学习：基于优化的解释与以人为中心的评估 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673407&idx=1&sn=eadd58b6891b73807bb8a48f03f1d245&scene=21#wechat_redirect)
- LoRA 变体的统一研究：分类体系、文献综述、开源代码库与实证评估 — 技术报告/发布 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673142&idx=1&sn=e0a7336ec9d4d1652d330b4bc224f960&scene=21#wechat_redirect)
- 赋能真实世界：基于大语言模型的产业智能体技术、实践与评测综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671561&idx=1&sn=29f4fe56ba27876c2650e4c6bbe2f301&scene=21#wechat_redirect)
- 基于强化学习的智能体化搜索全面综述：基础、角色、优化、评估与应用 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671515&idx=1&sn=71a5779ba77647faed213f58d024ad6a&scene=21#wechat_redirect)
- 【IJCAI2025教程】深度图异常检测，144页PPT — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670668&idx=2&sn=64204fdd977d3ca36922d0cb8bce7dfa&scene=21#wechat_redirect)
- 【IJCAI2025教程】评估基于LLM的智能体：基础、最佳实践与开放挑战，226页ppt — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670569&idx=1&sn=f45c8c56cb7e82a350bd24fefd3c846e&scene=21#wechat_redirect)
- 用于自动驾驶系统测试的生成式人工智能：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670522&idx=2&sn=08f48e10c7d94c1c92f555d9ccdf408b&scene=21#wechat_redirect)
- 迈向开放世界检测：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670457&idx=1&sn=ec3b57d80c7d4092146263d4ecb09fac&scene=21#wechat_redirect)
- 基于大语言模型的深度搜索智能体综述：范式、优化、评测与挑战 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670199&idx=1&sn=ee56b4a7e10e10924b04da23387200cd&scene=21#wechat_redirect)
- 【斯坦福博士论文】走向具身智能与机器人技术的综合基准测试 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668934&idx=2&sn=a11d6abe8ea2300d21e33dada0ace95e&scene=21#wechat_redirect)
- 【阿姆斯特丹博士论文】在测试时学习泛化 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668441&idx=2&sn=fd679cdebeba2f48a9eaeafdd4f9d638&scene=21#wechat_redirect)
- SVBench：首个流视频长上下文理解评估基准｜ICLR'2025 Spotlight — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666886&idx=1&sn=6b90140ac4d360db2325df5e5b463e39&scene=21#wechat_redirect)
- 是什么、如何、何处，以及效果如何？——大语言模型测试时扩展的调研 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666662&idx=1&sn=c5e96e2a8f229a368590bca718f9ffd9&scene=21#wechat_redirect)
- 【斯坦福博士论文】大语言模型的AI辅助评估 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666574&idx=2&sn=972b67348dfaa213269b0a0926b5ea44&scene=21#wechat_redirect)
- 【AI4Science】利用大型语言模型变革科学：关于人工智能辅助科学发现、实验、内容生成与评估的调研 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664900&idx=2&sn=50c3ff7a2cbc2ac021de5475010bbb17&scene=21#wechat_redirect)
- 工业应用中的异常检测：挑战、解决方案与未来发展方向综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664272&idx=1&sn=62eaaac272ee12eb6c336205ec9bf047&scene=21#wechat_redirect)
- 【CUHK博士论文】大型语言模型的测试与评估：正确性、非有害性与公平性 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664187&idx=2&sn=236cc924ad4caeb315330010bed48b51&scene=21#wechat_redirect)
- 基于扩散模型的异常检测综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664044&idx=2&sn=c108814967baad11470502001f6104f2&scene=21#wechat_redirect)
- TNNLS 2024 | 西电焦李成团队新作：多尺度深度学习检测与识别全面综述，探寻⌈尺度⌋的过去和未来 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661053&idx=1&sn=6f7880e8439693f1067928bb5f58cd39&chksm=fc8894eecbff1df8cc5aa6abd41d02f52c3859ff461c001baea80758c4af3638e87a4a7824c4&scene=21#wechat_redirect)
- 事件因果关系识别综述：原理、分类法、挑战与评估 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660823&idx=1&sn=a92a4bc15e51d83eb0e5887e882bd708&chksm=fc889404cbff1d12705d0c5002b49cf0a1cba395f2268b7d03d220cf7a62a3a2c3f98dbb5bcd&scene=21#wechat_redirect)
- 《AI生成视频评估综述》 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660019&idx=2&sn=f625b13950a4df65cede2e285c14bd1e&chksm=fc8890e0cbff19f603ffc3fc58cbe6044d150a1285b5653de678faca378a2172df82d19da7a6&scene=21#wechat_redirect)
- 分布外OOD检测的最新进展：问题与方法 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658250&idx=1&sn=d76292cbb0d252fa589083bb655b1250&chksm=fc888a19cbff030f5820bab48564a80e8dc6ae5975fb2f92b53c323d960fb0412b5dcae77884&scene=21#wechat_redirect)
- 【博士论文】大语言模型的测试与评价：准确性、无害性和公平性，223页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657878&idx=2&sn=7eeb99c24e3af4e03d169f56f4d3dc97&chksm=fc888885cbff019324ae9f0669549bffbef6782be79e234c6a919dcf137d4ba24cf0094acf60&scene=21#wechat_redirect)
- 基于深度学习的视频异常检测：综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657500&idx=2&sn=b056c4423233eeb2788110b1541750e0&chksm=fc88890fcbff0019eb2fe0b513d93241ad5586122365604d4aee83772950e22746e60d49ebdd&scene=21#wechat_redirect)

### LLM推理（25）

- 综述 | 超越文本思维链：自动驾驶中的动作扎根推理 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675658&idx=1&sn=2879eeb5f2a61a644fc82d7837a36abe&scene=21#wechat_redirect)
- 【伯克利博士论文】从推理服务到模型训练：面向大规模 LLM 智能体的高效系统构建 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672715&idx=2&sn=22177d87acb8092e2ba67d3f61d2053e&scene=21#wechat_redirect)
- 面向大型推理模型的强化学习综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670831&idx=1&sn=921fbb44504d051e3d3ea36e2f42d691&scene=21#wechat_redirect)
- 【CMU博士论文】面向目标的自主智能体推理 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670831&idx=2&sn=e0fc39a3ec03f1b35ee9dd30ee1d0adb&scene=21#wechat_redirect)
- 大语言模型中的隐式推理：综合综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670708&idx=1&sn=2db2236dee207967346238140923e579&scene=21#wechat_redirect)
- 基于大语言模型（LLM）的智能体推理框架：从方法到场景的综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670473&idx=1&sn=93769f39eceac34b07e8a83ba2651393&scene=21#wechat_redirect)
- 别想太多：高效 R1 风格大型推理模型综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670106&idx=1&sn=464577ce72a419bb70aaa8f76c0e722d&scene=21#wechat_redirect)
- 大语言模型推理系统综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669167&idx=2&sn=778e4b502d58bdfb2423a7a45224c8ee&scene=21#wechat_redirect)
- 【HKUST博士论文】知识图谱推理的进展：复杂查询应答与逻辑假设生成的创新方法 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668986&idx=2&sn=4fe14d1cf0be2a18c7689917e525fd7f&scene=21#wechat_redirect)
- 从推理到学习：基于大语言模型的假设发现与规则学习综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668302&idx=1&sn=20d1fe82253bab03f75d5e45954ed3c1&scene=21#wechat_redirect)
- 超越语言的推理：潜在思维链推理的综合综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668143&idx=1&sn=960f921b2b194d0df3432cc7c2802617&scene=21#wechat_redirect)
- 大型语言模型推理引擎的综述：优化与效率的视角 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667877&idx=1&sn=ecce9d4ae1ba1db1aeeaa292a42b3bdd&scene=21#wechat_redirect)
- 【UCSD博士论文】衔接语言模型与结构化知识：抽取、表示与推理 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667822&idx=2&sn=4448f9d6a9f7fccc17cf3bb3c53c6b10&scene=21#wechat_redirect)
- 从大语言模型推理到自主AI智能体：一项全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667727&idx=1&sn=357fbdd06eb506774784820b9ad4df58&scene=21#wechat_redirect)
- 高效大语言模型推理服务综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667503&idx=1&sn=3c30a3555a18355a5ef7aadee762dd8a&scene=21#wechat_redirect)
- 大语言模型复杂推理的自我进化机制：研究综述与前沿展望 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667104&idx=2&sn=4cff7b107c1a2d1a2e700d002d8ced5e&scene=21#wechat_redirect)
- 如何赋予大型语言模型三维能力？—大型语言模型中的空间推理综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666911&idx=1&sn=fe0717b09ef3159e81af45103c054358&scene=21#wechat_redirect)
- 高效推理的集约化探索：大语言模型推理优化综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666662&idx=2&sn=44e31b4252c62b627d40fbdb92f621ab&scene=21#wechat_redirect)
- 《基于大语言模型的数学推理与优化研究综述》 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666495&idx=2&sn=011ae7cc079774f950586b681da0009f&scene=21#wechat_redirect)
- 如何提升大模型通用推理能力？DeepSeek最新论文《CODEI/O：通过代码输入输出预测凝练推理模式》 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665150&idx=1&sn=4d9a1e82dab700cabc492f3cac0a012e&scene=21#wechat_redirect)
- DeepSeek模型综述：V1 V2 V3 R1-Zero — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664900&idx=2&sn=50c3ff7a2cbc2ac021de5475010bbb17&scene=21#wechat_redirect)
- 如何复现o1模型？复旦最新《搜索与学习的扩展：从强化学习角度重现o1的路线图》 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663100&idx=1&sn=71af9a6ade78171f9d5916f7d8528ffc&scene=21#wechat_redirect)
- o3压轴登场，下一步是领域泛化！ 北交大桑基韬团队发布首个强化微调的技术报告并开源代码：仅用100个样本，领域推理能力提升11% — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662528&idx=1&sn=b14d799cf151c9b1a5bbc9c0a5d3fbee&scene=21#wechat_redirect)
- 如何增强大模型推理？Meta最新提出《大型概念模型》在句子表示空间中的语言建模 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662192&idx=1&sn=d1afe60965575f4ab11681dff11ae064&scene=21#wechat_redirect)
- 《OpenAI o1大模型》中英文技术报告，44页pdf — 报告 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657836&idx=2&sn=72e50e3eb8d8e009174f7bc6e4eb8c68&chksm=fc88887fcbff0169b3f5359df1a6a682858c3907b0f205eabc048f395b1c25e03c4a51523ce4&scene=21#wechat_redirect)

### AI4Science（23）

- 【博士论文】面向可解释深度神经网络的鲁棒概念干预研究 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673572&idx=2&sn=10ff309cba7e5ecaf5487e3b9f3d3957&scene=21#wechat_redirect)
- 神经符号人工智能：黑盒模型时代下以任务为导向的综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673560&idx=1&sn=6e39de4afc6d7cf84678c0b64df70451&scene=21#wechat_redirect)
- 【斯坦福博士论文】用于药物设计的生成式人工智能：方法与应用 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673303&idx=1&sn=ae06a80809c6ad928339adf8b6dfb2f5&scene=21#wechat_redirect)
- 神经缩放定律的起源：从随机图到自然语言 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672917&idx=1&sn=98bc4723b2ac6c37207b93ec00e48add&scene=21#wechat_redirect)
- NeurIPS 2025 | NMKE：基于神经元归因与动态稀疏掩码的终身知识编辑 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672554&idx=1&sn=11ab715351c8d842704d62b9e206fc29&scene=21#wechat_redirect)
- 生物信息学中的生成式人工智能：模型、应用与方法学进展的系统性综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671838&idx=1&sn=a874736dab89a1799cb4671006c4f8e7&scene=21#wechat_redirect)
- 【博士论文】面向可扩展深度神经网络的预测编码：理论与实践 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671784&idx=2&sn=5ba0b2414d73013c1d1b865d171c4c8c&scene=21#wechat_redirect)
- 【CMU博士论文】移动计算摄影的神经场表示 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670888&idx=2&sn=7ee54ff3c0a9349aa43c579a8152bdfc&scene=21#wechat_redirect)
- 面向医学影像大模型的联邦学习：全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670541&idx=1&sn=502d967a6c0a8d5819a385e584335865&scene=21#wechat_redirect)
- 基于脉冲神经网络的边缘智能 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669818&idx=1&sn=a42072aa0936d8d0128943e7c2ff437b&scene=21#wechat_redirect)
- 【博士论文】用于定位、重建与渲染的高效且精确的神经表示 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669017&idx=2&sn=1a25c8329f1cb6e907b8945d3293e215&scene=21#wechat_redirect)
- 脉冲神经网络在普适计算中的潜力：综述与新视角 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668470&idx=1&sn=df7ceb0d4d062e50ff8fc58535938ba2&scene=21#wechat_redirect)
- 人工智能时代的材料生成：一项全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668177&idx=1&sn=9ab1ffd65731d88b3b8210857a6dec84&scene=21#wechat_redirect)
- 【阿姆斯特丹博士论文】基于生成式神经网络的表示学习 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666805&idx=2&sn=1ff61f66f53a5b578dc683ea4eb815e9&scene=21#wechat_redirect)
- 【MIT博士论文】迈向人工神经科学：语言模型可解释性分析方法 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666662&idx=3&sn=ad25fa067617aed20c6879df4b629adb&scene=21#wechat_redirect)
- 【斯坦福大学博士论文】神经网络的凸优化公式化：理论、应用与未来展望 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666387&idx=2&sn=84e8fc8acb4edc97011e262286144a23&scene=21#wechat_redirect)
- 面向现实世界的神经辐射场：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664044&idx=1&sn=65548798b67e1031a0145a5b755d3b6a&scene=21#wechat_redirect)
- LLM4SR：关于大规模语言模型在科学研究中的应用综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663399&idx=1&sn=732a7c75313e41ce3e5d8f3f9e1f62f9&scene=21#wechat_redirect)
- 【普林斯顿博士论文】深度学习方法用于发现高维神经数据中的可解释潜在动态 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663147&idx=2&sn=8ed5631fb1fff9fe1474bca79dc67e29&scene=21#wechat_redirect)
- 【AAAI2025】迈向科学发现的生成式人工智能：进展、机遇与挑战 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662316&idx=1&sn=a15308dcbf9b47a11f083a38a82376c8&scene=21#wechat_redirect)
- 【CMU博士论文】结构化离散数据的生成模型及其在药物发现中的应用 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661665&idx=2&sn=35843614e9b6122bec1b1f62d2948fec&scene=21#wechat_redirect)
- 大模型如何适配生物医学？最新《生物医学大型语言模型研究》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657569&idx=1&sn=1990691eea8862dc91c08c6c2f8268ed&chksm=fc888972cbff006438b43e4373ff12ed7ab170d20b32d4f1dc1ffd20db4b88f5be6b48e7f46f&scene=21#wechat_redirect)
- 什么是脉冲神经网络？浙大等最新《面向大规模脉冲神经网络》全面综述与未来方向 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657221&idx=1&sn=a77a9d6c62ba14495272aff735e7149c&chksm=fc888616cbff0f0087d2b2737db0f8bf0064c141856fedfc5bd9d2b431496be6b8127c4652aa&scene=21#wechat_redirect)

### 具身/世界模型（22）

- 综述 | 世界—动作模型：从预测未来到机器人闭环控制 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675731&idx=2&sn=2170bcf5527b517dac935eb0760d3710&scene=21#wechat_redirect)
- 综述 | 统一机器人学习：连接表征、视觉-语言-动作模型与世界模型 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675649&idx=1&sn=8dac574f8af820f319f774e22a257b43&scene=21#wechat_redirect)
- 【博士论文】机器人生成式建模：从元学习到多模态建模 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674337&idx=1&sn=93e0a49055c5aa78188fd58df26c19f3&scene=21#wechat_redirect)
- 边缘侧具身基础模型：部署约束与缓解策略综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673729&idx=1&sn=1830b7777fd1b67821205d1176fc0069&scene=21#wechat_redirect)
- 【MIT博士论文】视频即具身智能之语言 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673396&idx=1&sn=171aa0839ff8dbb1e119dca09e26caea&scene=21#wechat_redirect)
- 智能体世界模型：面向智能体化强化学习的无限合成环境 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673261&idx=1&sn=7dfdcf670d9db75d4cb2046b85f02e83&scene=21#wechat_redirect)
- 《具身智能发展报告（2025年）》，67页pdf — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673121&idx=2&sn=73b339fb638799357983545a97a29ca0&scene=21#wechat_redirect)
- 具身智能中的心理世界建模：深度综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672826&idx=1&sn=d6029dbe4ffab1988e5101c5db79e727&scene=21#wechat_redirect)
- 面向具身操作的高效视觉–语言–动作模型：系统综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671515&idx=2&sn=390df290c6cb3fd60c8cb7bdb78ef112&scene=21#wechat_redirect)
- 面向具身智能的多模态数据存储与检索：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670384&idx=1&sn=f20a05f9bd744444c5ce218968d5856c&scene=21#wechat_redirect)
- 重建四维空间智能：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669930&idx=1&sn=94a130df1b3b2022195b413361557ac8&scene=21#wechat_redirect)
- 具身智能体：世界建模 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669375&idx=1&sn=ae165d125d3ded7b3495285718ead466&scene=21#wechat_redirect)
- 具身智能学习综述：基于物理模拟器与世界模型的方法 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669209&idx=1&sn=003db18074987c6f66ece8d35641e71e&scene=21#wechat_redirect)
- 【伯克利博士论文】用于机器人操作的多模态感知：融合视觉、语言与触觉 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668327&idx=2&sn=e13a83b932d1c5fcf4810a02d7b6da1f&scene=21#wechat_redirect)
- 视觉语言动作模型：概念、进展、应用与挑战 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668017&idx=1&sn=a7bd36febce94be7a280f8b06942f8f9&scene=21#wechat_redirect)
- 具身人工智能中的生成式多智能体协作：系统性综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665360&idx=1&sn=ac9fefcc64fb8eaf96ca6b8946a867a0&scene=21#wechat_redirect)
- 自动驾驶的世界模型综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663995&idx=1&sn=23426b974f9062ac209c674500ae92cd&scene=21#wechat_redirect)
- 机器人中的神经场：综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660088&idx=1&sn=67d458575c15ac842ea65cda6f04d672&chksm=fc88932bcbff1a3da568e5d0c59cf286ece77bd14f0c3588affaba69667dab9308cfd1424061&scene=21#wechat_redirect)
- 空间智能如何构建？牛津大学博士论文《深度具身智能体的空间推理与规划》230页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659707&idx=1&sn=5ebccd402560bc7cd2bcb3b59d8c87fe&chksm=fc8891a8cbff18be87bb19bd0f1d400baa1dfaecffe8c883eff056d601cdba1be0a1115bca2b&scene=21#wechat_redirect)
- 机器人中的三维高斯溅射：综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659416&idx=1&sn=bbb9a291ffdd32d3bc3835f08b2c60ca&chksm=fc888e8bcbff079d400f776ff0d61c2d69a95f3d8b1fc147fb3553e5e42e865c3d7eeae74344&scene=21#wechat_redirect)
- 【CMU博士论文】持续改进机器人的探索，243页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658375&idx=2&sn=19d74501dd30bf214d6c363e26babb14&chksm=fc888a94cbff0382f4f4e69ebebab37c8d3dc98ad764b80c285c664d21dacb011c926d71544c&scene=21#wechat_redirect)
- 【伯克利博士论文】《通向开放世界机器人的基础模型路径》，237页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247656929&idx=2&sn=e06924004034fc237418638f8348cf07&chksm=fc8884f2cbff0de4754ae15679d5a9efe5ce95e551142c083eda1984c93ea9577ab9c524578c&scene=21#wechat_redirect)

### 安全/对齐（21）

- 综述｜重新理解检索增强生成：效率、防御、交互与推理的四维图谱 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675774&idx=1&sn=df4757ae92d430ff89a25dab2bea5148&scene=21#wechat_redirect)
- 综述 | 具身智能世界模型：从可信预测、可控干预到行动效用 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675740&idx=1&sn=9ebd9d869aa17203f171c68f6ee3e079&scene=21#wechat_redirect)
- 【博士论文】基于信息论探索的强化学习与控制：安全性、最优性及其应用研究 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674327&idx=2&sn=c79f3441e4437aaf24d0330cb420b9d9&scene=21#wechat_redirect)
- 【博士论文】重新审视机器人安全性：面向真实世界自主运行的自适应与可扩展方法 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673436&idx=2&sn=630bf1ae13f7e863cafd5f58922a91a4&scene=21#wechat_redirect)
- 【CMU博士论文】分布偏移下的可信机器学习 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672703&idx=3&sn=a9421bbdf38580c45b80a85187192c53&scene=21#wechat_redirect)
- 综述：面向移动端大语言模型的隐私与安全 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670763&idx=1&sn=24f67c12402f74c0942f2557bec74be6&scene=21#wechat_redirect)
- 如何应对大模型中的越狱？ICML2025最新《大语言模型与智能体系统的越狱攻击、防御与评估》教程，561页ppt — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669703&idx=1&sn=eda36658ff798910f1bf0ea531d46bbf&scene=21#wechat_redirect)
- 基于大模型的智能体中由自主性引发的安全风险综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669187&idx=1&sn=e1d753f78bd435c440d6156099b718ce&scene=21#wechat_redirect)
- 大语言模型驱动的AI智能体通信综述：协议、安全风险与防御对策 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669017&idx=1&sn=39f9a2556cf1fb486a2054efae3e059d&scene=21#wechat_redirect)
- 工程可信赖的机器学习运维——基于零知识证明 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668244&idx=1&sn=2498c988f22b671f3b5026ad717f6188&scene=21#wechat_redirect)
- 【NTU博士论文】从小型深度神经网络到大型语言模型：构建可信 AI 的软件工程视角 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667700&idx=2&sn=b25dce687d200ed5f4ccedc917b17699&scene=21#wechat_redirect)
- 大型语言模型（LLM）智能体全栈安全的综述：数据、训练与部署 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667298&idx=1&sn=12851e157b5d56aae30a27b530768ab3&scene=21#wechat_redirect)
- 264页pdf！基础智能体的进展与挑战：从类脑智能到进化式、协作式与安全系统 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666783&idx=1&sn=3bc208b39c7cad2e68f9e292431bc8f9&scene=21#wechat_redirect)
- 【新书】差分隐私，246页pdf — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666783&idx=2&sn=19edc3589fa0277245b7476f7dcaa8e0&scene=21#wechat_redirect)
- 迈向可信的检索增强生成：大语言模型综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664947&idx=1&sn=4bb5b9a4e863da80f38edf9897451123&scene=21#wechat_redirect)
- 【NTU博士论文】深度学习中的后门：新的威胁与机会 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664396&idx=2&sn=53f549f201d55f34d2ab4eda4d4966bd&scene=21#wechat_redirect)
- 联邦学习中的成员推断攻击与防御：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662227&idx=1&sn=5b686b2e2c68631d72ec088a3e44bdf1&scene=21#wechat_redirect)
- 《大语言模型时代的小型语言模型综述：技术、增强、应用、与大语言模型的合作及可信度》 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660332&idx=1&sn=1504cf758d7d0dbbe149ce2dc8ffa77b&chksm=fc88923fcbff1b29d32fc18307ca5b45bc4b4447c62beb9427b5a8aa58a820c8d9bbc1694aef&scene=21#wechat_redirect)
- 【普林斯顿博士论文】在差分隐私机器学习中有效地从数据中学习并生成数据，189页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659460&idx=2&sn=3888263fb4e2e624fbecf2bfd6e9a770&chksm=fc888ed7cbff07c1e566740c2c90b8d918a36444e86b1ea63923de7215dcf2f8c068838d77a5&scene=21#wechat_redirect)
- 大型模型智能体：最先进的合作范式、安全与隐私以及未来趋势 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658375&idx=1&sn=505dd4b2b25d9896a4c48255a470d2a5&chksm=fc888a94cbff0382506cd12ab8bc0831dbb421f2debf2a0a0feacab434dbb169dac6d6a4c875&scene=21#wechat_redirect)
- 《检索增强生成RAG系统中的可信度》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658006&idx=1&sn=0faa5a7c027be1d381f95487a106000c&chksm=fc888b05cbff0213ee4d295951229b37a84f7d83c64b4a3422de868b62cab6049ec781743cdd&scene=21#wechat_redirect)

### RL/后训练（20）

- 综述｜最优传输遇见强化学习：从分布匹配到稳健决策 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675774&idx=2&sn=6711ed49b31b7f4de96699c24190d403&scene=21#wechat_redirect)
- 生成-过滤-控制-重放：LLM强化学习中Rollout策略的全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247674302&idx=1&sn=18b2e7a02a5c18e9e0a28b958e5a0379&scene=21#wechat_redirect)
- 大语言模型智能体强化学习：全景综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672442&idx=1&sn=22291745884227a634d6ff998f7b4356&scene=21#wechat_redirect)
- 【博士论文】多目标奖励与偏好优化：理论与算法 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672379&idx=2&sn=bbc0f6830372ce600432d739f72d49f6&scene=21#wechat_redirect)
- 深度强化学习与模仿学习导论 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672352&idx=1&sn=9d01dcb4bace24658a31b2cbccc61c78&scene=21#wechat_redirect)
- 多智能体强化学习中的稳健且高效的通信 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671978&idx=1&sn=582ff639f94cd8bd78665cc603c41787&scene=21#wechat_redirect)
- 深度学习时代的模仿学习：新型分类体系与最新研究进展 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671770&idx=1&sn=1a2697405ede8f251dc8bcbeeb1fadd0&scene=21#wechat_redirect)
- 面向深度研究系统的强化学习基础：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670999&idx=1&sn=cc3ee2b36fcb8813bc5db6ed0102811e&scene=21#wechat_redirect)
- 【NTU博士论文】利用强化学习与生成模型推进可靠且可泛化的决策 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670999&idx=2&sn=5650249ac1450b15b19096db5086ea23&scene=21#wechat_redirect)
- 【ACL2025教程】逆向强化学习遇上大语言模型对齐，173页ppt — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669930&idx=2&sn=2826585717ec23936bbb7c517c0bdaa7&scene=21#wechat_redirect)
- 面向软件工程的强化学习综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669771&idx=1&sn=5acd1888d14f8d4eee017a817c07de4c&scene=21#wechat_redirect)
- 【普林斯顿博士论文】迈向原则化的强化学习 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669209&idx=2&sn=f283b03ec8e945df96813fc3bf0c1df8&scene=21#wechat_redirect)
- 【牛津博士论文】逆强化学习中的部分可识别性与模型设定错误 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668539&idx=2&sn=d90531f10603c8bb442e0fcf50e92386&scene=21#wechat_redirect)
- 《元强化学习教程》书册，164页pdf — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668384&idx=2&sn=13d685f111232cb6ea0d71f7b9ac6292&scene=21#wechat_redirect)
- 【经典书】Rollout、策略迭代与分布式强化学习 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667015&idx=2&sn=77080d2d0dea86f0e9b5221e0fafd1c9&scene=21#wechat_redirect)
- 《可解释深度强化学习综述》 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664947&idx=2&sn=7709038f6b57d102254a60eb35e5d62c&scene=21#wechat_redirect)
- 强化学习增强的大型语言模型：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662316&idx=2&sn=7586c6b6d0880e66e1c410bea29aa945&scene=21#wechat_redirect)
- 【CMU博士论文】通过课程学习实现鲁棒的强化学习 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662227&idx=2&sn=d008fb25f9e1a8414a11161bc46db8a4&scene=21#wechat_redirect)
- 深度强化学习中的可塑性损失：综述 — 综述 **【高相关·未回源】** — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660366&idx=2&sn=2f7da8da0c724956b7d622f6b6312c4d&chksm=fc88925dcbff1b4bfa8f9e1003d515fad9daba8c37e7fc50f8bd98ad2df8a7f38ebd6b19e47f&scene=21#wechat_redirect)
- 【新书】《LLMOps的基本指南：从数据到部署，实施有效的LLMOps策略与工具》，189页pdf — 书籍/手册 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247656929&idx=3&sn=2a53fb18ed3038f09432a49282db2b99&chksm=fc8884f2cbff0de45046ab90eae9d5fd5fa37e834e61dbff753f5eddac5197c508d053e33b14&scene=21#wechat_redirect)

### 数据（15）

- 数据智能服务产业发展研究报告（2025年） — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673068&idx=2&sn=c97aa86ae9222c11e721767d413473f4&scene=21#wechat_redirect)
- 从数据中心视角出发的高效大语言模型训练综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671650&idx=1&sn=14673f33fd614ddf80041dcecd88a9cc&scene=21#wechat_redirect)
- 数据质量维度的实践展开：一项综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669906&idx=1&sn=ce752c89745872ce86cdae479d5a251a&scene=21#wechat_redirect)
- 面向金融未来的语言建模：指标、任务与数据机遇的定量综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666937&idx=1&sn=b834ae0f033c932034acc3a68d4835c2&scene=21#wechat_redirect)
- 不平衡数据学习的全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665056&idx=1&sn=bb914fa5bf036ac55794ecffb2f43905&scene=21#wechat_redirect)
- 【博士论文】面向数据的语言生成模型研究 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663823&idx=2&sn=a3b7b13247b6a157fff92e9d9557fac4&scene=21#wechat_redirect)
- 时空数据如何用大模型？时空基础模型：愿景、挑战与机遇 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663793&idx=1&sn=fde6d30ebe6ebaf7308ecb575a8fb449&scene=21#wechat_redirect)
- 大规模语言模型生成的合成数据中的质量、多样性与复杂性效应综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662023&idx=1&sn=34ebaf82dd5023c12f2b172bd883cb5f&scene=21#wechat_redirect)
- 【CMU博士论文】优化的新视角： 应对数据中毒、解决欧几里得优化问题，以及学习最小最大最优估计器。 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661757&idx=2&sn=a127b3463908523851267ebe22d9fd39&scene=21#wechat_redirect)
- 【ETHZ博士论文】《结构化数据的概率模型与近似推断方法》 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661053&idx=2&sn=b5b34ff812b2fe88e453e1bfeef72e8c&chksm=fc8894eecbff1df8c5d055decd06a5e17792c56e1c39a057675e048b9fd9bb9e32a4cae433ab&scene=21#wechat_redirect)
- 《数据要素市场》最新综述，103页pdf详述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660788&idx=1&sn=8a016f24481ce1e86d3fbf41e8deec51&chksm=fc8895e7cbff1cf133bbd8bb77f94c2330d8ee9277f9aec909e8094f560b42020c4f6a5f81cb&scene=21#wechat_redirect)
- 《大语言模型的数据合成与增强综述》 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659503&idx=1&sn=2cae01f668fbe42409fd75ebc1ed278d&chksm=fc888efccbff07ea61f5f7eeb1f6a292d84bdaa3788498cccd6ca4b0e9fca2328abf97692157&scene=21#wechat_redirect)
- 【NTU博士论文】图结构数据的深度学习 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658006&idx=2&sn=46c21b3d3f05ed8d1121aedb4662a6f8&chksm=fc888b05cbff02135b5a3a522794a9fcd338167060246bafd05048e1b44391f10bb740fa6e04&scene=21#wechat_redirect)
- 《Mixup数据增强及其扩展》综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657836&idx=1&sn=3e05f4c2d64f5983412a408cc08bd5b3&chksm=fc88887fcbff0169f28d7a01ab16e748d971aefb80a3454d022ebacd8024e1ff6db265cfdcf6&scene=21#wechat_redirect)
- 【斯坦福博士论文】促进医疗人工智能的数据高效算法，123页pdf — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657221&idx=3&sn=4c4f2d5061a6d84f55fc7102d548e42c&chksm=fc888616cbff0f0011e0a82a9550141614e678038c151a1474bc2a45994e78cf78e621282a43&scene=21#wechat_redirect)

### 训练效率/适配（11）

- 大型语言模型系统中提示缺陷的分类学 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670932&idx=1&sn=4b9206e23c2758fc1920b4916dca00ab&scene=21#wechat_redirect)
- 【IJCAI2025教程】分布偏移下的图机器学习：适配性、泛化性与图大模型 — 教程/PPT — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670668&idx=3&sn=a3624486f81ef72160e99b005a06d8a6&scene=21#wechat_redirect)
- 提示调优综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669438&idx=3&sn=7ca9864c70265b5fcf9f6565e21c881d&scene=21#wechat_redirect)
- 大型语言模型的知识蒸馏与数据集蒸馏：新兴趋势、挑战与未来方向 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667397&idx=1&sn=4da99346de6e65fa8ae9a6ede06c4b1a&scene=21#wechat_redirect)
- 知识蒸馏全面综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247667242&idx=1&sn=761066ef7bb4d9e094f6435ed8947e2e&scene=21#wechat_redirect)
- Google发布69 页《提示工程》白皮书，介绍 Prompt Engineering 及其最佳实践 — 报告 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666911&idx=2&sn=51d16b17ace14107aabaa2d15b52dc8c&scene=21#wechat_redirect)
- 大模型训练与适配中的低秩结构研究综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666531&idx=2&sn=1d7fa5bddcc0d3119717f19dbddc0365&scene=21#wechat_redirect)
- 《面向基础模型的高效参数微调》综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664092&idx=1&sn=9a1598e4acbb687d894be39dd5b45927&scene=21#wechat_redirect)
- LoRA进展有哪些？最新《基础模型的低秩适应》综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247663147&idx=1&sn=cd39ca3802a4cadcd1b0a1ef694c02b4&scene=21#wechat_redirect)
- 大模型如何领域适配？最新《领域特定基础模型概述：关键技术、应用与挑战》 — 论文/其他 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247658114&idx=1&sn=faff7e9593f02377bf23b56b247f7428&chksm=fc888b91cbff0287bb17476945bee1921667f408cd124b34f16568026a64c3220253d27e3df2&scene=21#wechat_redirect)
- 涵盖大模型对齐提示，斯坦福大学《语音与语言处理》最新版：NLP必读书籍，599页pdf — 书籍/手册 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657735&idx=4&sn=2e5c90b28456c4208c7b7a674690ba87&chksm=fc888814cbff0102c1de3058a79424fb28c049c741c5a86c774dc2c5b10552187003f40791b5&scene=21#wechat_redirect)

### 因果推断（6）

- 博士论文 | 因果NLP基础：面向语言数据与语言模型的因果推断框架 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675639&idx=1&sn=6963fc43440376cf59bb573e2cd77a27&scene=21#wechat_redirect)
- 【博士论文】因果机器学习中的数据质量研究：算法公平性的应用 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671838&idx=2&sn=f6831372abceb2c0af5e434adbc5ba0c&scene=21#wechat_redirect)
- 【EPFL博士论文】因果推断的方法学进展：实验、识别与估计 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671732&idx=2&sn=f5869b7f19abd4cc3c37d415541ed04d&scene=21#wechat_redirect)
- 【CMU博士论文】迈向可靠且稳健的高维结果因果推断 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670011&idx=2&sn=128c3efd6052f568b53e7037a33ce02f&scene=21#wechat_redirect)
- 因果决策综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247665703&idx=1&sn=275fb74f723667daf1c8ccca7d812432&scene=21#wechat_redirect)
- 【CUHK博士论文】现代机器学习中的因果性学习 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247664092&idx=2&sn=d7f704555c2985b506ef2e0ae6391e8c&scene=21#wechat_redirect)

### 幻觉/真实性（6）

- 综述 | 大模型幻觉生命周期：成因、检测、缓解与预防 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675619&idx=1&sn=c6e4a194feff260d0d6716322f3eb0c7&scene=21#wechat_redirect)
- 《缓解大语言模型（LLMs）幻觉：面向应用的检索增强生成（RAG）、推理与智能体系统综述》 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671620&idx=3&sn=b5b22c677f3a25728b27f7ce5e10fb4f&scene=21#wechat_redirect)
- 基于大语言模型的智能体易产生幻觉：分类体系、方法与未来方向综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671032&idx=1&sn=884e2e4cf0645e76c5ce62195e77d24e&scene=21#wechat_redirect)
- 大语言模型与视觉模型中的幻觉现象理解综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671136&idx=1&sn=bc51f32793d2cd5f28262b9ec404d361&scene=21#wechat_redirect)
- CVPR2025最新《视觉语言模型》论文：多模态、持续学习、幻觉、提示 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666146&idx=1&sn=14e83c2e65723b49e7c39d61d1856aff&scene=21#wechat_redirect)
- 大型视觉语言模型中幻觉现象的综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247659742&idx=1&sn=c3f1b1e95314cb6f1ff52f98e35a8a35&chksm=fc8891cdcbff18db4e33a3a51f5498d45fc6e338ffe20d32fd327647f3368e3239cff0367dc7&scene=21#wechat_redirect)

### RAG/检索（6）

- 多模态文档智能：视觉文档检索的现状综述与未来愿景 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673422&idx=1&sn=d80ce36b64e34b52592b631a698e7fa3&scene=21#wechat_redirect)
- 【博士论文】半结构化表格数据上的信息检索 — 博士论文 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247670763&idx=2&sn=2ff3b80a3b42a285e2217331b1bc4931&scene=21#wechat_redirect)
- 【新书】检索增强生成（RAG）入门指南 — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247669017&idx=3&sn=dba41fe32dc7884cb23303cf3ec2292c&scene=21#wechat_redirect)
- 视觉中的检索增强生成与理解：综述与新展望 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666805&idx=1&sn=e296a42a6f66b9ca3fb04c39a7e844c6&scene=21#wechat_redirect)
- RAG如何提升视觉问答？剑桥大学博士论文《使用检索方法增强多模态问答系统》 — 博士论文 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247660366&idx=1&sn=e98c5b39360e59f50c1cb6fbed60497c&chksm=fc88925dcbff1b4ba835b723b759f508c6d9ce3e317af2093fe810e99dba432542dcb8032db7&scene=21#wechat_redirect)
- 多模态复合编辑与检索综述 — 综述 — [微信](http://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247657792&idx=1&sn=a270c0a60241fcbc10cf664e2580da64&chksm=fc888853cbff0145736f6c43e013877b3b0385fb13966dfc3492e88dd542ea5e4f39e17a059d&scene=21#wechat_redirect)

### 图/知识图谱（6）

- 【新书】《知识图谱与大语言模型的协同应用》，544页pdf — 书籍/手册 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671620&idx=2&sn=bb81bd4f55219b9cfa4a7aa70e30d15c&scene=21#wechat_redirect)
- 大型语言模型（LLM）赋能的知识图谱构建：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671547&idx=1&sn=d834b30dd4edca0113ea0ea102ec6c40&scene=21#wechat_redirect)
- 现代人工智能辅助药物发现中的图神经网络 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668615&idx=2&sn=4733df6e53e2108d7101665ff2f2f6bd&scene=21#wechat_redirect)
- 图神经网络泛化理论研究综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247666387&idx=1&sn=da2dbfed10b9a2836b40f4b9c38bae60&scene=21#wechat_redirect)
- 《图Mamba》最新综述，探索图学习中的状态空间模型 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662762&idx=1&sn=812e1872a6cde1c439950445c268dde1&scene=21#wechat_redirect)
- 【LoG2024】异质图学习进展 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247661471&idx=2&sn=dba83519d50605027a2ebac0040cc04d&scene=21#wechat_redirect)

### 智能体记忆（5）

- 综述 | 高效GUI智能体：观察、记忆、动作与运行时优化 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675668&idx=1&sn=e17280f03afd458b5bdbcd1172ef797f&scene=21#wechat_redirect)
- 管理 LLM 智能体中的演进式记忆：风险、机理及稳定性与安全性受控记忆（SSGM）框架 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673698&idx=1&sn=af562bfe045450ad2ad14479d843f259&scene=21#wechat_redirect)
- 智能体记忆深度剖析：评价指标与系统局限性的分类体系及实证分析 — 论文/其他 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247673449&idx=1&sn=cdfd680f4cf3571840cd86aad3180987&scene=21#wechat_redirect)
- DeepSeek开源大模型「记忆」模块，梁文锋署名新论文，下一代稀疏模型提前剧透 — 技术报告/发布 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672836&idx=2&sn=81b8dcf6931e5c37f9919ddca71006a5&scene=21#wechat_redirect)
- AI智能体时代中的记忆：形式、功能与动态综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247672417&idx=1&sn=4b1d96852ad3a8abd7bc5b174f5cc0c9&scene=21#wechat_redirect)

### RSI/自我改进（2）

- 综述 | 迈向能够自我改进的AI：递归自我改进（RSI） — 综述 **【已回源】** — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247675731&idx=1&sn=b26a146525f1cd90b8a8c8eb861f42f8&scene=21#wechat_redirect)
- 多模态大语言模型的自我改进：综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247671278&idx=1&sn=14058e0ac2118661fe1d6e1480feb0f6&scene=21#wechat_redirect)

### 推荐系统（2）

- 生成式人工智能时代的多目标推荐：最新进展与未来展望综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247668955&idx=1&sn=3fbd273841914633f25753d41f3f28a5&scene=21#wechat_redirect)
- 《序列推荐》最新综述 — 综述 — [微信](https://mp.weixin.qq.com/s?__biz=MzU2OTA0NzE2NA%3D%3D&mid=2247662817&idx=1&sn=e600881f20f57881eb1858ec231eb129&scene=21#wechat_redirect)

## 诚实边界

- 本索引是**出处清单**而非精研报告：436 条中仅 1 条实际回源原论文（RSI 综述），其余均为导航链接收录，未声称已读原文。
- 微信二级链接可能失效或改版；ID 取 sn 前 8 位仅供去重定位。
- 用户仅要求「检索文中提及的文献出处，作为阅读书库」，故走纯检索零代码流程；若日后要对某几条深读，按 `READING_LIBRARY.md` 纪律逐条回源补一手出处。
- 纯研究零代码零内核改动；不改判定态/权威哈希；判定权归用户。