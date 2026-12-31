# Catalog evidence records

See [papers.json](papers.json) for the catalog data.

These records document the level actually checked. Abstract verification is not a full-text review or a reproduction of results. A code link identifies the official implementation; its current default branch may differ from the paper's evaluated version. Years denote first arXiv submission where available, or the dated official source for a resource without a preprint.

Every catalog record resolves to a key in the [historical bibliography](manuscript-references-2026-12-03.md); membership does not imply that the work is discussed in the current text. Optional mechanism fields are shown only when recorded from a checked source. Their absence means not yet cataloged, not unsupported by the method.

[Evidence policy](evidence-policy.md) · [Scope](scope.md) · [Paper and domain navigation](README.md#read-by-domain)

<a id="yang2026programbench"></a>
## ProgramBench: Can Language Models Rebuild Programs From Scratch?

`yang2026programbench` · Software Engineering · `benchmark` · `core`

- **BibTeX key:** `yang2026programbench`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2605.03546
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Asks agents to rebuild software from reference executables and documentation, judging behavior using fuzzing-derived end-to-end tests.
- **中文说明：** 要求智能体根据参考可执行程序与文档重建软件，并以模糊测试生成的端到端测试评价行为。
- **Note:** Checked arXiv v1. Tests target observable program behavior without prescribing the implementation structure.
- **Representation:** Whole software codebases
- **Executor:** Rebuilt program and reference executable
- **Feedback:** Behavioral differences exposed by tests
- **Evaluation:** End-to-end behavioral test agreement
- **Sources checked:** [Source 1](https://arxiv.org/abs/2605.03546)

<a id="jain2025r2egym"></a>
## R2E-Gym: Procedural Environments and Hybrid Verifiers for Scaling Open-Weights SWE Agents

`jain2025r2egym` · Software Engineering · `method` · `core`

- **BibTeX key:** `jain2025r2egym`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2504.07164
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Builds executable repair tasks from commits and combines execution-based with execution-free verifiers for selecting software-agent solutions.
- **中文说明：** 从提交构造可执行修复任务，并结合执行型与非执行型验证器筛选软件智能体的解。
- **Note:** Checked arXiv v1 abstract. The abstract names the curated environment AgentGym; the paper title and catalog key retain R2E-Gym.
- **Representation:** Repository patches and synthesized tests
- **Executor:** Executable software task environments
- **Feedback:** Test-based and execution-free verifiers
- **Evaluation:** Repository repair and test-time candidate selection
- **Sources checked:** [Source 1](https://arxiv.org/abs/2504.07164)

<a id="miserendino2025swelancer"></a>
## SWE-Lancer: Can Frontier LLMs Earn $1 Million from Real-World Freelance Software Engineering?

`miserendino2025swelancer` · Software Engineering · `benchmark` · `core`

- **BibTeX key:** `miserendino2025swelancer`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2502.12115
- **Code:** https://github.com/openai/SWELancer-Benchmark
- **Summary:** Evaluates freelance software tasks through end-to-end tests and managerial proposal selection against historical decisions.
- **中文说明：** 通过端到端测试评测自由职业软件开发任务，并以历史决策评测管理者对实现方案的选择。
- **Note:** Checked arXiv v4. Independent engineering tasks are core code-generation evaluations; managerial proposal selection is a distinct task and must not be counted as executable patch generation.
- **Representation:** Code changes for independent engineering tasks
- **Executor:** Docker-based application environment
- **Feedback:** End-to-end test results
- **Evaluation:** Engineering-task success; separate managerial-choice accuracy
- **Sources checked:** [Source 1](https://arxiv.org/abs/2502.12115) · [Source 2](https://github.com/openai/SWELancer-Benchmark)

<a id="badertdinov2025rebench"></a>
## SWE-rebench: An Automated Pipeline for Task Collection and Decontaminated Evaluation of Software Engineering Agents

`badertdinov2025rebench` · Software Engineering · `benchmark` · `core`

- **BibTeX key:** `badertdinov2025rebench`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2505.20411
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Continuously collects interactive GitHub repair tasks to support training and evaluation with newly collected software-engineering instances.
- **中文说明：** 持续收集交互式 GitHub 修复任务，以新收集的软件工程实例支持训练与评测。
- **Note:** Checked arXiv v2. Fresh collection is a contamination-mitigation strategy; it does not prove that every evaluated model is contamination-free.
- **Representation:** Repository-level issue patches
- **Executor:** Interactive Python repository environments
- **Feedback:** Execution outcomes
- **Evaluation:** Issue-resolution rates on newly collected tasks
- **Sources checked:** [Source 1](https://arxiv.org/abs/2505.20411)

<a id="yang2025swesmith"></a>
## SWE-smith: Scaling Data for Software Engineering Agents

`yang2025swesmith` · Software Engineering · `method` · `core`

- **BibTeX key:** `yang2025swesmith`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2504.21798
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Constructs execution environments and synthesizes test-breaking repository modifications to scale training data for software engineering agents.
- **中文说明：** 构建执行环境并合成使已有测试失败的仓库修改，为软件工程智能体扩充训练数据。
- **Note:** Checked arXiv v2, the official project page, and the NeurIPS 2025 abstract. Dataset size and model scores are deliberately omitted from this catalog summary.
- **Representation:** Repository modifications and repair trajectories
- **Executor:** Repository-specific execution environments
- **Feedback:** Existing test failures
- **Evaluation:** Downstream repository-repair performance
- **Sources checked:** [Source 1](https://arxiv.org/abs/2504.21798) · [Source 2](https://swesmith.com/) · [Source 3](https://proceedings.nips.cc/paper_files/paper/2025/hash/8b86cf5ace600c48fd188efbb8dedec8-Abstract-Datasets_and_Benchmarks_Track.html)

<a id="xia2024agentless"></a>
## Agentless: Demystifying LLM-based Software Engineering Agents

`xia2024agentless` · Software Engineering · `method` · `core`

- **BibTeX key:** `xia2024agentless`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2407.01489
- **Code:** https://github.com/OpenAutoCoder/Agentless
- **Summary:** Solves repository issues through a staged pipeline of fault localization, patch generation, and patch validation.
- **中文说明：** 采用定位、修复和补丁验证三个阶段来解决代码仓库中的问题。
- **Note:** Execution-grounded staged method; core inclusion does not require autonomous iterative control.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2407.01489) · [Source 2](https://github.com/OpenAutoCoder/Agentless)

<a id="wang2024openhands"></a>
## OpenHands: An Open Platform for AI Software Developers as Generalist Agents

`wang2024openhands` · Software Engineering · `tool` · `core`

- **BibTeX key:** `wang2024openhands`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2407.16741
- **Code:** https://github.com/OpenHands/OpenHands
- **Summary:** Provides a platform for agents to write code, use command-line tools, browse the web, and execute programs in sandboxed environments.
- **中文说明：** 提供支持写代码、命令行操作、网页浏览及沙箱执行的软件智能体平台。
- **Note:** Spans software engineering and web use; classified by its software-development focus. The linked repository has evolved since the paper. Year follows first arXiv submission.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2407.16741) · [Source 2](https://github.com/OpenHands/OpenHands)

<a id="yang2024sweagent"></a>
## SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering

`yang2024sweagent` · Software Engineering · `method` · `core`

- **BibTeX key:** `yang2024sweagent`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2405.15793
- **Code:** https://github.com/SWE-agent/SWE-agent
- **Summary:** Uses an agent-computer interface for repository navigation, file editing, and program execution to solve software engineering tasks.
- **中文说明：** 通过为智能体设计的计算机接口，组合仓库导航、文件编辑和程序执行来完成软件工程任务。
- **Note:** Summary describes the SWE-agent paper; year follows its first arXiv submission.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2405.15793) · [Source 2](https://github.com/SWE-agent/SWE-agent)

<a id="pan2024swegym"></a>
## Training Software Engineering Agents and Verifiers with SWE-Gym

`pan2024swegym` · Software Engineering · `method` · `core`

- **BibTeX key:** `pan2024swegym`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2412.21139
- **Code:** https://github.com/SWE-Gym/SWE-Gym
- **Summary:** Trains repository-repair agents and trajectory verifiers using real software tasks with executable environments and unit tests.
- **中文说明：** 使用配有可执行环境和单元测试的真实软件任务，训练仓库修复智能体及轨迹验证器。
- **Note:** Checked arXiv v2 and the ICML 2025 abstract. The year is first preprint (2024); this is a training environment and learning method, not an independent test set.
- **Representation:** Repository patches and agent trajectories
- **Executor:** Python repository runtimes
- **Feedback:** Unit-test outcomes and learned trajectory verification
- **Evaluation:** Issue resolution and verifier-based candidate selection
- **Sources checked:** [Source 1](https://arxiv.org/abs/2412.21139) · [Source 2](https://proceedings.mlr.press/v267/pan25g.html) · [Source 3](https://github.com/SWE-Gym/SWE-Gym/blob/main/README.md) · [Source 4](https://github.com/SWE-Gym/SWE-Gym)

<a id="jimenez2024swebench"></a>
## SWE-bench: Can Language Models Resolve Real-World GitHub Issues?

`jimenez2024swebench` · Software Engineering · `benchmark` · `core`

- **BibTeX key:** `jimenez2024swebench`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2310.06770
- **Code:** https://github.com/SWE-bench/SWE-bench
- **Summary:** Benchmarks repository-level issue resolution by requiring models to modify existing codebases in response to real GitHub issues.
- **中文说明：** 以真实 GitHub 问题为输入，评测模型修改现有代码仓库并解决问题的能力。
- **Note:** Year follows the first arXiv submission in 2023; the existing bibliography key is retained despite containing 2024.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2310.06770) · [Source 2](https://github.com/SWE-bench/SWE-bench)

<a id="yang2026clianything"></a>
## CLI-Anything: Towards Agent-Native Computer Use

`yang2026clianything` · Web Applications & Software Operation · `tool` · `core`

- **BibTeX key:** `yang2026clianything`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2606.03854
- **Code:** https://github.com/HKUDS/CLI-Anything
- **Summary:** Builds command-line harnesses around existing applications to expose structured state and programmatic control for agents.
- **中文说明：** 为现有应用构建命令行执行接口，向智能体提供结构化状态与程序化控制。
- **Note:** Checked arXiv v1 and the official repository. Classified as supporting infrastructure; its interface design alone does not establish a benchmarked agent capability gain.
- **Representation:** Generated CLI harnesses and structured commands
- **Executor:** Existing software backends
- **Feedback:** Machine-readable state and execution results
- **Evaluation:** Application-specific functional validation
- **Sources checked:** [Source 1](https://arxiv.org/abs/2606.03854) · [Source 2](https://github.com/HKUDS/CLI-Anything)

<a id="yang2025ui2coden"></a>
## UI2Code^N: UI-to-Code Generation as Interactive Visual Optimization

`yang2025ui2coden` · Web Applications & Software Operation · `method` · `core`

- **BibTeX key:** `yang2025ui2coden`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2511.08195
- **Code:** https://github.com/zai-org/UI2Code_N
- **Summary:** Optimizes frontend generation through rendered visual feedback and relative-ranking reinforcement learning for drafting, polishing, and editing interfaces.
- **中文说明：** 通过渲染视觉反馈和相对排序强化学习优化前端生成，覆盖界面起草、润色与编辑。
- **Note:** Checked arXiv v4 (2026-06-10). The 2025 year denotes first submission, while the summary describes that checked revision.
- **Representation:** Frontend interface code
- **Executor:** Web renderer
- **Feedback:** Rendered candidate rankings and visual feedback
- **Evaluation:** UI drafting, polishing, and editing
- **Sources checked:** [Source 1](https://arxiv.org/abs/2511.08195) · [Source 2](https://github.com/zai-org/UI2Code_N)

<a id="lu2025webgenbench"></a>
## WebGen-Bench: Evaluating LLMs on Generating Interactive and Functional Websites from Scratch

`lu2025webgenbench` · Web Applications & Software Operation · `benchmark` · `core`

- **BibTeX key:** `lu2025webgenbench`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2505.03733
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Evaluates multi-file website generation from instructions using browser-executed functional tests with specified expected outcomes.
- **中文说明：** 评测按指令从零生成多文件网站，并通过网页导航智能体执行功能测试和比对预期结果。
- **Note:** Browser interaction is used to test generated applications; the core task is website code generation.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2505.03733)

<a id="trivedi2024appworld"></a>
## AppWorld: A Controllable World of Apps and People for Benchmarking Interactive Coding Agents

`trivedi2024appworld` · Web Applications & Software Operation · `benchmark` · `core`

- **BibTeX key:** `trivedi2024appworld`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2407.18901
- **Code:** https://github.com/StonyBrookNLP/appworld
- **Summary:** Tests code-generating agents on tasks spanning simulated applications, API calls, control flow, and state-based checks for unintended changes.
- **中文说明：** 在模拟应用环境中评测智能体生成代码、编排 API 与控制流程，并用状态测试检查任务结果及意外改动。
- **Note:** Added beyond the supplied bibliography to cover programmatic software operation; interactive code generation is explicit in the abstract.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2407.18901) · [Source 2](https://github.com/StonyBrookNLP/appworld)

<a id="si2024design2code"></a>
## Design2Code: Benchmarking Multimodal Code Generation for Automated Front-End Engineering

`si2024design2code` · Web Applications & Software Operation · `benchmark` · `core`

- **BibTeX key:** `si2024design2code`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2403.03163
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Benchmarks screenshot-to-webpage code generation by comparing rendered implementations with visual references and human judgments.
- **中文说明：** 评测从网页截图生成前端代码，并结合渲染结果的自动指标与人工判断检查视觉还原。
- **Note:** Visual inverse task. Year follows first arXiv submission, not the later venue year.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2403.03163)

<a id="wang2024codeact"></a>
## Executable Code Actions Elicit Better LLM Agents

`wang2024codeact` · Web Applications & Software Operation · `method` · `core`

- **BibTeX key:** `wang2024codeact`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2402.01030
- **Code:** https://github.com/xingyaoww/code-act
- **Summary:** Uses executable Python as a compositional action space, revising tool-use programs through interpreter observations in multi-turn interactions.
- **中文说明：** 以可执行 Python 作为可组合的动作空间，在多轮交互中依据解释器观察修订工具使用程序。
- **Note:** Checked arXiv v4. Assigned to software operation for its executable action interface; the method is relevant across several domains.
- **Representation:** Python code actions
- **Executor:** Python interpreter and external tools
- **Feedback:** Execution observations across turns
- **Evaluation:** Tool-use task success
- **Sources checked:** [Source 1](https://arxiv.org/abs/2402.01030) · [Source 2](https://github.com/xingyaoww/code-act)

<a id="xiao2024interaction2code"></a>
## Interaction2Code: Benchmarking MLLM-based Interactive Webpage Code Generation from Interactive Prototyping

`xiao2024interaction2code` · Web Applications & Software Operation · `benchmark` · `core`

- **BibTeX key:** `xiao2024interaction2code`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2411.03292
- **Code:** https://github.com/WebPAI/Interaction2Code
- **Summary:** Benchmarks generation of interactive webpage code from prototypes, assessing both visual reproduction and dynamic interactions.
- **中文说明：** 评测从交互原型生成网页代码，将动态交互能力纳入网页生成评价。
- **Note:** Year follows first arXiv submission in 2024; the checked abstract includes later revisions.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2411.03292) · [Source 2](https://github.com/WebPAI/Interaction2Code)

<a id="li2024sketch2code"></a>
## Sketch2Code: Evaluating Vision-Language Models for Interactive Web Design Prototyping

`li2024sketch2code` · Web Applications & Software Operation · `benchmark` · `core`

- **BibTeX key:** `li2024sketch2code`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2410.16232
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Evaluates sketch-to-webpage prototyping, including iterative refinement through simulated user feedback and clarification questions.
- **中文说明：** 评测从草图生成网页原型，并通过模拟用户反馈和澄清问题考察交互式改进。
- **Note:** Interactive evaluation uses a simulated user.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2410.16232)

<a id="laurencon2024websight"></a>
## Unlocking the conversion of Web Screenshots into HTML Code with the WebSight Dataset

`laurencon2024websight` · Web Applications & Software Operation · `dataset` · `core`

- **BibTeX key:** `laurencon2024websight`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2403.09029
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Creates paired synthetic HTML and screenshots for training vision-language models to translate webpage images into executable markup.
- **中文说明：** 构建合成 HTML 与截图配对数据，用于训练视觉语言模型将网页图像转为可执行标记。
- **Note:** Checked arXiv v1 and the author-maintained Hugging Face article. This is primarily a training dataset, not a held-out interaction benchmark.
- **Representation:** HTML with styling
- **Executor:** Webpage renderer
- **Feedback:** Paired screenshot supervision
- **Evaluation:** Screenshot-to-HTML generation
- **Sources checked:** [Source 1](https://arxiv.org/abs/2403.09029) · [Source 2](https://huggingface.co/blog/websight)

<a id="tian2026redeck"></a>
## ReDeck: Step-Level Render-Grounded Refinement for Document-to-Slide Generation

`tian2026redeck` · Documents, Design & Data Expression · `method` · `core`

- **BibTeX key:** `tian2026redeck`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2609.00194
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Refines slide decks through atomic edits, renderer observations, adaptive criticism, and final layout checks.
- **中文说明：** 通过原子编辑、渲染器观察、自适应评审及最终布局检查，逐步修订幻灯片。
- **Note:** Checked arXiv v2 abstract and inspected Section 3.1. Atomic edits operate on HTML/CSS or structured presentation objects; the contribution is feedback timing and granularity, not universal use of source-code patches.
- **Representation:** Atomic edits to HTML/CSS or structured presentation objects
- **Executor:** Browser rendering or presentation-object rendering
- **Feedback:** Step-level spatial observations and turn-level critique
- **Evaluation:** Content fidelity, spatial correctness, and design quality
- **Sources checked:** [Source 1](https://arxiv.org/abs/2609.00194) · [Source 2](https://arxiv.org/html/2609.00194v2)

<a id="yang2025omnisvg"></a>
## OmniSVG: A Unified Scalable Vector Graphics Generation Model

`yang2025omnisvg` · Documents, Design & Data Expression · `method` · `core`

- **BibTeX key:** `yang2025omnisvg`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2504.06263
- **Code:** https://github.com/OmniSVG/OmniSVG
- **Summary:** Tokenizes SVG commands and coordinates for multimodal vector generation and introduces paired assets with a conditional-generation evaluation protocol.
- **中文说明：** 将 SVG 命令与坐标离散化以实现多模态矢量图生成，并提供配套数据与条件生成评测协议。
- **Note:** Checked arXiv v3 and the official project page. Tokenized structure is the generated representation; exact recovery of editable design intent is not established by image quality alone.
- **Representation:** Tokenized SVG commands and coordinates
- **Executor:** SVG renderer
- **Feedback:** Multimodal paired training data
- **Evaluation:** Conditional vector-graphics generation
- **Sources checked:** [Source 1](https://arxiv.org/abs/2504.06263) · [Source 2](https://omnisvg.github.io/) · [Source 3](https://github.com/OmniSVG/OmniSVG)

<a id="pang2025paper2poster"></a>
## Paper2Poster: Towards Multimodal Poster Automation from Scientific Papers

`pang2025paper2poster` · Documents, Design & Data Expression · `method` · `core`

- **BibTeX key:** `pang2025paper2poster`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2505.21497
- **Code:** https://github.com/Paper2Poster/Paper2Poster
- **Summary:** Plans poster layouts from scientific papers and refines executable rendering code with visual feedback to produce editable presentation-format posters.
- **中文说明：** 从科研论文规划海报布局，以视觉反馈修订可执行渲染代码，生成可编辑的演示文稿格式海报。
- **Note:** Checked arXiv v2. The work contributes both PosterAgent and a benchmark; it is counted once under its generation method.
- **Representation:** Poster layout and rendering code
- **Executor:** Presentation renderer
- **Feedback:** Panel-level visual critique
- **Evaluation:** Visual quality, textual coherence, content delivery, and holistic judging
- **Sources checked:** [Source 1](https://arxiv.org/abs/2505.21497) · [Source 2](https://github.com/Paper2Poster/Paper2Poster)

<a id="zheng2025pptagent"></a>
## PPTAgent: Generating and Evaluating Presentations Beyond Text-to-Slides

`zheng2025pptagent` · Documents, Design & Data Expression · `method` · `core`

- **BibTeX key:** `zheng2025pptagent`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2501.03936
- **Code:** https://github.com/icip-cas/PPTAgent
- **Summary:** Analyzes reference presentations, plans outlines, and generates slide-editing actions, with evaluation of content, design, and coherence.
- **中文说明：** 分析参考演示文稿后规划大纲并生成幻灯片编辑操作，同时评价内容、设计与连贯性。
- **Note:** Uses structured slide-editing actions; the official repository also hosts later PPTAgent variants.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2501.03936) · [Source 2](https://github.com/icip-cas/PPTAgent)

<a id="xing2025reasonsvg"></a>
## Reason-SVG: Enhancing Structured Reasoning for Vector Graphics Generation with Reinforcement Learning

`xing2025reasonsvg` · Documents, Design & Data Expression · `method` · `core`

- **BibTeX key:** `xing2025reasonsvg`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2505.24499
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Trains models to generate SVG with design rationales using supervised learning and rewards for structure, semantics, and rendered quality.
- **中文说明：** 通过监督学习及结构、语义和渲染质量奖励，训练模型同时生成 SVG 与设计理由。
- **Note:** Checked arXiv v2. The summary concerns the reported Drawing-with-Thought training recipe, not an independently verified guarantee of rationale faithfulness.
- **Representation:** SVG code with design rationales
- **Executor:** SVG renderer
- **Feedback:** Hybrid structural, semantic, and visual rewards
- **Evaluation:** Structural validity and visual/semantic generation quality
- **Sources checked:** [Source 1](https://arxiv.org/abs/2505.24499)

<a id="yang2024chartmimic"></a>
## ChartMimic: Evaluating LMM's Cross-Modal Reasoning Capability via Chart-to-Code Generation

`yang2024chartmimic` · Documents, Design & Data Expression · `benchmark` · `core`

- **BibTeX key:** `yang2024chartmimic`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2406.09961
- **Code:** https://github.com/ChartMimic/ChartMimic
- **Summary:** Evaluates chart-to-code generation from chart images and instructions through checks on generated code and rendered charts.
- **中文说明：** 以图表图像和文字要求为输入，结合代码与渲染图表的多层评价检查图表程序生成。
- **Note:** Year follows first arXiv submission, not the later venue year.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2406.09961) · [Source 2](https://github.com/ChartMimic/ChartMimic)

<a id="belouadi2024detikzify"></a>
## DeTikZify: Synthesizing Graphics Programs for Scientific Figures and Sketches with TikZ

`belouadi2024detikzify` · Documents, Design & Data Expression · `method` · `core`

- **BibTeX key:** `belouadi2024detikzify`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2405.15306
- **Code:** https://github.com/potamides/DeTikZify
- **Summary:** Synthesizes TikZ programs from figures or sketches and refines generated graphics through Monte Carlo tree search.
- **中文说明：** 从现有图形或草图合成 TikZ 图形程序，并利用蒙特卡洛树搜索迭代改进输出。
- **Note:** Inverse graphics-program synthesis; supports both existing-figure and sketch inputs.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2405.15306) · [Source 2](https://github.com/potamides/DeTikZify)

<a id="yang2024matplotagent"></a>
## MatPlotAgent: Method and Evaluation for LLM-Based Agentic Scientific Data Visualization

`yang2024matplotagent` · Documents, Design & Data Expression · `method` · `core`

- **BibTeX key:** `yang2024matplotagent`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2402.11453
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Combines query understanding, plotting-code generation, iterative debugging, and visual feedback to automate scientific data visualization.
- **中文说明：** 通过需求理解、绘图代码生成、迭代调试和视觉反馈自动完成科学数据可视化。
- **Note:** Placed under documents and data by its visualization output; overlaps scientific workflows.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2402.11453)

<a id="wu2024plot2code"></a>
## Plot2Code: A Comprehensive Benchmark for Evaluating Multi-modal Large Language Models in Code Generation from Scientific Plots

`wu2024plot2code` · Documents, Design & Data Expression · `benchmark` · `core`

- **BibTeX key:** `wu2024plot2code`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2405.07990
- **Code:** https://github.com/TencentARC/Plot2Code
- **Summary:** Evaluates generated plotting code through execution, rendered text matching, and visual judgments against reference scientific plots.
- **中文说明：** 针对参考科研图，通过代码执行、渲染文字匹配和视觉判断评测生成的绘图代码。
- **Note:** Checked the first arXiv version, official repository, and NAACL 2025 paper page. The conference version expands the corpus; counts must be version-specific.
- **Representation:** Plotting programs
- **Executor:** Python/R plotting libraries in the reported versions
- **Feedback:** Reference images and textual instructions
- **Evaluation:** Execution success, text match, and rendered visual quality
- **Sources checked:** [Source 1](https://arxiv.org/abs/2405.07990) · [Source 2](https://aclanthology.org/2025.findings-naacl.164/) · [Source 3](https://github.com/TencentARC/Plot2Code/blob/main/README.md) · [Source 4](https://github.com/TencentARC/Plot2Code)

<a id="belouadi2023automatikz"></a>
## AutomaTikZ: Text-Guided Synthesis of Scientific Vector Graphics with TikZ

`belouadi2023automatikz` · Documents, Design & Data Expression · `method` · `core`

- **BibTeX key:** `belouadi2023automatikz`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2310.00367
- **Code:** https://github.com/potamides/AutomaTikZ
- **Summary:** Learns caption-conditioned TikZ programs from paired drawings and captions, using language and multimodal models to synthesize scientific figures.
- **中文说明：** 利用图形与说明配对数据学习以文本为条件的 TikZ 程序，通过语言和多模态模型合成科研图。
- **Note:** Checked arXiv v2. TikZ is the executable intermediate; the catalog year is the first 2023 preprint rather than the ICLR 2024 venue year.
- **Representation:** TikZ graphics programs
- **Executor:** LaTeX/TikZ compiler
- **Feedback:** Paired figure-caption supervision
- **Evaluation:** Rendered figure similarity and text-image alignment
- **Sources checked:** [Source 1](https://arxiv.org/abs/2310.00367) · [Source 2](https://github.com/potamides/AutomaTikZ)

<a id="rodriguez2023starvector"></a>
## StarVector: Generating Scalable Vector Graphics Code from Images and Text

`rodriguez2023starvector` · Documents, Design & Data Expression · `method` · `core`

- **BibTeX key:** `rodriguez2023starvector`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2312.11556
- **Code:** https://github.com/joanrod/star-vector
- **Summary:** Generates SVG code from visual and textual inputs using semantic understanding and native vector graphics primitives.
- **中文说明：** 从图像或文本生成 SVG 代码，利用语义理解选择并组合矢量图形原语。
- **Note:** Year follows the first arXiv submission in 2023; the checked abstract includes later revisions.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2312.11556) · [Source 2](https://github.com/joanrod/star-vector)

<a id="kim2026decomposer"></a>
## Decomposer: Learning to Decompile Symbolic Music to Programs

`kim2026decomposer` · Audio & Video · `method` · `core`

- **BibTeX key:** `kim2026decomposer`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2607.01849
- **Code:** https://github.com/elianakim/Decomposer
- **Summary:** Recovers editable Strudel programs from MIDI using supervised training and reinforcement rewards for reconstruction fidelity and code readability.
- **中文说明：** 从 MIDI 恢复可编辑的 Strudel 音乐程序，并结合监督学习与强化学习兼顾重建保真度和代码可读性。
- **Note:** The central task is symbolic MIDI-to-program decompilation. Audio-to-code demonstrations use a separate transcription stage.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2607.01849) · [Source 2](https://yewon-kim.com/decomposer/) · [Source 3](https://github.com/elianakim/Decomposer)

<a id="jiang2026manimagent"></a>
## ManimAgent: Self-Evolving Multimodal Agents for Visual Education

`jiang2026manimagent` · Audio & Video · `method` · `core`

- **BibTeX key:** `jiang2026manimagent`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2606.30296
- **Code:** https://github.com/jwj1342/Paper2Manim
- **Summary:** Generates Manim animations while accumulating separate success and failure memories from visual reflection across tasks without updating model weights.
- **中文说明：** 生成 Manim 动画，并在不更新模型权重的情况下，从跨任务视觉反思中分别积累成功经验与失败记忆。
- **Note:** Checked arXiv v3 (2026-10-22), project page, and repository. The summary follows the dual-channel episodic-memory revision, not only generic within-task reflection.
- **Representation:** Python Manim programs
- **Executor:** Manim renderer
- **Feedback:** Keyframe visual scores, reflection, and episodic memory
- **Evaluation:** Human animation success/quality and reflection effort
- **Sources checked:** [Source 1](https://arxiv.org/abs/2606.30296) · [Source 2](https://manimagent.github.io/) · [Source 3](https://github.com/jwj1342/Paper2Manim)

<a id="chen2026vibeprevisbench"></a>
## VibePrevisBench: Evaluating Agentic Coding for 4D Scene Generation in Blender

`chen2026vibeprevisbench` · Audio & Video · `benchmark` · `core`

- **BibTeX key:** `chen2026vibeprevisbench`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2611.15789
- **Code:** https://github.com/vibeprevisbench/vibeprevisbench
- **Summary:** Evaluates executable Blender scenes and rendered proxy videos with complementary rule-based scene checks and visual screen checks.
- **中文说明：** 针对可执行 Blender 时空场景及其预演视频，结合规则化场景检查与视觉画面检查进行评测。
- **Note:** Cross-domain with 3D scene generation: the evaluated deliverables are executable 4D scenes and graybox proxy videos, not photorealistic video synthesis alone.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2611.15789) · [Source 2](https://vibeprevisbench.github.io/) · [Source 3](https://github.com/vibeprevisbench/vibeprevisbench)

<a id="diao2026vibevideobench"></a>
## VibeVideoBench: Evaluating Multimodal Agents on Code-Driven Video Generation

`diao2026vibevideobench` · Audio & Video · `benchmark` · `core`

- **BibTeX key:** `diao2026vibevideobench`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2610.35864
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Evaluates agents producing videos with sound through code, combining delivery checks, task-specific requirements, and visual quality judgments.
- **中文说明：** 评测智能体通过代码制作带声音视频的能力，分别检查交付规格、任务要求和视频质量。
- **Note:** The benchmark sandbox excludes image and video generation models; delivery completion is distinct from quality conditional on delivery.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2610.35864)

<a id="wang2026videocoder"></a>
## Video-Coder: Reinforcing Agentic Coding for Video Generation

`wang2026videocoder` · Audio & Video · `method` · `core`

- **BibTeX key:** `wang2026videocoder`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2611.09894
- **Code:** https://github.com/CYWang735/Video-Coder
- **Summary:** Trains coding agents with execution and video rewards to build dynamic Blender scenes that guide downstream video generation.
- **中文说明：** 利用执行反馈和视频奖励训练编码智能体，生成动态 Blender 场景，为后续视频生成提供结构与运动条件。
- **Note:** Hybrid pipeline: code renders a draft scene video, and a downstream video model generates the final appearance.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2611.09894) · [Source 2](https://github.com/CYWang735/Video-Coder)

<a id="li2026videococo"></a>
## VideoCoCo: Code-as-CoT for Physically-Consistent Video Generation via an Agentic Dual-Engine System

`li2026videococo` · Audio & Video · `method` · `core`

- **BibTeX key:** `li2026videococo`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2607.27380
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Generates executable Blender scene dynamics, renders a spatiotemporal draft, and applies a conditioned video model for visual realization.
- **中文说明：** 生成可执行的 Blender 场景动态并渲染时空草稿，再用条件视频模型实现最终视觉外观。
- **Note:** Checked arXiv v2. This is a hybrid code-plus-video-model pipeline; deterministic scene control does not by itself guarantee downstream video fidelity.
- **Representation:** Executable Blender scene and motion programs
- **Executor:** Blender followed by a generative video editor
- **Feedback:** Draft-instruction-target supervision
- **Evaluation:** Physical consistency and video quality
- **Sources checked:** [Source 1](https://arxiv.org/abs/2607.27380)

<a id="hou2026worlddraft"></a>
## WorldDraft: If Code Builds the World, Can Video Models Just Render It?

`hou2026worlddraft` · Audio & Video · `benchmark` · `context`

- **BibTeX key:** `hou2026worlddraft`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2611.16217
- **Code:** https://github.com/KevinHuge/WorldDraft
- **Summary:** Tests whether video renderers preserve programmatic world dynamics and realize requested appearance under controlled draft conditions.
- **中文说明：** 在受控程序场景草稿下，检验视频渲染模型能否同时保留指定世界动态并实现目标外观。
- **Note:** Context benchmark for draft-to-video rendering: evaluates whether a downstream video generator preserves program-defined world dynamics and realizes requested appearance. It does not measure coding-agent construction of the scene program or end-to-end coding-agent ability. The paper also proposes WorldDraft-Primer.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2611.16217) · [Source 2](https://haroldchen19.github.io/WorldDraft-site/) · [Source 3](https://github.com/KevinHuge/WorldDraft)

<a id="chen2025code2video"></a>
## Code2Video: A Code-centric Paradigm for Educational Video Generation

`chen2025code2video` · Audio & Video · `method` · `core`

- **BibTeX key:** `chen2025code2video`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2510.01174
- **Code:** https://github.com/showlab/Code2Video
- **Summary:** Coordinates planning, Python animation generation, and visual critique to produce educational videos through executable Manim code.
- **中文说明：** 通过规划、Python 动画代码生成和视觉评议三个环节，使用可执行 Manim 程序制作教学视频。
- **Note:** Educational video generation; the paper also introduces the MMMC benchmark. Year denotes the first arXiv submission.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2510.01174) · [Source 2](https://github.com/showlab/Code2Video)

<a id="ku2025tea"></a>
## TheoremExplainAgent: Towards Video-based Multimodal Explanations for LLM Theorem Understanding

`ku2025tea` · Audio & Video · `method` · `core`

- **BibTeX key:** `ku2025tea`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2502.19400
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Plans and generates theorem-explanation videos through Manim animations, accompanied by a benchmark for multimodal mathematical explanations.
- **中文说明：** 通过规划和 Manim 动画生成定理讲解视频，并提供多模态数学解释评测基准。
- **Note:** Checked arXiv v2. The method and its accompanying TheoremExplainBench are counted as one record; visual explanation quality is distinct from theorem-proof validity.
- **Representation:** Manim animation programs
- **Executor:** Manim animation renderer
- **Feedback:** Agentic planning and evaluation of video explanations
- **Evaluation:** Explanation quality and visual layout
- **Sources checked:** [Source 1](https://arxiv.org/abs/2502.19400)

<a id="yuan2024chatmusician"></a>
## ChatMusician: Understanding and Generating Music Intrinsically with LLM

`yuan2024chatmusician` · Audio & Video · `method` · `core`

- **BibTeX key:** `yuan2024chatmusician`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2402.16153
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Adapts a language model to ABC notation for text-conditioned symbolic music composition and music understanding.
- **中文说明：** 使语言模型学习 ABC 记谱表示，用于文本条件下的符号音乐创作与音乐理解。
- **Note:** Checked arXiv v1. Included for renderable symbolic music notation; this does not imply direct waveform synthesis or general-purpose program execution.
- **Representation:** ABC music notation
- **Executor:** Symbolic music rendering pipeline
- **Feedback:** Music-language pretraining and fine-tuning
- **Evaluation:** Music composition and music-theory understanding
- **Sources checked:** [Source 1](https://arxiv.org/abs/2402.16153)

<a id="zhang2026benchcad"></a>
## BenchCAD: A Comprehensive, Industry-Standard Benchmark for Programmatic CAD

`zhang2026benchcad` · CAD and 3D design · `benchmark` · `core`

- **BibTeX key:** `zhang2026benchcad`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2605.10865
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Evaluates CAD perception, program understanding, image-to-code generation, and instruction-guided editing using execution-verified industrial CadQuery designs.
- **中文说明：** 基于经过执行验证的工业零件 CadQuery 设计，评测 CAD 感知、程序理解、图像到代码生成和指令编辑。
- **Note:** Includes both understanding and generation tasks. The paper title's industry-standard wording is not a claim of external standards certification.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2605.10865)

<a id="lu2026cadforge"></a>
## CADForge: Agentic Single-View CAD Reconstruction with Explicit Geometry Reasoning

`lu2026cadforge` · CAD and 3D design · `method` · `core`

- **BibTeX key:** `lu2026cadforge`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2610.04262
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Decomposes a single image into CAD components, reasons about geometry, and refines executable CadQuery programs through review and reusable experience.
- **中文说明：** 将单张图像分解为 CAD 部件，推理几何关系，并通过审查及可复用经验修订可执行 CadQuery 程序。
- **Note:** Checked arXiv v1. Image reconstruction is underdetermined; reported reconstruction fidelity does not establish recovery of the original design history.
- **Representation:** Component-wise CadQuery programs
- **Executor:** CadQuery geometry kernel
- **Feedback:** Geometry review and targeted corrections
- **Evaluation:** Reconstruction fidelity and perceptual quality
- **Sources checked:** [Source 1](https://arxiv.org/abs/2610.04262)

<a id="barkley2026cadsmith"></a>
## CADSmith: Multi-Agent CAD Generation with Programmatic Geometric Validation

`barkley2026cadsmith` · CAD and 3D design · `method` · `core`

- **BibTeX key:** `barkley2026cadsmith`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2603.26512
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Refines generated CadQuery programs through execution repair, kernel-based geometric measurements, and independent visual assessment.
- **中文说明：** 结合执行错误修复、几何内核测量和独立视觉评估，迭代改进生成的 CadQuery 程序。
- **Note:** Separates execution validity from dimensional and geometric correctness; abstract verification does not establish general manufacturing readiness.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2603.26512)

<a id="yang2026intent2cad"></a>
## Intent2CAD: How Semantic-Parametric Supervision Shapes Text-to-CAD Generation

`yang2026intent2cad` · CAD and 3D design · `method` · `core`

- **BibTeX key:** `yang2026intent2cad`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2611.03449
- **Code:** https://github.com/JinboYang94/Intent2CAD
- **Summary:** Lifts CAD traces into semantically structured CadQuery programs and studies how parameter relations affect generation and intent-preserving edits.
- **中文说明：** 将 CAD 构造轨迹提升为具有语义结构的 CadQuery 程序，研究参数关系对生成及保持意图的编辑的影响。
- **Note:** Checked arXiv v1 and official repository. Design intent is operationalized through recoverable semantic features, parameters, and lightweight relations.
- **Representation:** Semantically lifted CadQuery programs and parametric relations
- **Executor:** CadQuery geometry kernel
- **Feedback:** Supervision at different representation granularities
- **Evaluation:** Generation reliability and relation-aware editing
- **Sources checked:** [Source 1](https://arxiv.org/abs/2611.03449) · [Source 2](https://github.com/JinboYang94/Intent2CAD)

<a id="mallis2026cadtests"></a>
## Text-to-CAD Evaluation with CADTests

`mallis2026cadtests` · CAD and 3D design · `benchmark` · `core`

- **BibTeX key:** `mallis2026cadtests`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2605.07807
- **Code:** https://github.com/dimitrismallis/CADTestBench
- **Summary:** Evaluates generated CAD models using executable tests for prompt-specified geometry and topology rather than only similarity to a reference shape.
- **中文说明：** 使用可执行测试检查生成 CAD 模型是否满足提示中的几何和拓扑要求，而不只比较参考形状相似性。
- **Note:** Checked arXiv v2 (2026-11-24) and official repository. CADTestBench is the benchmark; CADTests are requirement-linked tests, and test completeness still bounds coverage.
- **Representation:** Generated CAD models with executable validation predicates
- **Executor:** CAD kernel and Python test harness
- **Feedback:** Requirement-linked test outcomes
- **Evaluation:** Geometric and topological requirement satisfaction
- **Sources checked:** [Source 1](https://arxiv.org/abs/2605.07807) · [Source 2](https://github.com/dimitrismallis/CADTestBench)

<a id="huang2024blenderalchemy"></a>
## BlenderAlchemy: Editing 3D Graphics with Vision-Language Models

`huang2024blenderalchemy` · CAD and 3D design · `method` · `core`

- **BibTeX key:** `huang2024blenderalchemy`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2404.17672
- **Code:** https://github.com/ianhuang0630/BlenderAlchemyOfficial
- **Summary:** Searches over Blender script edits using a vision-based edit generator and state evaluator, optionally grounded by generated reference images.
- **中文说明：** 通过视觉编辑生成器和状态评估器搜索 Blender 脚本修改，并可用生成的参考图像辅助表达设计意图。
- **Note:** Edits existing Blender projects, including procedural materials, geometry, and lighting; this is not solely scene generation from scratch.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2404.17672) · [Source 2](https://github.com/ianhuang0630/BlenderAlchemyOfficial)

<a id="rukhovich2024cadrecode"></a>
## CAD-Recode: Reverse Engineering CAD Code from Point Clouds

`rukhovich2024cadrecode` · CAD and 3D design · `method` · `core`

- **BibTeX key:** `rukhovich2024cadrecode`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2412.14042
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Translates point clouds into executable Python sketch-extrude programs using a point-cloud projector and a pretrained language-model decoder.
- **中文说明：** 通过点云投影模块和预训练语言模型解码器，将点云转换成可执行的 Python 草图拉伸程序。
- **Note:** Point-cloud-to-program reverse engineering; year follows its December 2024 first arXiv submission.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2412.14042)

<a id="alrashedy2024cadcodeverify"></a>
## Generating CAD Code with Vision-Language Models for 3D Designs

`alrashedy2024cadcodeverify` · CAD and 3D design · `method` · `core`

- **BibTeX key:** `alrashedy2024cadcodeverify`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2410.05340
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Checks rendered CAD objects using vision-language validation questions and revises their generating scripts to address detected deviations.
- **中文说明：** 用视觉语言验证问题检查渲染的 CAD 物体，并修订生成脚本以纠正发现的偏差。
- **Note:** Checked arXiv v2. CADCodeVerify is the method name and CADPrompt is its evaluation resource; visual questioning is not a geometric proof.
- **Representation:** CAD scripting code
- **Executor:** CAD execution and 3D rendering
- **Feedback:** Vision-language questions and corrective feedback
- **Evaluation:** Compilation success and geometric/rendered agreement
- **Sources checked:** [Source 1](https://arxiv.org/abs/2410.05340)

<a id="khan2024text2cad"></a>
## Text2CAD: Generating Sequential CAD Models from Beginner-to-Expert Level Text Prompts

`khan2024text2cad` · CAD and 3D design · `method` · `core`

- **BibTeX key:** `khan2024text2cad`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2409.17106
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Generates parametric CAD sequences from natural-language instructions and creates multilevel textual annotations for CAD construction data.
- **中文说明：** 从自然语言指令生成参数化 CAD 序列，并为 CAD 构造数据建立不同详细程度的文本标注。
- **Note:** Produces structured parametric CAD operation sequences rather than unrestricted general-purpose source code; it is not an interactive coding agent.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2409.17106)

<a id="sun20233dgpt"></a>
## 3D-GPT: Procedural 3D Modeling with Large Language Models

`sun20233dgpt` · CAD and 3D design · `method` · `core`

- **BibTeX key:** `sun20233dgpt`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2310.12945
- **Code:** https://github.com/Chuny1/3DGPT
- **Summary:** Uses collaborating language-model agents to interpret scene instructions and parameterize procedural 3D generation integrated with Blender.
- **中文说明：** 通过协作语言模型智能体理解场景指令，并为与 Blender 集成的程序化三维生成设置参数。
- **Note:** Checked arXiv v2 and the official project page. Capabilities depend on the available procedural-generation functions and parameters.
- **Representation:** Procedural-generation code and parameters
- **Executor:** Blender procedural scene system
- **Feedback:** Instruction refinement and scene generation
- **Evaluation:** Instruction-following 3D scene generation
- **Sources checked:** [Source 1](https://arxiv.org/abs/2310.12945) · [Source 2](https://chuny1.github.io/3DGPT/3dgpt.html) · [Source 3](https://github.com/Chuny1/3DGPT)

<a id="wu2021deepcad"></a>
## DeepCAD: A Deep Generative Network for Computer-Aided Design Models

`wu2021deepcad` · CAD and 3D design · `method` · `core`

- **BibTeX key:** `wu2021deepcad`
- **First source year:** 2021
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2105.09492
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Models CAD construction as operation sequences with a Transformer and provides paired shapes and construction sequences.
- **中文说明：** 以 Transformer 建模 CAD 操作序列，并提供三维形状与构造序列配对的数据集。
- **Note:** Foundational CAD construction-sequence generation. It is in scope as executable CAD program generation; an LLM or an interactive agent is not required.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2105.09492)

<a id="wu2026code2games"></a>
## Code2Games: Enabling Coding Agents for Gaming World Generation

`wu2026code2games` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `wu2026code2games`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2610.05033
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Coordinates scene and gameplay programs, then repairs Unreal Engine adaptation using compilation, runtime, and gameplay-test feedback.
- **中文说明：** 协同生成场景与玩法程序，再利用编译、运行及玩法测试反馈修复向 Unreal Engine 的适配。
- **Note:** Checked arXiv v1. The method includes an accompanying fixed-prompt benchmark; this record is counted once as a method.
- **Representation:** Scene programs and executable gameplay logic
- **Executor:** Blender and Unreal Engine 5
- **Feedback:** Compiler diagnostics, runtime observations, gameplay tests
- **Evaluation:** Visual, interaction, artifact, and playable-game quality
- **Sources checked:** [Source 1](https://arxiv.org/abs/2610.05033)

<a id="liu2024rlgpt"></a>
## RL-GPT: Integrating Reinforcement Learning and Code-as-policy

`liu2024rlgpt` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `liu2024rlgpt`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2402.19299
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Combines code-based high-level planning with reinforcement learning for lower-level control through a hierarchical agent framework.
- **中文说明：** 通过层次化智能体框架，将代码形式的高层规划与用于底层控制的强化学习相结合。
- **Note:** Checked arXiv v1. The evaluation concerns Minecraft/MineDojo; successful game control does not establish transfer to physical robots.
- **Representation:** High-level code policies with learned low-level actions
- **Executor:** Minecraft/MineDojo environment
- **Feedback:** Interaction and reinforcement-learning feedback
- **Evaluation:** Game-task accomplishment and efficiency
- **Sources checked:** [Source 1](https://arxiv.org/abs/2402.19299)

<a id="tang2024worldcoder"></a>
## WorldCoder, a Model-Based LLM Agent: Building World Models by Writing Code and Interacting with the Environment

`tang2024worldcoder` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `tang2024worldcoder`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2402.12275
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Builds Python world models from environment interaction and uses planning constraints to guide exploration and code revision.
- **中文说明：** 从环境交互中构建 Python 世界模型，并利用规划约束指导探索和代码修订。
- **Note:** Checked arXiv v3. The program is an executable model used for planning, not a photorealistic world generator.
- **Representation:** Python transition and reward world models
- **Executor:** Program executor and task planner
- **Feedback:** Observed transitions and planning constraints
- **Evaluation:** Task reward, sample use, and cross-environment code adaptation
- **Sources checked:** [Source 1](https://arxiv.org/abs/2402.12275)

<a id="ma2023eureka"></a>
## Eureka: Human-Level Reward Design via Coding Large Language Models

`ma2023eureka` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `ma2023eureka`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2310.12931
- **Code:** https://github.com/eureka-research/Eureka
- **Summary:** Evolves executable reward functions with language models and training feedback to support reinforcement learning of robotic skills.
- **中文说明：** 使用语言模型和训练反馈迭代优化可执行奖励函数，再通过强化学习获得机器人技能。
- **Note:** The language model generates reward code rather than directly outputting low-level action policies. Year denotes the first arXiv submission.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2310.12931) · [Source 2](https://eureka-research.github.io/) · [Source 3](https://github.com/eureka-research/Eureka)

<a id="wang2023gensim"></a>
## GenSim: Generating Robotic Simulation Tasks via Large Language Models

`wang2023gensim` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `wang2023gensim`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2310.01361
- **Code:** https://github.com/liruiw/GenSim
- **Summary:** Generates robotic simulation task programs and demonstrations through goal-directed or exploratory task curricula for downstream policy training.
- **中文说明：** 通过目标导向或探索式任务课程生成机器人仿真任务程序与示范，为后续策略训练提供数据。
- **Note:** The generated programs construct simulation tasks; learned control policies are downstream artifacts. Year denotes the first arXiv submission.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2310.01361) · [Source 2](https://github.com/liruiw/GenSim)

<a id="wang2023robogen"></a>
## RoboGen: Towards Unleashing Infinite Data for Automated Robot Learning via Generative Simulation

`wang2023robogen` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `wang2023robogen`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2311.01455
- **Code:** https://github.com/Genesis-Embodied-AI/RoboGen
- **Summary:** Generates simulation scenes, task decompositions, and training supervision, including reward functions, then learns robotic skills using selected learning algorithms.
- **中文说明：** 自动生成仿真场景、任务分解及包含奖励函数的训练监督，再选用相应学习算法训练机器人技能。
- **Note:** Program generation supplies training supervision and primitive calls; policies are learned downstream. Only the abstract and relevant implementation passages were checked, not the full paper.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2311.01455) · [Source 2](https://arxiv.org/html/2311.01455v3) · [Source 3](https://robogen-ai.github.io/) · [Source 4](https://github.com/Genesis-Embodied-AI/RoboGen)

<a id="xie2023text2reward"></a>
## Text2Reward: Reward Shaping with Language Models for Reinforcement Learning

`xie2023text2reward` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `xie2023text2reward`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2309.11489
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Generates executable dense reward functions from language goals and refines reward code with human feedback for reinforcement learning.
- **中文说明：** 从语言目标生成可执行稠密奖励函数，并利用人类反馈修订奖励代码以支持强化学习。
- **Note:** Checked arXiv v3. The generated program defines rewards; the resulting control policy is learned by reinforcement learning.
- **Representation:** Dense reward-function code
- **Executor:** Reinforcement-learning simulator
- **Feedback:** Training outcomes and human feedback
- **Evaluation:** Learned policy task success and learning behavior
- **Sources checked:** [Source 1](https://arxiv.org/abs/2309.11489)

<a id="huang2023voxposer"></a>
## VoxPoser: Composable 3D Value Maps for Robotic Manipulation with Language Models

`huang2023voxposer` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `huang2023voxposer`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2307.05973
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Writes code that combines visual observations into 3D value maps, enabling model-based planning of closed-loop manipulation trajectories.
- **中文说明：** 编写代码，将视觉观察组合成三维价值图，以支持闭环操作轨迹的模型式规划。
- **Note:** Checked arXiv v2. Code constructs spatial objectives; a planner produces robot trajectories rather than the language model directly emitting motor commands.
- **Representation:** Python programs composing spatial value maps
- **Executor:** Perception APIs and model-based planner
- **Feedback:** Visual observations and environment interaction
- **Evaluation:** Manipulation success in simulation and on robots
- **Sources checked:** [Source 1](https://arxiv.org/abs/2307.05973)

<a id="wang2023voyager"></a>
## Voyager: An Open-Ended Embodied Agent with Large Language Models

`wang2023voyager` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `wang2023voyager`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2305.16291
- **Code:** https://github.com/MineDojo/Voyager
- **Summary:** Builds a reusable library of executable Minecraft skills through an automatic curriculum and iterative program improvement from environment feedback.
- **中文说明：** 结合自动课程和环境反馈下的迭代程序改进，逐步建立可复用的 Minecraft 可执行技能库。
- **Note:** Embodiment is in Minecraft; results do not by themselves establish transfer to physical robots.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2305.16291) · [Source 2](https://voyager.minedojo.org/) · [Source 3](https://github.com/MineDojo/Voyager)

<a id="liang2022cap"></a>
## Code as Policies: Language Model Programs for Embodied Control

`liang2022cap` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `liang2022cap`
- **First source year:** 2022
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2209.07753
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Generates hierarchical robot policy programs that process perception outputs and compose control-primitive APIs from language instructions.
- **中文说明：** 根据语言指令生成分层机器人策略程序，处理感知输出并组合底层控制原语接口。
- **Note:** Programs call existing perception and control APIs. The official site links code, but its repository target could not be fetched in this verification pass.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2209.07753) · [Source 2](https://code-as-policies.github.io/)

<a id="singh2022progprompt"></a>
## ProgPrompt: Generating Situated Robot Task Plans using Large Language Models

`singh2022progprompt` · Games, Embodiment & Simulation · `method` · `core`

- **BibTeX key:** `singh2022progprompt`
- **First source year:** 2022
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2209.11302
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Prompts language models with executable examples, available actions, and objects to generate situated robot task programs.
- **中文说明：** 通过可执行示例、可用动作和环境物体提示语言模型，生成符合具体场景的机器人任务程序。
- **Note:** Checked arXiv v1. Generated plans are grounded in the supplied robot capabilities and environment; arbitrary textual plans are not assumed executable.
- **Representation:** Programmatic robot task plans
- **Executor:** Simulated or physical robot action APIs
- **Feedback:** Environment/action specifications
- **Evaluation:** Task completion in simulated and physical settings
- **Sources checked:** [Source 1](https://arxiv.org/abs/2209.11302)

<a id="qiu2026prbench"></a>
## PRBench: End-to-end Paper Reproduction in Physics Research

`qiu2026prbench` · Research Software and Scientific Workflows · `benchmark` · `core`

- **BibTeX key:** `qiu2026prbench`
- **First source year:** 2026
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2603.27646
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Evaluates physics-paper reproduction by requiring agents to implement algorithms and produce quantitatively matching results in a sandbox.
- **中文说明：** 要求智能体阅读物理论文、在沙箱中从零实现算法，并生成与原论文定量结果相匹配的输出。
- **Note:** Physics-paper reproduction; this record verifies the primary abstract, not the full experimental methodology.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2603.27646)

<a id="schmidgall2025agentlaboratory"></a>
## Agent Laboratory: Using LLM Agents as Research Assistants

`schmidgall2025agentlaboratory` · Research Software and Scientific Workflows · `method` · `core`

- **BibTeX key:** `schmidgall2025agentlaboratory`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2501.04227
- **Code:** https://github.com/SamuelSchmidgall/AgentLaboratory
- **Summary:** Coordinates literature review, code-based experimentation, and report writing while allowing researchers to guide the workflow at each stage.
- **中文说明：** 协同进行文献调研、基于代码的实验和报告写作，并允许研究者在各阶段提供指导。
- **Note:** Checked arXiv v2 and the official repository. Human-guided and autonomous settings should be reported separately when comparing outcomes.
- **Representation:** Research code and experiment scripts
- **Executor:** Python experimentation and reporting tools
- **Feedback:** Experimental observations and optional human guidance
- **Evaluation:** Research-code outputs and human assessment
- **Sources checked:** [Source 1](https://arxiv.org/abs/2501.04227) · [Source 2](https://github.com/SamuelSchmidgall/AgentLaboratory)

<a id="seo2025paper2code"></a>
## Paper2Code: Automating Code Generation from Scientific Papers in Machine Learning

`seo2025paper2code` · Research Software and Scientific Workflows · `method` · `core`

- **BibTeX key:** `seo2025paper2code`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2504.17192
- **Code:** https://github.com/going-doer/Paper2Code
- **Summary:** Transforms machine-learning papers into modular repositories through planning, implementation analysis, and dependency-aware code generation.
- **中文说明：** 通过规划、实现细节分析和依赖感知代码生成，将机器学习论文转化为模块化仓库。
- **Note:** Checked arXiv v5 abstract and inspected Section 4.3. Executability and reproduction analyses include human or LLM-assisted debugging; Code-Dev scores alone do not establish unaided reproduction.
- **Representation:** Modular code repositories and configuration files
- **Executor:** Task-specific experiment environments
- **Feedback:** Separate analysis/refinement and assisted execution repair
- **Evaluation:** Implementation fidelity; distinct executability and reproduction checks
- **Sources checked:** [Source 1](https://arxiv.org/abs/2504.17192) · [Source 2](https://arxiv.org/html/2504.17192v5) · [Source 3](https://github.com/going-doer/Paper2Code)

<a id="starace2025paperbench"></a>
## PaperBench: Evaluating AI's Ability to Replicate AI Research

`starace2025paperbench` · Research Software and Scientific Workflows · `benchmark` · `core`

- **BibTeX key:** `starace2025paperbench`
- **First source year:** 2025
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2504.01848
- **Code:** https://github.com/openai/frontier-evals
- **Summary:** Evaluates from-scratch replication of AI papers through code development, executed experiments, and hierarchical grading rubrics.
- **中文说明：** 要求从零复现人工智能论文，包括实现代码、执行实验，并按分层评分规则评估复现结果。
- **Note:** Research replication from scratch; PaperBench is hosted within the broader official evaluation repository linked by the paper.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2504.01848) · [Source 2](https://github.com/openai/frontier-evals)

<a id="siegel2024corebench"></a>
## CORE-Bench: Fostering the Credibility of Published Research Through a Computational Reproducibility Agent Benchmark

`siegel2024corebench` · Research Software and Scientific Workflows · `benchmark` · `context`

- **BibTeX key:** `siegel2024corebench`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2409.11363
- **Code:** https://github.com/siegelz/core-bench
- **Summary:** Tests computational reproducibility using published code and data, with tasks spanning multiple disciplines and difficulty levels.
- **中文说明：** 使用研究提供的代码和数据，在多个学科及难度层级中评测智能体复现计算结果的能力。
- **Note:** Checked arXiv v2 and the official repository; added the previously missing BibTeX entry. This evaluates execution and interpretation of supplied research code, not necessarily synthesis of new code or novel scientific discovery.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2409.11363) · [Source 2](https://github.com/siegelz/core-bench)

<a id="hong2024datainterpreter"></a>
## Data Interpreter: An LLM Agent For Data Science

`hong2024datainterpreter` · Research Software and Scientific Workflows · `method` · `core`

- **BibTeX key:** `hong2024datainterpreter`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2402.18679
- **Code:** No verified code URL recorded in this pass.
- **Summary:** Models data-science workflows as dependency graphs and iteratively generates, verifies, and refines code for interconnected subtasks.
- **中文说明：** 将数据科学工作流建模为依赖图，迭代生成、验证和修订相互关联子任务的代码。
- **Note:** Checked arXiv v4 and the ACL 2025 abstract. Included for data-science workflows; its answer-only mathematical tasks remain outside the core production scope.
- **Representation:** Programs attached to workflow subproblems
- **Executor:** Code execution within data-science workflows
- **Feedback:** Stepwise verification and intermediate results
- **Evaluation:** End-to-end data-science task completion
- **Sources checked:** [Source 1](https://arxiv.org/abs/2402.18679) · [Source 2](https://aclanthology.org/2025.findings-acl.1016/)

<a id="chan2024mlebench"></a>
## MLE-bench: Evaluating Machine Learning Agents on Machine Learning Engineering

`chan2024mlebench` · Research Software and Scientific Workflows · `benchmark` · `core`

- **BibTeX key:** `chan2024mlebench`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-21
- **Paper / primary resource:** https://arxiv.org/abs/2410.07095
- **Code:** https://github.com/openai/mle-bench/
- **Summary:** Evaluates machine-learning engineering agents on competition tasks involving data preparation, model training, and experimentation.
- **中文说明：** 利用机器学习竞赛任务评测智能体的数据准备、模型训练和实验执行能力。
- **Note:** Classified by its ML experiment workflow; overlaps software engineering. Year follows first arXiv submission.
- **Sources checked:** [Source 1](https://arxiv.org/abs/2410.07095) · [Source 2](https://github.com/openai/mle-bench/)

<a id="lu2024aiscientist"></a>
## The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery

`lu2024aiscientist` · Research Software and Scientific Workflows · `method` · `core`

- **BibTeX key:** `lu2024aiscientist`
- **First source year:** 2024
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2408.06292
- **Code:** https://github.com/SakanaAI/AI-Scientist
- **Summary:** Generates research ideas, writes and executes experiment code, analyzes results, and drafts papers within supplied machine-learning experiment templates.
- **中文说明：** 在给定机器学习实验模板内生成研究想法、编写和执行实验代码、分析结果并起草论文。
- **Note:** Checked arXiv v3 and the official repository. The initial system uses supplied ML templates; automated paper-review scores are not evidence of independently validated discoveries.
- **Representation:** Experiment programs and analysis code
- **Executor:** Python/PyTorch experiment templates
- **Feedback:** Executed experiment results and automated review
- **Evaluation:** Experimental outputs and paper-review assessments
- **Sources checked:** [Source 1](https://arxiv.org/abs/2408.06292) · [Source 2](https://github.com/SakanaAI/AI-Scientist)

<a id="huang2023mlagentbench"></a>
## MLAgentBench: Evaluating Language Agents on Machine Learning Experimentation

`huang2023mlagentbench` · Research Software and Scientific Workflows · `benchmark` · `core`

- **BibTeX key:** `huang2023mlagentbench`
- **First source year:** 2023
- **Verification:** `abstract_checked`; checked 2026-11-25
- **Paper / primary resource:** https://arxiv.org/abs/2310.03302
- **Code:** https://github.com/snap-stanford/mlagentbench
- **Summary:** Tests agents on machine-learning experimentation with file editing, code execution, result inspection, and task-specific model-improvement goals.
- **中文说明：** 以文件编辑、代码执行、结果检查及任务相关的模型改进目标，评测智能体开展机器学习实验的能力。
- **Note:** Checked arXiv v2 and the official repository. First submission was in 2023; success criteria are task-specific rather than a universal scientific-validity score.
- **Representation:** Machine-learning experiment code
- **Executor:** Interactive experiment environment
- **Feedback:** Executed results and intermediate artifacts
- **Evaluation:** Achievement of specified experiment goals
- **Sources checked:** [Source 1](https://arxiv.org/abs/2310.03302) · [Source 2](https://github.com/snap-stanford/mlagentbench)
