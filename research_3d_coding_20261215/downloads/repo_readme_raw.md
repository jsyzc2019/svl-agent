<h1 align="center"><img src="assets/cover.png" width="100%" alt="Awesome 3D Coding — a procedural lamp shown as a wireframe and a shaded model"></h1>

<p align="center">Papers and tools for creating 3D models, scenes, and simulations with code.</p>

<p align="center">
  <a href="https://arxiv.org/abs/2612.17181"><img src="assets/nav-paper.svg" alt="Paper (arXiv)" height="34"></a>
  <a href="https://halley-lab.github.io/3d-coding/"><img src="assets/nav-project-page.svg" alt="Project Page" height="34"></a>
  <a href="https://huggingface.co/papers/2612.17181"><img src="assets/nav-hugging-face.svg" alt="Hugging Face" height="34"></a>
  <a href="#citation"><img src="assets/nav-citation.svg" alt="Cite (BibTeX)" height="34"></a>
</p>

## 📰 News

- **Dec 14, 2026** · Updated the [survey manuscript](paper/3D-Coding-Survey.pdf) to **v2**.
- **Dec 11, 2026** · Our survey ranked [**#1** on Hugging Face Daily Papers](https://huggingface.co/papers/date/2026-12-11).
- **Dec 10, 2026** · We released our [survey on arXiv](https://arxiv.org/abs/2612.17181) and a [catalog](https://halley-lab.github.io/3d-coding/#explorer) of **71 benchmarks** and **50 datasets**.

<details open>
<summary><strong>🧭 Browse the full collection</strong></summary>

- [Benchmarks](#3d-coding-benchmarks)
  - [Asset Creation and Editing](#asset-creation-and-editing)
  - [Parametric CAD and Assembly](#parametric-cad-and-assembly)
  - [Interactive Worlds](#interactive-worlds)
  - [Physics Simulation](#physics-simulation)
- [Datasets](#datasets-for-3d-code)
  - [Assets and Scenes](#assets-and-scenes)
  - [CAD Programs](#cad-programs)
- [Methods and Representations](#models-for-3d-code-generation)
  - [Text to CAD](#text-to-cad)
  - [Shape to Code](#shape-to-code)
  - [Images and Drawings to Code](#images-and-drawings-to-code)
  - [Shape Program Synthesis](#shape-program-synthesis)
  - [Sketch Constraints and Assembly](#sketch-constraints-and-assembly)
  - [Procedural Materials](#procedural-materials)
  - [Differentiable Graphics](#differentiable-graphics)
- [Modeling Systems](#3d-modeling-agents)
  - [Objects and Articulation](#objects-and-articulation)
  - [Scene Layout and Generation](#scene-layout-and-generation)
  - [Editing and Reconstruction](#editing-and-reconstruction)
  - [World Models and Interaction](#world-models-and-interaction)
  - [Simulation and Animation](#simulation-and-animation)
- [Evaluation Metrics](#evaluation-metrics)
- [Tools](#development-tools)
- [Related Collections](#related-collections)
- [Contributing](#contributing)
- [Citation](#citation)

</details>

<a name="3d-coding-benchmarks"></a>

## 📏 Benchmarks

### Asset Creation and Editing

| Benchmark | Release date | Publication | Task and evaluation | Resources |
| --- | --- | --- | --- | --- |
| **ReWorldBench** | [2026-11](https://arxiv.org/abs/2611.36206v1) | arXiv 2026 | Reconstruct a reference scene in Blender, arrange a fixed set of assets, or edit a scene from instructions. Across 200 cases, the checks cover execution, task fulfillment, visual quality, and physical plausibility. | [Paper](https://arxiv.org/abs/2611.36206) |
| **SceneWright** | [2026-11](https://arxiv.org/abs/2611.40692v1) | arXiv 2026 | Reconstruct 50 outdoor scenes in Blender code from sparse posed images or a survey video. The 100 tasks are scored against ground-truth scenes for layout, semantic composition, geometry, and appearance. | [Paper](https://arxiv.org/abs/2611.40692) |
| **BlenderWorld** | [2026-10](https://arxiv.org/abs/2610.23986v1) | arXiv 2026 | Deliver editable Blender projects for 223 creation briefs. Multi-view renders are scored against task-specific criteria and for overall visual quality. | [Paper](https://arxiv.org/abs/2610.23986) · [Code](https://github.com/QwenLM/BlenderWorld) · [Gallery](https://blenderworld.github.io/) |
| **3DCodeEdit** | [2026-10](https://arxiv.org/abs/2610.38231v1) | arXiv 2026 | Edit 108 Blender programs in response to 2,592 instructions. A verifier compares six matched views against a checklist of requested changes and features to preserve. | [Paper](https://arxiv.org/abs/2610.38231) · [Code](https://github.com/BinjieW/3DCodeEdit) · [Dataset](https://huggingface.co/datasets/BinjieW/3DCodeEdit) |
| **3DHarnessBench** | [2026-09](https://arxiv.org/abs/2609.06535v1) | arXiv 2026 | Recover an object as Blender Python under four access settings, from a single reference view to active inspection of the target in Blender. | [Paper](https://arxiv.org/abs/2609.06535) · [Code](https://github.com/llada60/3DHarnessBench) · [Dataset](https://huggingface.co/datasets/lingada/3DHarnessBench) · [Project](https://3dharnessbench.com/) |
| **Code4Scene** | [2026-09](https://arxiv.org/abs/2609.36777v1) | arXiv 2026 | Build an Unreal Engine scene or repair a supplied one. Editing scores distinguish fixed errors from unintended changes elsewhere in the scene. | [Paper](https://arxiv.org/abs/2609.36777) · [Project](https://simworld.org/code4scene) |
| **SceneActBench** | [2026-07](https://arxiv.org/abs/2607.22393v1) | arXiv 2026 | Act on multi-object scenes from images or video frames. Five tasks yield 520 cases from 210 source instances, scored against hidden geometry. | [Paper](https://arxiv.org/abs/2607.22393) · [Code](https://github.com/Feinaldo2/SceneActBench) |
| **4DBuildBench** | [2026-07](https://arxiv.org/abs/2607.01766v1) | arXiv 2026 | Generate 50 dynamic Blender scenes from text. Evaluation combines visual judgments with checks on simulation state to test whether the requested motion occurs. | [Paper](https://arxiv.org/abs/2607.01766) · [Project](https://dynsimworlds.github.io/) |
| **Code3DBench** | [2026-06](https://github.com/VladimirGl/Code3DBench/commit/02cb9299d0a39f02470da18314411d3a6cceaf8d) | 2026 release | Write Three.js object-building code from a single reference render. A fixed browser scaffold renders the result across 1,012 low-poly objects. | [Code](https://github.com/VladimirGl/Code3DBench) |
| **3DCodeBench** | [2026-05](https://arxiv.org/abs/2606.01057v1) | NeurIPS 2026 | Write Blender Python from text or reference views across 212 asset categories. Scorers check execution, mesh geometry, and rendered appearance. | [Paper](https://arxiv.org/abs/2606.01057) · [Code](https://github.com/gaoypeng/3dcodebench) · [Leaderboard](https://www.3dcodebench.com/) |
| **BlenderBench (VIGA)** | [2026-01](https://arxiv.org/abs/2601.11109v1) | arXiv 2026 | Follow multi-step visual editing tasks in Blender Python across three difficulty levels. | [Paper](https://arxiv.org/abs/2601.11109) · [Dataset](https://huggingface.co/datasets/DietCoke4671/blenderbench) |
| **IR3D-Bench** | [2025-06](https://arxiv.org/abs/2506.23329v1) | NeurIPS 2025 | Recreate a scene from an image with programming and rendering tools. Score object geometry, relative placement, and appearance. | [Paper](https://arxiv.org/abs/2506.23329) · [Code](https://github.com/LiuHengyu321/IR3D-Bench) |
| **BlenderGym** | [2025-04](https://arxiv.org/abs/2504.01786v1) | CVPR 2025 | Edit a starting Blender scene to match a target. Its 245 scenes cover geometry, lighting, materials, blend shapes, and placement. | [Paper](https://openaccess.thecvf.com/content/CVPR2025/html/Gu_BlenderGym_Benchmarking_Foundational_Model_Systems_for_Graphics_Editing_CVPR_2025_paper.html) · [Code](https://github.com/richard-guyunqi/BlenderGym-Open) · [Leaderboard](https://blendergym.github.io/) |
| **CADBench (BlenderLLM)** | [2024-12](https://arxiv.org/abs/2412.14203v1) | arXiv 2024 | Generate Blender scripts for 500 simulated requests and 200 requests from online forums. A judge scores each result against criteria specific to the request. | [Paper](https://arxiv.org/abs/2412.14203) · [Dataset](https://huggingface.co/datasets/FreedomIntelligence/CADBench) · [Code](https://github.com/FreedomIntelligence/BlenderLLM) |

<a name="cad-and-interactive-worlds"></a>

### Parametric CAD and Assembly

| Benchmark | Release date | Publication | Task and evaluation | Resources |
| --- | --- | --- | --- | --- |
| **CADAgentBench** | [2026-12](https://arxiv.org/abs/2612.06015v1) | arXiv 2026 | Reconstruct an industrial part or optimize a structural design. A separate verifier measures true-scale geometry and tests the design under loads withheld from the agent. | [Paper](https://arxiv.org/abs/2612.06015) |
| **Parametric CAD Bench v3** | [2026-11](https://arxiv.org/abs/2611.02659v1) | arXiv 2026 | Create or edit native FreeCAD parts across 100 tasks, including 40 engineering drawings. A verifier scores geometry and compliance with the design specification. | [Paper](https://arxiv.org/abs/2611.02659) · [Benchmark](https://cadbench.ai/) · [Verifier](https://github.com/gNucleus-AI/freecad-validator) |
| **CADWorld** | [2026-09](https://arxiv.org/abs/2609.16251v1) | arXiv 2026 | Operate FreeCAD through its GUI across 200 tasks. Executable checks inspect the saved files for properties such as sketch constraints, machining setup, and simulation results. | [Paper](https://arxiv.org/abs/2609.16251) · [Project](https://cad-world.github.io) |
| **P3D-Bench** | [2026-06](https://arxiv.org/abs/2606.11152v1) | arXiv 2026 | Generate parts or assemblies from text or images. The evaluation uses 100 cases from each of three task families and checks dimensions, topology, and part structure. | [Paper](https://arxiv.org/abs/2606.11152) · [Code](https://github.com/SpatiaOS/P3D-Bench) · [Dataset](https://huggingface.co/datasets/SpatiaOS/P3D-Bench) |
| **CADTestBench** | [2026-05](https://arxiv.org/abs/2605.07807v1) | NeurIPS 2026 | Build a part from a written specification. Executable tests query the resulting solid for the geometric and topological properties requested in the prompt. | [Paper](https://arxiv.org/abs/2605.07807) · [Code](https://github.com/dimitrismallis/CADTestBench) · [Examples](https://dimitrismallis.github.io/cadtests/) |
| **BenchCAD** | [2026-05](https://arxiv.org/abs/2605.10865v1) | arXiv 2026 | Read, generate, or edit industrial CadQuery programs across 106 part families. Image-to-code and code-edit tasks compare the resulting solid with a target. | [Paper](https://arxiv.org/abs/2605.10865) · [Code](https://github.com/BenchCAD/BenchCAD-main) |
| **CADBench** | [2026-05](https://arxiv.org/abs/2605.10873v1) | arXiv 2026 | Recover editable CAD from meshes or rendered views. Its 18,000 evaluation samples test geometric fidelity, executability, and program compactness. | [Paper](https://arxiv.org/abs/2605.10873) · [Code](https://github.com/anniedoris/CADBench) · [Dataset](https://huggingface.co/datasets/DeCoDELab/CADBench) |
| **Text2CAD-Bench** | [2026-05](https://arxiv.org/abs/2605.18430v1) | arXiv 2026 | Generate a part from either a geometric description or procedural instructions. The 600 curated examples span four complexity levels. | [Paper](https://arxiv.org/abs/2605.18430) |
| **CADGenBench** | [2026-05](https://github.com/huggingface/cadgenbench/commit/4ad74878fc2e3f524fef85ac65a1d990a4d59699) | 2026 release | Build a part from a drawing or edit a supplied STEP file. The scoring engine compares submitted solids with held-out reference geometry, and the baseline generates CAD code. | [Code](https://github.com/huggingface/cadgenbench) · [Leaderboard](https://huggingface.co/spaces/HuggingAI4Engineering/CADGenBench) |
| **Self-Improving CAD Generation Agents with Finite Element Analysis as Feedback** | [2026-05](https://arxiv.org/abs/2605.17448v1) | arXiv 2026 | Produce an assembled STEP model from an engineering brief. Finite element analysis tests how the assembly responds to specified loads. | [Paper](https://arxiv.org/abs/2605.17448) |
| **HistCAD** | [2025-12](https://arxiv.org/abs/2602.19171v1) | arXiv 2026 | Restore missing sketch constraints before seeing a dimensional edit. The edited model must reach the requested value, preserve other specified dimensions and relations, and rebuild its feature history. | [Paper](https://arxiv.org/abs/2602.19171) |

### Interactive Worlds

| Benchmark | Release date | Publication | Task and evaluation | Resources |
| --- | --- | --- | --- | --- |
| **Frontier3DBench** | [2026-11](https://arxiv.org/abs/2611.09017v1) | arXiv 2026 | Build Blender objects and scenes and runnable Unreal Engine worlds. Across 145 tasks, evaluation checks rendered appearance, project structure, and runtime behavior. | [Paper](https://arxiv.org/abs/2611.09017) · [Code](https://github.com/Einsia/Frontier3D) · [Dataset](https://huggingface.co/datasets/Einsia/Frontier3DBench) · [Leaderboard](https://lab.einsia.ai/frontier3dbench/) |
| **WorldBench** | [2026-10](https://arxiv.org/abs/2610.10622v1) | arXiv 2026 | Use one detailed voxel-island brief to test an open-ended Three.js world. The judge inspects source, navigates between biomes, and advances the in-world clock. | [Paper](https://arxiv.org/abs/2610.10622) · [Code](https://github.com/KrishBakshi/worldbench) |
| **ExeWorldBench** | [2026-10](https://arxiv.org/abs/2610.15166v1) | arXiv 2026 | Recreate an observed mechanism, combine several mechanisms, or build a world from a goal. The tasks test whether its parts execute and interact as specified. | [Paper](https://arxiv.org/abs/2610.15166) |
| **Video2World** | [2026-10](https://arxiv.org/abs/2610.04432v1) | arXiv 2026 | Reconstruct a runnable environment from a robot or human demonstration. Its 222 cases score geometry, motion, and whether the demonstrated task can be carried out. | [Paper](https://arxiv.org/abs/2610.04432) · [Project](https://aetherlabsai.github.io/Video2World) |
| **Code2Video-Compass** | [2026-10](https://arxiv.org/abs/2610.28416v1) | arXiv 2026 | Translate text, image, or video prompts into executable animation programs across more than 2,100 tasks. Evaluation scores layout fidelity, dynamic animation, API accuracy, and state dependencies. | [Paper](https://arxiv.org/abs/2610.28416) |
| **WorldAuditBench** | [2026-09](https://arxiv.org/abs/2609.40325v1) | arXiv 2026 | Explore Unreal Engine 5 and Three.js worlds, trigger anomalies, and report them with visual evidence. Its 213 tasks across 13 environments test detection of five anomaly families, including collision failures and spatial or temporal inconsistencies. | [Paper](https://arxiv.org/abs/2609.40325) · [Code](https://github.com/UCSB-NLP-Chang/WorldAuditBench) · [Dataset](https://huggingface.co/datasets/ziyjiang/WorldAuditBench) |
| **WorldCoder-Bench** | [2026-06](https://arxiv.org/abs/2606.01869v1) | NeurIPS 2026 | Build an interactive Three.js world. StateProbe triggers actions in a browser and checks resulting state transitions. | [Paper](https://arxiv.org/abs/2606.01869) · [Code](https://github.com/shuolucs/WorldCoder-Bench) · [Dataset](https://huggingface.co/datasets/shuolucs/WorldCoder-Bench) |
| **VoxelCodeBench** | [2026-04](https://arxiv.org/abs/2604.02580v1) | arXiv 2026 | Execute generated voxel-manipulation code in Unreal Engine. Tasks cover symbol interpretation, geometric construction, and artistic composition. | [Paper](https://arxiv.org/abs/2604.02580) · [Code](https://github.com/facebookresearch/voxelcodebench) |

### Physics Simulation

| Benchmark | Release date | Publication | Task and evaluation | Resources |
| --- | --- | --- | --- | --- |
| **PhysCodeGym** | [2026-10](https://arxiv.org/abs/2610.17288v1) | arXiv 2026 | Reconstruct motion from video in 156 Blender simulation tasks. Six metrics assess visual and physical quality, and counterfactual interventions test whether the physics holds under changed conditions. | [Paper](https://arxiv.org/abs/2610.17288) · [Code](https://github.com/ShaoShuai0605/PhysCodeGym) · [Dataset](https://huggingface.co/datasets/ShaoShuai0605/PhysCodeGym) |
| **PhysCodeBench** | [2026-04](https://arxiv.org/abs/2604.23580v1) | arXiv 2026 | Write a simulator program for a physical scene. Engine-state assertions and conservation-law residuals check the resulting motion across 1,200 examples. | [Paper](https://arxiv.org/abs/2604.23580) |
| **FEABench** | [2025-04](https://arxiv.org/abs/2504.06260v1) | NeurIPS Workshops 2024 | Turn a written engineering problem into a finite element analysis in COMSOL. The model must set up and solve the problem to obtain the requested numerical answer. | [Paper](https://arxiv.org/abs/2504.06260) · [Code](https://github.com/google/feabench) |

<a name="datasets-for-3d-code"></a>

## 🗂️ Datasets

<a name="procedural-assets-and-scene-programs"></a>

### Assets and Scenes

| Dataset | Release date | Reported scale | What a sample contains | Resources |
| --- | --- | --- | --- | --- |
| **WorldRender** | [2026-12](https://arxiv.org/abs/2612.11702v1) | Multi-fidelity proxy–video sequences and an appearance-memory benchmark | Aligned white-box and colored 3D scene proxy streams paired with target RGB videos across revisit intervals for proxy-conditioned world models. | [Paper](https://arxiv.org/abs/2612.11702) |
| **3DCodeVerse-2M** | [2026-10](https://github.com/gaoypeng/3dcodeverse/blob/2aab24df3cba8e434df0b071a0c0b5f7cc269211/README.md) | 2,028,286 caption–program pairs in the merged text split | One caption paired with code. The same program can have several captions. The corpus spans Blender Python, CadQuery, OpenSCAD, Three.js, GLSL, and URDF. | [Dataset and schema](https://huggingface.co/datasets/3dcodeverse/3dcodeverse-2m) |
| **BlenderLore** | [2026-09](https://huggingface.co/datasets/FreedomIntelligence/BlenderLore/commit/f25df7aa9de90c25d6b86e38cb00985aff7b2596) | 22,360 tutorial-linked Blender projects targeted for release | Each sample pairs an editable Blender scene with a rendered preview and an illustrated tutorial. The companion pipeline reconstructs the demonstrated workflow in Blender Python. | [Dataset](https://huggingface.co/datasets/FreedomIntelligence/BlenderLore) · [Code](https://github.com/FreedomIntelligence/BlenderLore) · [Project](https://blenderlore.github.io/) |
| **3DCodeData** | [2026-05](https://github.com/gaoypeng/3dcodebench/blob/00e1e4d9bb0f44eab7ba57139e0858504e536fef/README.md) | 12,720 asset instances from 212 procedural generators | One parameterized Blender asset with scripts, captions, four rendered views, and textured and geometry-only mesh exports. | [Dataset](https://huggingface.co/datasets/YipengGao/3DCode) |
| **BlenderRAG** | [2026-05](https://huggingface.co/datasets/MaxRondelli/BlenderRAG/commit/87879daf1b7e6b9b802ec7b3e7879397494c7da9) | 500 objects in 50 categories | A Blender Python script, its rendered image, and a text description. Indoor and outdoor subsets each contain 250 objects. | [Dataset](https://huggingface.co/datasets/MaxRondelli/BlenderRAG) · [Paper](https://arxiv.org/abs/2605.00632) · [Code](https://github.com/MaxRondelli/BlenderRAG) |
| **MeshCoder object corpus** | [2025-11](https://github.com/InternRobotics/MeshCoder/blob/8d27cde8076b56b78b82d133f670cafe2a95a8b3/README.md) | 1 million object–code pairs in the study (100K released) | An Infinigen-derived object paired with a Blender program organized by semantic part. The paper separately describes synthetic part-level training pairs. | [Paper](https://arxiv.org/abs/2508.14879) · [Code](https://github.com/InternRobotics/MeshCoder) |
| **VLMaterial** | [2025-02](https://github.com/mit-gfx/VLMaterial/blob/5193dadfdd3d2e9e08f8ad8d970bc7538b2ee3f0/README.md) | 1,640 seed materials, over 550,000 after augmentation | A procedural Blender material encoded as Python and paired with a render. The authors vary both shader graph structure and node parameters. | [Code](https://github.com/mit-gfx/VLMaterial) · [Paper](https://arxiv.org/abs/2501.18623) |
| **BlendNet** | [2024-12](https://huggingface.co/datasets/FreedomIntelligence/BlendNet/commit/c30addb1b074a47e53f18a4f845781276dbc6aaa) | 12K instruction–script pairs | A modeling instruction paired with Blender Python. Human annotators labeled 2K examples and GPT-4o labeled the other 10K. | [Dataset](https://huggingface.co/datasets/FreedomIntelligence/BlendNet) · [Paper](https://arxiv.org/abs/2412.14203) |
| **ShapeAssembly programs** | [2020-09](https://github.com/rkjones4/ShapeAssembly/blob/3e2152e2c629818fa03223a1dc219518b54b5dd7/README.md) | 3 released furniture categories | A PartNet-derived chair, table, or storage design encoded as a hierarchy of cuboids and attachment operations. The release includes parsed programs and their interpreter. | [Code](https://github.com/rkjones4/ShapeAssembly) · [Paper](https://arxiv.org/abs/2009.08026) |

<a name="parametric-cad-programs"></a>

### CAD Programs

| Dataset | Release date | Reported scale | What a sample contains | Resources |
| --- | --- | --- | --- | --- |
| **CodeCAD v2** | [2026-08](https://gitlab.lrz.de/ai-ad/codecad/-/tree/master#changelog) | 76,047 models in v2 | A human-written OpenSCAD file with a rendered thumbnail, license metadata, and a description of how to construct the part. | [Dataset](https://gitlab.lrz.de/ai-ad/codecad/-/tree/master) · [Paper](https://doi.org/10.1145/3770855.3817592) |
| **CADFS** | [2026-05](https://huggingface.co/datasets/VladPyatov/CADFS/commit/961a17cca7a637916d45f590e1412df459af0001) | 382,609 models in the deduplicated subset | A FeatureScript construction history with text annotations. Model IDs connect the programs to multiview renders and reference geometry. | [Dataset](https://huggingface.co/datasets/VladPyatov/CADFS) · [Paper](https://arxiv.org/abs/2605.01925) |
| **Zero-to-CAD 1M** | [2026-04](https://huggingface.co/datasets/ADSKAILab/Zero-To-CAD-1m/commit/b2fb49752edccc7ebf02e0c6278ffa4cf47704ef) | 1 million construction sequences | A synthetic CadQuery program with its operation list and exported STEP geometry. Programs come from an agent interacting with a CAD execution environment. | [Dataset](https://huggingface.co/datasets/ADSKAILab/Zero-To-CAD-1m) · [Paper](https://arxiv.org/abs/2604.24479) |
| **Ortho2CAD drawings** | [2026-03](https://huggingface.co/datasets/AdityaJoglekar/Ortho2CAD_Orthographic_Drawings/commit/98a564cc5afab5b597f34d6a4d1d916c40ec135c) | Over 1 million drawings generated in the study | Orthographic projections rendered from STEP geometry, including hidden lines. The released DeepCAD and Fusion 360 subsets provide drawings and training annotations. | [Code](https://github.com/AdityaJoglekar/Ortho2CAD) · [Paper](https://arxiv.org/abs/2607.08891) |
| **CAD-Coder training data (Guan et al.)** | [2026-01](https://huggingface.co/datasets/gudo7208/CAD-Coder/commit/484e3e675533b5ced3e20afd48588a3a751cf4f6) | 156,954 rows in the full synthesized training file | A geometric description and executable CadQuery answer. The release identifies the smaller subset used for supervised fine-tuning. | [Dataset](https://huggingface.co/datasets/gudo7208/CAD-Coder) |
| **Text-to-CadQuery** | [2025-05](https://huggingface.co/ricemonster/NeurIPS11092/commit/3ade5c4f8a1d9bfae4e55bf19751b9124dfa97fb) | 170,000 annotated Text2CAD examples | A part description paired with CadQuery code that constructs the solid. | [Annotations](https://huggingface.co/ricemonster/NeurIPS11092/blob/main/CadQuery.zip) · [Scripts](https://github.com/Text-to-CadQuery/Text-to-CadQuery) |
| **GenCAD-Code (Doris et al.)** | [2025-05](https://huggingface.co/datasets/CADCoder/GenCAD-Code/commit/d2262c5e3a7a77ca21d7c28b8888b83c4c1992f8) | Over 163,000 image–code pairs | A CAD render paired with the CadQuery Python script for reconstructing the solid from that view. | [Dataset](https://github.com/anniedoris/GenCAD-Code) · [Paper](https://arxiv.org/abs/2505.14646) |
| **CAD-Recode** | [2025-01](https://huggingface.co/datasets/filapro/cad-recode/commit/5e6439e5cc2e1a6bc2403c341c9c01154b8adf35) | 1 million generated CAD sequences in the ICCV study | A sequence of sketch and extrusion operations expressed in Python. The authors sample points on the resulting geometry to train a model to recover the code. | [Project and data releases](https://cad-recode.github.io/) |
| **Text2CAD** | [2024-12](https://github.com/SadilKhan/Text2CAD/blob/39361828b0907a8c06ee3ec4893ac68f12f8b852/README.md) | About 170,000 models and 660,000 text annotations | DeepCAD construction sequences paired with descriptions ranging from a short shape specification to detailed modeling instructions. | [Code](https://github.com/SadilKhan/Text2CAD) · [Dataset](https://huggingface.co/datasets/SadilKhan/Text2CAD) |
| **DeepCAD** | [2021-07](https://github.com/ChrisWu1997/DeepCAD/blob/ed8b8a6ceb342ad2bf1bb837a0c4aa2d0a91c877/README.md) | 178,238 CAD models | A solid paired with the sequence of sketch and extrusion commands that constructs it, encoded as operations and parameters. | [Project](https://www.cs.columbia.edu/cg/deepcad/index.html) |
| **Fusion 360 Gallery Reconstruction** | [2020-10](https://github.com/AutodeskAILab/Fusion360GalleryDataset/blob/76f9e8e41112388ac1e5e5afdbb622d219b74f92/README.md) | 8,625 human design sequences | The ordered sketches and extrusions that a user performed to build a CAD part. The project includes tools to replay the construction history. | [Dataset](https://github.com/AutodeskAILab/Fusion360GalleryDataset/blob/master/docs/reconstruction.md) · [Paper](https://arxiv.org/abs/2010.02392) |

<a name="models-for-3d-code-generation"></a>

## 🧊 Methods and Representations

### Text to CAD

| Method | Release date | Publication | Input → program | Highlight | Resources |
| --- | --- | --- | --- | --- | --- |
| **CADeau** | [2026-12](https://arxiv.org/abs/2612.10754v1) | arXiv 2026 | Text or images → CadQuery Python | Generates executable parametric CadQuery scripts across text and visual design specifications for direct solid inspection and editing. | [Paper](https://arxiv.org/abs/2612.10754) |
| **ToolCAD** | [2026-04](https://arxiv.org/abs/2604.07960v1) | ACL 2026 | Part description → FreeCAD tool calls | Trains an agent in an interactive FreeCAD environment, using curriculum reinforcement learning on execution feedback to improve multi-step modeling. | [Paper](https://arxiv.org/abs/2604.07960) · [Project](https://gongyifeiisme.github.io/toolcad-project/) |
| **ReCAD** | [2025-12](https://arxiv.org/abs/2512.06328v1) | AAAI 2026 | Text or image → parametric CAD code | Fine-tunes a vision-language model, then applies reinforcement learning guided by parameterized code, progressing from simple to complex primitives. | [Paper](https://arxiv.org/abs/2512.06328) |
| **Text-to-CadQuery** | [2025-05](https://arxiv.org/abs/2505.06507v1) | arXiv 2025 | Part description → CadQuery Python | Fine-tunes language models to turn a specification into an editable parametric solid. | [Paper](https://arxiv.org/abs/2505.06507) · [Code](https://github.com/Text-to-CadQuery/Text-to-CadQuery) |
| **CAD-Coder (Guan et al.)** | [2025-05](https://arxiv.org/abs/2505.19713v1) | NeurIPS 2025 | Part description → CadQuery Python | Trains on paired examples, then uses distance between the generated and target shapes as a reward. | [Paper](https://arxiv.org/abs/2505.19713) · [Code](https://github.com/gudo7208/CAD-Coder) |
| **CAD-Editor** | [2025-02](https://arxiv.org/abs/2502.03997v1) | ICML 2025 | Existing CAD sequence + edit request → revised sequence | Locates the operations affected by an instruction, then infills that portion of the construction sequence. | [Paper](https://proceedings.mlr.press/v267/yuan25g.html) · [Code](https://github.com/microsoft/CAD-Editor) |
| **BlenderLLM** | [2024-12](https://arxiv.org/abs/2412.14203v1) | arXiv 2024 | Modeling instruction → Blender Python | Fine-tunes a code model on BlendNet and uses iterative self-improvement to refine script generation. | [Paper](https://arxiv.org/abs/2412.14203) · [Code](https://github.com/FreedomIntelligence/BlenderLLM) · [Weights](https://huggingface.co/FreedomIntelligence/BlenderLLM) |
| **Text2CAD** | [2024-09](https://arxiv.org/abs/2409.17106v1) | NeurIPS 2024 | Description → CAD operation sequence | Predicts sketch and extrusion operations from instructions with different levels of detail. | [Paper](https://arxiv.org/abs/2409.17106) · [Code](https://github.com/SadilKhan/Text2CAD) |

### Shape to Code

| Method | Release date | Publication | Input → program | Highlight | Resources |
| --- | --- | --- | --- | --- | --- |
| **PartPO** | [2026-11](https://arxiv.org/abs/2611.29213v1) | arXiv 2026 | Point cloud → Blender Python | Segments generated shape programs by semantic part and applies part-level reinforcement learning rewards to improve reconstruction accuracy and execution success. | [Paper](https://arxiv.org/abs/2611.29213) · [Code](https://github.com/HannuoZ/PartPO) |
| **StepCAD** | [2026-10](https://arxiv.org/abs/2610.03799v1) | arXiv 2026 | Mesh → executable CAD program | Predicts the next construction step from the target mesh and the current solid. Tree search edits the proposed program using volume overlap as feedback. | [Paper](https://arxiv.org/abs/2610.03799) · [Project](https://ghadinehme.com/stepcad.github.io/) |
| **CADFit** | [2026-05](https://arxiv.org/abs/2605.01171v1) | arXiv 2026 | Mesh → CAD feature history | Fits and tests operations against the target volume, including revolutions, fillets, and chamfers as well as extrusions. | [Paper](https://arxiv.org/abs/2605.01171) · [Code](https://github.com/ghadinehme/CADFit) |
| **MeshCoder** | [2025-08](https://arxiv.org/abs/2508.14879v1) | NeurIPS 2025 | Point cloud → Blender Python | Represents a mesh as a program organized by part, so a user can modify one component of the reconstruction. | [Paper](https://arxiv.org/abs/2508.14879) · [Code](https://github.com/InternRobotics/MeshCoder) · [Project](https://daibingquan.github.io/MeshCoder/) |
| **cadrille** | [2025-05](https://arxiv.org/abs/2505.22914v1) | ICLR 2026 | Point cloud, image, or text → CAD code | Trains one model across all three input modalities and refines it using feedback from program execution. | [Paper](https://arxiv.org/abs/2505.22914) · [Code](https://github.com/col14m/cadrille) |
| **ArcPro** | [2025-03](https://arxiv.org/abs/2503.02745v1) | CVPR 2025 | Sparse building point clouds → architectural DSL | Infers a hierarchy of architectural structures and compiles the result to a mesh. | [Paper](https://arxiv.org/abs/2503.02745) |
| **CAD-Recode** | [2024-12](https://arxiv.org/abs/2412.14042v1) | ICCV 2025 | Point cloud → CadQuery Python | Recovers the sketches and extrusions that build a solid. Editing a sketch dimension changes the reconstructed part. | [Paper](https://openaccess.thecvf.com/content/ICCV2025/html/Rukhovich_CAD-Recode_Reverse_Engineering_CAD_Code_from_Point_Clouds_ICCV_2025_paper.html) · [Code](https://github.com/filaPro/cad-recode) · [Project](https://cad-recode.github.io/) |
| **TransCAD** | [2024-07](https://arxiv.org/abs/2407.12702v1) | ECCV 2024 | Point cloud → CAD sequence | Recovers the hierarchy of sketch loops and extrusions, then refines the parameters of the individual sketch primitives. | [Paper](https://arxiv.org/abs/2407.12702) |
| **SceneScript** | [2024-03](https://arxiv.org/abs/2403.13064v1) | ECCV 2024 | Visual-inertial point clouds → scene commands | Decodes walls, doors, and windows as a sequence of structured layout commands. | [Paper](https://arxiv.org/abs/2403.13064) |
| **CAD-SIGNet** | [2024-02](https://arxiv.org/abs/2402.17678v1) | CVPR 2024 | Point cloud → sketch-and-extrude sequence | Recovers a design history or proposes several plausible next operations for a partially specified part. | [Paper](https://arxiv.org/abs/2402.17678) · [Project](https://skazizali.com/cadsignet.github.io/) |
| **SECAD-Net** | [2023-03](https://arxiv.org/abs/2303.10613v1) | CVPR 2023 | Solid → sketches and extrusions | Learns planar profiles and extrusion lengths from shape geometry. Taking the union of the extrusions reconstructs the target without a labeled feature history. | [Paper](https://arxiv.org/abs/2303.10613) · [Code](https://github.com/BunnySoCrazy/SECAD-Net) |
| **GeoCode** | [2022-12](https://arxiv.org/abs/2212.11715v1) | Computer Graphics Forum 2025 | Point cloud or sketch → shape program parameters | Fits a category-specific program to the input. Changing one recovered parameter updates connected parts according to the program’s attachment and symmetry rules. | [Paper](https://arxiv.org/abs/2212.11715) · [Code](https://github.com/threedle/GeoCode) |
| **Inferring CAD Modeling Sequences Using Zone Graphs** | [2021-03](https://arxiv.org/abs/2104.03900v1) | CVPR 2021 | Boundary representation → sketch, extrude, and Boolean operations | Extends the faces of a solid to partition space into zones. A learned search selects extrusions that combine those zones into the target part. | [Paper](https://arxiv.org/abs/2104.03900) |
| **UCSG-Net** | [2020-06](https://arxiv.org/abs/2006.09102v1) | NeurIPS 2020 | Shape → constructive solid geometry tree | Learns to choose primitives and Boolean operations from target shapes without ground-truth construction trees. | [Paper](https://arxiv.org/abs/2006.09102) |

<a name="images-and-drawings-to-programs"></a>

### Images and Drawings to Code

| Method | Release date | Publication | Input → program | Highlight | Resources |
| --- | --- | --- | --- | --- | --- |
| **StruC** | [2026-12](https://arxiv.org/abs/2612.15910v1) | arXiv 2026 | Raster image → structured SVG code | Models contour occupancy, paint assignments, and drawing order via latent flow to assemble editable SVGs with open strokes, closed shapes, and compound fills. | [Paper](https://arxiv.org/abs/2612.15910) · [Project](https://mingrui-zhao.github.io/StruC/) |
| **VidCADeau** | [2026-12](https://arxiv.org/abs/2612.10776v1) | arXiv 2026 | Multi-view video → CadQuery Python | Infers viewpoint-supported modeling operations under human-derived camera motion and evaluates reconstructed solids in their original coordinate frame. | [Paper](https://arxiv.org/abs/2612.10776) |
| **CodingDINO** | [2026-11](https://arxiv.org/abs/2611.40817v1) | arXiv 2026 | Image or video → Blender, Three.js, or 2D graphics code | Uses multi-turn reinforcement learning to write, render, and revise programs. Rewards combine execution validity with DINO-feature and relative-depth similarity to the target. | [Paper](https://arxiv.org/abs/2611.40817) · [Code](https://github.com/Skywalker-yqz/CodingDINO) · [Weights](https://huggingface.co/Skywalker0410/CodingDINO) · [Project](https://skywalker-yqz.github.io/CodingDINO/) |
| **Composable CAD** | [2026-10](https://arxiv.org/abs/2611.01165v1) | arXiv 2026 | Design sketch → interchangeable component programs | Derives attachment interfaces from a coarse model. Separately generated versions of a component can then fit the same neighboring parts. | [Paper](https://arxiv.org/abs/2611.01165) |
| **DIP-CAD** | [2026-09](https://arxiv.org/abs/2609.22688v1) | arXiv 2026 | Part image → constrained CAD history | Binds features to specific faces and edges and records sketch constraints so later dimension changes propagate to dependent features. | [Paper](https://arxiv.org/abs/2609.22688) |
| **Ortho2CAD** | [2026-07](https://arxiv.org/abs/2607.08891v1) | arXiv 2026 | Orthographic drawing → CadQuery Python | Uses dimensioned projections for reconstruction. Its refinement loop renders the predicted solid from the drawing views to guide code corrections. | [Paper](https://arxiv.org/abs/2607.08891) · [Code](https://github.com/AdityaJoglekar/Ortho2CAD) |
| **CADFS-2B** | [2026-05](https://arxiv.org/abs/2605.01925v1) | CVPR 2026 | Multiview images or text → Onshape FeatureScript | Learns from feature histories spanning 15 CAD operations, including operations beyond sketching and extrusion. | [Paper](https://arxiv.org/abs/2605.01925) · [Code](https://github.com/VladPyatov/CADFS) · [Weights](https://huggingface.co/VladPyatov/CADFS-2B) |
| **GIFT** | [2026-03](https://arxiv.org/abs/2603.27448v1) | arXiv 2026 | Part image → CAD program | Executes candidate programs to build training pairs. High-fidelity alternatives and shapes produced by near misses both provide supervision for the next model. | [Paper](https://arxiv.org/abs/2603.27448) |
| **Drawing2CAD** | [2025-08](https://arxiv.org/abs/2508.18733v1) | ACM MM 2025 | Vector engineering drawing → parametric CAD sequence | Reads drawing primitives directly. Separate decoders predict each modeling command and the parameters that belong to it. | [Paper](https://arxiv.org/abs/2508.18733) · [Code](https://github.com/lllssc/Drawing2CAD) |
| **CAD-Coder (Doris et al.)** | [2025-05](https://arxiv.org/abs/2505.14646v1) | arXiv 2025 | Part image → CadQuery Python | Fine-tunes a vision-language model on the GenCAD-Code image–program pairs for editable single-view CAD reconstruction. | [Paper](https://arxiv.org/abs/2505.14646) · [Code](https://github.com/anniedoris/CAD-Coder) |
| **RLRF** | [2025-05](https://arxiv.org/abs/2505.20793v1) | NeurIPS 2025 | Image → SVG code | Renders generated SVG rollouts during reinforcement learning and compares them against the input image to optimize visual fidelity and program efficiency. | [Paper](https://arxiv.org/abs/2505.20793) |
| **VLMaterial** | [2025-01](https://arxiv.org/abs/2501.18623v1) | ICLR 2025 | Material image → Blender shader program | Predicts Python that builds a procedural material graph, exposing its nodes and parameters for later edits. | [Paper](https://arxiv.org/abs/2501.18623) · [Code](https://github.com/mit-gfx/VLMaterial) |
| **CAD-GPT** | [2024-12](https://arxiv.org/abs/2412.19663v1) | AAAI 2025 | Image or text → CAD construction sequence | Encodes the sketch plane’s position and orientation alongside 2D coordinates so a language model can place successive sketches in 3D. | [Paper](https://arxiv.org/abs/2412.19663) |
| **Img2CAD** | [2024-07](https://arxiv.org/abs/2408.01437v1) | SIGGRAPH Asia 2025 | Image → parametric CAD representation | Predicts the discrete structure of a design first, then estimates its continuous parameters conditioned on that structure. | [Paper](https://arxiv.org/abs/2408.01437) · [Code](https://github.com/qq456cvb/Img2CAD) |
| **Real2Code** | [2024-06](https://arxiv.org/abs/2406.08474v1) | ICLR 2025 | Object views → joint articulation code | Reconstructs part geometry first. A language model uses oriented part boxes to infer where and how the joints move. | [Paper](https://arxiv.org/abs/2406.08474) · [Project](https://real2code.github.io/) · [Code](https://github.com/MandiZhao/real2code) |
| **PlankAssembly** | [2023-08](https://arxiv.org/abs/2308.05744v1) | ICCV 2023 | Three orthographic drawings → plank assembly program | Recovers the panels and their connections from front, top, and side views, even when some drawn edges are missing. | [Paper](https://arxiv.org/abs/2308.05744) |
| **SPIRAL** | [2018-04](https://arxiv.org/abs/1804.01118v1) | ICML 2018 | Image → graphics program | Trains a reinforcement learning agent against a discriminator and black-box renderer to synthesize executable 2D and 3D graphics programs without paired program supervision. | [Paper](https://arxiv.org/abs/1804.01118) |

### Shape Program Synthesis

| Method | Release date | Publication | Input → program | Highlight | Resources |
| --- | --- | --- | --- | --- | --- |
| **Qwen-SVG** | [2026-12](https://arxiv.org/abs/2612.15631v1) | arXiv 2026 | Multimodal prompts → SVG, animation, and audio code | Unifies static vector graphics, keyframed vector animation, multilingual typography, and quantized MDCT audio synthesis within a pure executable code representation. | [Paper](https://arxiv.org/abs/2612.15631) · [Code](https://github.com/QwenLM/Qwen-SVG) |
| **GeoFusion-CAD** | [2026-03](https://arxiv.org/abs/2603.21978v1) | CVPR 2026 Findings | Hierarchical CAD trees → sketch-and-extrude sequence | Encodes parametric CAD programs as hierarchical trees in a state-space diffusion model to scale generation across long command sequences. | [Paper](https://arxiv.org/abs/2603.21978) |
| **Reason-SVG** | [2025-05](https://arxiv.org/abs/2505.24499v1) | CVPR 2026 Findings | Text → SVG code | Pairs design rationales with SVG code using supervised fine-tuning and GRPO reinforcement learning over structural, semantic, and visual rewards. | [Paper](https://arxiv.org/abs/2505.24499) |
| **ShapeLib** | [2025-02](https://arxiv.org/abs/2502.08884v1) | ACM TOG 2026 | Design descriptions and seed shapes → function library | Proposes and verifies reusable shape functions and learns to fit them to new shapes. | [Paper](https://arxiv.org/abs/2502.08884) · [Code](https://github.com/rkjones4/ShapeLib) |
| **SceneMotifCoder** | [2024-08](https://arxiv.org/abs/2408.02211v1) | 3DV 2025 | Example layouts → reusable spatial programs | Abstracts object arrangements into reusable metaprograms for composing new layouts. | [Paper](https://arxiv.org/abs/2408.02211) · [Proceedings](https://ieeexplore.ieee.org/document/11125672/) |
| **ShapeCoder** | [2023-05](https://arxiv.org/abs/2305.05661v1) | SIGGRAPH 2023 | Unstructured primitives → reusable shape programs | Learns functions shared across shapes and infers a program for each shape using those functions. | [Project](https://rkjones4.github.io/shapecoder.html) · [Code](https://github.com/rkjones4/shapecoder) |
| **SkexGen** | [2022-07](https://arxiv.org/abs/2207.04632v1) | ICML 2022 | Latent codes → sketch-and-extrude sequence | Separate codebooks control topology, geometry, and extrusion, so a designer can vary one property across generated solids. | [Paper](https://arxiv.org/abs/2207.04632) · [Code](https://github.com/samxuxiang/SkexGen) |
| **ShapeMOD** | [2021-04](https://arxiv.org/abs/2104.06392v1) | SIGGRAPH 2021 | Shape programs → reusable macros | Refactors repeated operations across a collection into shared functions, exposing editable parameters such as leg spacing. | [Project](https://rkjones4.github.io/shapeMOD.html) · [Code](https://github.com/rkjones4/ShapeMOD) |
| **PLAD** | [2020-11](https://arxiv.org/abs/2011.13045v1) | CVPR 2022 | Unlabeled shapes → shape programs | Trains a parser on its own proposed programs. Executing a proposal supplies a shape that is exactly paired with that program for the next training update. | [Paper](https://arxiv.org/abs/2011.13045) · [Code](https://github.com/rkjones4/PLAD) |
| **ShapeAssembly** | [2020-09](https://arxiv.org/abs/2009.08026v1) | SIGGRAPH Asia 2020 | Learned shape representation → assembly program | Generates hierarchical cuboid programs with attachment and symmetry operations. Varying their parameters creates related shapes. | [Paper](https://arxiv.org/abs/2009.08026) · [Code](https://github.com/rkjones4/ShapeAssembly) |
| **Szalinski** | [2019-09](https://arxiv.org/abs/1909.12252v1) | PLDI 2020 | Unrolled CSG → structured CAD program | Searches for equivalent expressions that replace repeated geometry with loops and transformations, making repeated features editable together. | [Paper](https://arxiv.org/abs/1909.12252) |
| **Write, Execute, Assess (REPL)** | [2019-06](https://arxiv.org/abs/1906.04604v1) | NeurIPS 2019 | Target 2D/3D shape → graphics program | Executes partially written programs in a read–eval–print loop and uses a learned policy and value function with sequential Monte Carlo search to guide synthesis. | [Paper](https://arxiv.org/abs/1906.04604) |
| **Learning to Infer and Execute 3D Shape Programs** | [2019-01](https://arxiv.org/abs/1901.02875v1) | ICLR 2019 | Shape → primitives, loops, and symmetry operations | A learned executor reconstructs the shape from the inferred program, letting the parser learn repeated parts from shapes without program annotations. | [Paper](https://arxiv.org/abs/1901.02875) |
| **CSGNet** | [2017-12](https://arxiv.org/abs/1712.08290v1) | CVPR 2018 | Shape → constructive solid geometry program | Parses a target shape into primitives and Boolean operations whose execution reconstructs the geometry. | [Project](https://hippogriff.github.io/CSGNet/) · [Code](https://github.com/Hippogriff/CSGNet) |
| **Neurally-Guided Procedural Models** | [2016-03](https://arxiv.org/abs/1603.06143v1) | NeurIPS 2016 | Procedural generator + target → constrained samples | Learns which random choices are likely to satisfy a target image as a procedural model runs, reducing the sampling needed for branching structures. | [Paper](https://arxiv.org/abs/1603.06143) |

### Sketch Constraints and Assembly

| Method | Release date | Publication | Input → program | Highlight | Resources |
| --- | --- | --- | --- | --- | --- |
| **JoinABLe** | [2021-11](https://arxiv.org/abs/2111.12772v1) | CVPR 2022 | Two CAD parts → assembly joint | Uses the faces and edges of solid models to predict where the parts connect and how to position them relative to each other. | [Paper](https://arxiv.org/abs/2111.12772) · [Code](https://github.com/AutodeskAILab/JoinABLe) |
| **Vitruvion** | [2021-09](https://arxiv.org/abs/2109.14124v1) | ICLR 2022 | Partial or hand-drawn sketch → constrained CAD sketch | Generates primitives followed by constraints that reference them. The resulting sketch can be solved and edited in a CAD system. | [Paper](https://arxiv.org/abs/2109.14124) |
| **SketchGen** | [2021-06](https://arxiv.org/abs/2106.02711v1) | NeurIPS 2021 | Empty sketch or supplied primitives → constrained sketch | Generates both geometry and references between primitives, so a constraint solver can enforce relationships in the result. | [Paper](https://arxiv.org/abs/2106.02711) |
| **AutoMate** | [2021-05](https://arxiv.org/abs/2105.12238v1) | SIGGRAPH Asia 2021 | Boundary representations → proposed CAD mates | Predicts mating relations from part topology and suggests them to a designer assembling the parts in a CAD system. | [Paper](https://arxiv.org/abs/2105.12238) |

### Procedural Materials

| Method | Release date | Publication | Input → program | Highlight | Resources |
| --- | --- | --- | --- | --- | --- |
| **Material Apprentice** | [2026-07](https://arxiv.org/abs/2607.13318v1) | ECCV 2026 | Text and retrieved tutorial steps → Blender material graph | Extracts the order of operations and parameter choices from artists’ demonstrations, then compiles a new sequence into editable shader nodes. | [Paper](https://arxiv.org/abs/2607.13318) · [Project](https://materialapprentice.github.io) |
| **MultiMat** | [2025-09](https://arxiv.org/abs/2509.22151v1) | ICLR 2026 | Intermediate node images and graph tokens → material graph | Uses the rendered output of intermediate nodes to choose the next operation. Constrained search checks that new connections are valid. | [Paper](https://arxiv.org/abs/2509.22151) |
| **TexPro** | [2024-10](https://arxiv.org/abs/2410.15891v1) | CVM 2025 | Mesh and text → spatially varying PBR textures | Generates reference views, matches procedural materials to object parts, and fits their maps so the textured object can be relit. | [Paper](https://arxiv.org/abs/2410.15891) |
| **Generating Procedural Materials from Text or Image Prompts** | [2023-04](https://arxiv.org/abs/2304.13172v1) | SIGGRAPH 2023 | Text or reference image → material graphs | Samples several node graphs for the same prompt, giving an artist alternative constructions that can be edited node by node. | [Paper](https://arxiv.org/abs/2304.13172) |
| **Neural Inverse Procedural Modeling of Knitting Yarns** | [2023-03](https://arxiv.org/abs/2303.00154v1) | Computers & Graphics 2024 | Yarn photograph → procedural fiber parameters | Estimates how individual fibers twist and migrate through a yarn, allowing the underlying 3D structure to be regenerated from the fitted model. | [Paper](https://arxiv.org/abs/2303.00154) |
| **MatFormer** | [2022-07](https://arxiv.org/abs/2207.01044v1) | SIGGRAPH 2022 | Empty or partial graph → material graph | Generates nodes, their parameter values, and the connections between them. Starting from a partial graph lets an artist explore different completions. | [Paper](https://arxiv.org/abs/2207.01044) |
| **Inverse Procedural Modeling for SVBRDF Maps** | [2021-09](https://arxiv.org/abs/2109.06395v1) | ACM TOG 2022 | Reflectance maps → tree of procedural materials | Separates a surface into regions, models variation within each region with noise functions, and fits the recombined material to the input maps. | [Paper](https://arxiv.org/abs/2109.06395) |

### Differentiable Graphics

| Method | Release date | Publication | Input → editable representation | What is optimized | Resources |
| --- | --- | --- | --- | --- | --- |
| **Chat2SVG** | [2024-11](https://arxiv.org/abs/2411.16602v1) | CVPR 2025 | Text → editable SVG template | Uses an LLM to generate a primitive-based SVG template, then refines path latents and control-point coordinates under image diffusion guidance. | [Paper](https://arxiv.org/abs/2411.16602) · [Project](https://chat2svg.github.io/) |
| **PyTorchGeoNodes** | [2024-04](https://arxiv.org/abs/2404.10620v1) | CVPR 2025 | Blender geometry nodes → differentiable PyTorch program | Fits a procedural object to observed images by searching over discrete choices and optimizing continuous dimensions with gradients. | [Paper](https://arxiv.org/abs/2404.10620) · [Code](https://github.com/vevenom/pytorchgeonodes) |
| **SVGDreamer** | [2023-12](https://arxiv.org/abs/2312.16476v1) | CVPR 2024 | Text → editable vector paths | Decomposes foreground and background vector primitives and optimizes control points and colors via particle-based score distillation with differentiable rendering. | [Paper](https://arxiv.org/abs/2312.16476) · [Project](https://ximinng.github.io/SVGDreamer-project/) |
| **Differentiable 3D CAD Programs for Bidirectional Editing** | [2021-10](https://arxiv.org/abs/2110.01182v1) | Computer Graphics Forum 2022 | Direct geometry edit → updated CAD parameters | Dragging geometry creates a constrained optimization problem. Derivatives of the CAD program identify parameter changes that reproduce the edit. | [Paper](https://arxiv.org/abs/2110.01182) |
| **MATch** | [2020-11](https://doi.org/10.1145/3414685.3417781) | SIGGRAPH Asia 2020 | Material photograph → procedural material graph | Selects a graph from a library, then fits its node parameters by comparing the rendered material with the photograph. | [Paper](https://doi.org/10.1145/3414685.3417781) · [Code](https://github.com/mit-gfx/diffmat) |
| **DiffVG** | [2020-11](https://doi.org/10.1145/3414685.3417871) | SIGGRAPH Asia 2020 | Raster target → editable vector paths | Backpropagates image-space losses through a rasterizer to adjust Bézier control points and other vector parameters. | [Project](https://people.csail.mit.edu/tzumao/diffvg/) · [Code](https://github.com/BachiLi/diffvg) |

<a name="3d-modeling-agents"></a>

## 🤖 Modeling Systems

### Objects and Articulation

| System | Release date | Publication | Runtime | How it builds or edits 3D content | Resources |
| --- | --- | --- | --- | --- | --- |
| **3DCodeVerse** | [2026-10](https://arxiv.org/abs/2610.22341v1) | arXiv 2026 | Blender, CAD, and web graphics | Runs the generated program, measures the resulting asset, and inspects renders to identify which part of the program to revise. | [Paper](https://arxiv.org/abs/2610.22341) · [Code](https://github.com/gaoypeng/3dcodeverse) |
| **MARC** | [2026-10](https://arxiv.org/abs/2610.33060v1) | arXiv 2026 | Kinematic graph and numerical motion solver | Executes a mechanism along a prescribed motion path, traces failed configurations to specific connections, and retests the repaired program. | [Paper](https://arxiv.org/abs/2610.33060) · [Project](https://demianmusk.github.io/MARC-Home/) |
| **DressAgent** | [2026-10](https://arxiv.org/abs/2610.15582v1) | arXiv 2026 | 2D sewing patterns and cloth simulation | Reconstructs multi-layer simulation-ready 3D garments and textures from a single photograph by using visual agents to author and refine editable 2D sewing patterns. | [Paper](https://arxiv.org/abs/2610.15582) · [Project](https://nxjiang-jnx.github.io/dress-agent/) |
| **aDSL** | [2026-08](https://arxiv.org/abs/2608.17975v1) | arXiv 2026 | Assembly DSL | Plans and generates shapes with relational placement operators. Execution feedback lets the agent repair violated constraints. | [Paper](https://arxiv.org/abs/2608.17975) · [Code](https://github.com/sig-pku/aDSL) |
| **Procedura** | [2026-08](https://arxiv.org/abs/2608.26238v1) | arXiv 2026 | Parametric assembly programs | Builds named parts joined by typed mates. It checks compilation and connectivity before using rendered views to refine individual parts. | [Paper](https://arxiv.org/abs/2608.26238) · [Code](https://github.com/SpatiaOS/Procedura) · [Project](https://spatiaos.github.io/projects/procedura/) |
| **ArtiCAD** | [2026-04](https://arxiv.org/abs/2604.10992v1) | arXiv 2026 | Parametric CAD assembly | Defines attachment points and joint parameters before generating individual parts. Agents can then revise a faulty component while preserving its assembly interface. | [Paper](https://arxiv.org/abs/2604.10992) |
| **CADSmith** | [2026-03](https://arxiv.org/abs/2603.26512v1) | arXiv 2026 | CadQuery / OpenCASCADE | Writes a part from text, repairs execution errors, and revises its geometry using kernel measurements and rendered views. | [Paper](https://arxiv.org/abs/2603.26512) |
| **URDF-Anything+** | [2026-03](https://arxiv.org/abs/2603.14010v1) | arXiv 2026 | URDF | Recovers a runnable articulated asset from a single image. An autoregressive diffusion model predicts each part and its joint parameters together. | [Paper](https://arxiv.org/abs/2603.14010) |
| **URDF-Anything** | [2025-11](https://arxiv.org/abs/2511.00940v1) | NeurIPS 2025 | URDF | Takes a point cloud and text as input and couples part segmentation with joint prediction so the resulting model can be articulated in simulation. | [Paper](https://arxiv.org/abs/2511.00940) |
| **LL3M** | [2025-08](https://arxiv.org/abs/2508.08228v1) | arXiv 2025 | Blender | Writes and debugs scripts for geometry and materials. Rendered views and follow-up instructions guide subsequent edits. | [Paper](https://arxiv.org/abs/2508.08228) · [Code](https://github.com/threedle/ll3m) · [Gallery](https://threedle.github.io/ll3m/) |
| **Infinite Mobility** | [2025-03](https://arxiv.org/abs/2503.13424v1) | arXiv 2025 | Procedural articulated-object generators | Generates families of movable objects with part meshes and motion parameters that can supply training examples for articulation models. | [Paper](https://arxiv.org/abs/2503.13424) · [Code](https://github.com/Intern-Nexus/Infinite-Mobility) · [Project](https://infinite-mobility.github.io) |
| **Articulate-Anything** | [2024-10](https://arxiv.org/abs/2410.13882v1) | ICLR 2025 | Python → URDF | Retrieves part meshes and generates joint and link programs from text, images, or video. Simulated motion gives the critic feedback about articulation. | [Paper](https://arxiv.org/abs/2410.13882) · [Code](https://github.com/vlongle/articulate-anything) |
| **Ditto** | [2022-02](https://arxiv.org/abs/2202.08227v1) | CVPR 2022 | Articulated object model | Infers part geometry and the joint connecting the parts from point clouds before and after an interaction. | [Paper](https://arxiv.org/abs/2202.08227) |

### Scene Layout and Generation

| System | Release date | Publication | Runtime | How it builds or edits 3D content | Resources |
| --- | --- | --- | --- | --- | --- |
| **Building New York City with Agents** | [2026-12](https://arxiv.org/abs/2612.07444v1) | arXiv 2026 | Hierarchical building SDK | Reconstructs mapped urban buildings as articulated 3D digital twins with operable doors, windows, and interior floors, distilling strong runs into reusable tested skill functions. | [Paper](https://arxiv.org/abs/2612.07444) · [Project](https://kyleleey.github.io/city_agent_web/) |
| **WorldEdge** | [2026-11](https://arxiv.org/abs/2611.38361v1) | arXiv 2026 | MuJoCo (MJCF) | Uses structured scene plans and geometric verification to add task-conditioned rooms and articulated objects, preserving existing geometry, object identities, and interaction states. | [Paper](https://arxiv.org/abs/2611.38361) |
| **Visual-to-Executable Procedural Reconstruction of Buildings** | [2026-11](https://arxiv.org/abs/2611.03143v1) | arXiv 2026 | Facade grammar and building mass model | Recovers splits and repetitions in the visible facade from a photograph, then attaches the facade program to a simple 3D building volume. | [Paper](https://arxiv.org/abs/2611.03143) |
| **Adversarial Procedural Modeling** | [2026-11](https://arxiv.org/abs/2611.40922v1) | arXiv 2026 | Probabilistic procedural programs | Pairs generator and discriminator coding agents to write and revise a reusable probabilistic program that samples complete datasets of multi-story building interiors. | [Paper](https://arxiv.org/abs/2611.40922) · [Project](https://olddelorean.github.io/APM/) |
| **HARMONY** | [2026-09](https://arxiv.org/abs/2609.26793v1) | arXiv 2026 | Blender | Reconstructs a single image as a compositional 3D scene. A VLM agent reasons hierarchically about placement (walls, then wall-mounted objects, then freestanding furniture), and silhouette and point-cloud refinement align the result with the image. Also releases the 300-scene HARMONY300 benchmark. | [Paper](https://arxiv.org/abs/2609.26793) · [Project](https://cwchenwang.github.io/harmony) · [Code](https://github.com/ShufanSun/harmony-release) · [Dataset](https://huggingface.co/datasets/ShufanSun/harmony) |
| **BIMScript** | [2026-08](https://arxiv.org/abs/2608.21447v1) | ECCV TwinWorld Workshop 2026 | Parametric building commands | Reconstructs building elements from synthetic scans and assigns material and condition attributes to each element for use in a building information model. | [Paper](https://arxiv.org/abs/2608.21447) · [Project](https://bimscriptworld.github.io/BIMScript/) |
| **SimWorlds** | [2026-07](https://arxiv.org/abs/2607.01766v1) | arXiv 2026 | Blender | Coordinates layout, physics solvers, and timing to build dynamic scenes from text. The reviewer inspects simulation state to diagnose motion failures. | [Paper](https://arxiv.org/abs/2607.01766) · [Project](https://dynsimworlds.github.io/) |
| **SceneCode** | [2026-05](https://arxiv.org/abs/2605.19587v1) | arXiv 2026 | Blender Python → simulation assets | Turns a room brief into object requests, generates part-level programs, and assembles the results into an editable scene with articulated objects. | [Paper](https://arxiv.org/abs/2605.19587) · [Project](https://scene-code.github.io/) |
| **Code-as-Room** | [2026-05](https://arxiv.org/abs/2605.18451v1) | arXiv 2026 | Blender Python | Parses objects and spatial relationships from a top-down room image, then writes code for geometry, materials, and lighting. | [Paper](https://arxiv.org/abs/2605.18451) · [Code](https://github.com/YxuanAr/Code-as-Room) |
| **SAGE** | [2026-02](https://arxiv.org/abs/2602.10116v1) | arXiv 2026 | Robotic simulation environments | Builds a scene around a requested task, such as putting a bowl on a table. Critics check that the selected objects, their placements, and their physical stability support the task. | [Paper](https://arxiv.org/abs/2602.10116) · [Project](https://research.nvidia.com/labs/dir/sage/) |
| **SceneSmith** | [2026-02](https://arxiv.org/abs/2602.09153v1) | ICML 2026 | Indoor scene simulation | Builds the room shell first, places furniture, then adds small objects. It retrieves articulated assets and estimates physical properties for simulation. | [Paper](https://arxiv.org/abs/2602.09153) · [Project](https://scenesmith.github.io/) |
| **Procedural Scene Programs** | [2025-10](https://arxiv.org/abs/2510.16147v1) | SIGGRAPH Asia 2025 | Imperative layout programs | Places each object relative to earlier objects. A program search corrects invalid layouts while preserving the proposed arrangement. | [Paper](https://arxiv.org/abs/2510.16147) |
| **SceneWeaver** | [2025-09](https://arxiv.org/abs/2509.20414v1) | NeurIPS 2025 | Blender + Infinigen | Combines a scene planner with an executor and uses feedback on intermediate scenes to revise its construction plan. | [Paper](https://arxiv.org/abs/2509.20414) · [Code](https://github.com/Scene-Weaver/SceneWeaver) |
| **MesaTask** | [2025-09](https://arxiv.org/abs/2509.22281v1) | NeurIPS 2025 | Tabletop scene graph and 3D layout | Decomposes task instructions into object inference, spatial relation reasoning, and scene graph construction, and aligns layouts with DPO for physically plausible tabletop scenes. | [Paper](https://arxiv.org/abs/2509.22281) · [Project](https://mesatask.github.io/) |
| **BuildingBlock** | [2025-05](https://arxiv.org/abs/2505.04051v1) | SIGGRAPH 2025 | JSON rule-based layout + building PCG | Turns a building description into a box-based layout, then an editable hierarchical JSON rule-based layout that building PCG uses to assemble the building. Local edits to boxes or attributes update the corresponding parts. | [Paper](https://arxiv.org/abs/2505.04051) · [Project](https://dreaming-huang.github.io/BuildingBlock-page/) · [Code](https://github.com/Tencent/BuildingBlock) · [Dataset](https://huggingface.co/datasets/dreaming-huang/buildingblock) |
| **The Scene Language** | [2024-10](https://arxiv.org/abs/2410.16770v1) | CVPR 2025 | Scene programs with multiple renderers | Infers a hierarchy of entity functions from text or an image. Words encode each entity’s class and embeddings capture its visual identity. | [Paper](https://arxiv.org/abs/2410.16770) · [Project](https://ai.stanford.edu/~yzzhang/projects/scene-language/) · [Code](https://github.com/zzyunzhi/scene-language) |
| **Infinigen Indoors** | [2024-06](https://arxiv.org/abs/2406.11824v1) | CVPR 2024 | Blender + scene constraint language | Samples furniture and room geometry procedurally. A solver places the objects under rules such as which surfaces can support them. | [Paper](https://arxiv.org/abs/2406.11824) |
| **SceneCraft** | [2024-03](https://arxiv.org/abs/2403.01248v1) | ICML 2024 | Blender | Assembles assets from a scene description, checks their spatial relationships, and reuses placement functions across scenes. | [Paper](https://proceedings.mlr.press/v235/hu24g.html) |
| **Open-Universe Indoor Scene Generation** | [2024-02](https://arxiv.org/abs/2403.09675v1) | arXiv 2024 | Layout DSL + constraint solver | Compiles language into spatial constraints, solves for object poses, and retrieves meshes to populate the layout. | [Paper](https://arxiv.org/abs/2403.09675) |
| **Holodeck** | [2023-12](https://arxiv.org/abs/2312.09067v1) | CVPR 2024 | AI2-THOR | Turns a room description into a floor plan and spatial constraints, retrieves assets, and solves for placements that satisfy the requested relationships. | [Paper](https://arxiv.org/abs/2312.09067) · [Code](https://github.com/allenai/Holodeck) |
| **3D-GPT** | [2023-10](https://arxiv.org/abs/2310.12945v1) | 3DV 2025 | Blender + Infinigen | Selects procedural functions, infers their parameters from instructions, and writes Python calls to build the scene. | [Paper](https://arxiv.org/abs/2310.12945) · [Code](https://github.com/Chuny1/3DGPT) |
| **LayoutGPT** | [2023-05](https://arxiv.org/abs/2305.15393v1) | NeurIPS 2023 | Stylesheet-like layout representation | Writes object sizes, positions, and orientations from a room description. The resulting boxes guide the placement of indoor assets. | [Paper](https://arxiv.org/abs/2305.15393) · [Code](https://github.com/UCSB-AI/LayoutGPT) |

<a name="visual-editing-and-inverse-graphics"></a>
<a name="human-ai-co-creation"></a>

### Editing and Reconstruction

| System | Release date | Publication | Runtime | How it builds or edits 3D content | Resources |
| --- | --- | --- | --- | --- | --- |
| **Treellis** | [2026-11](https://doi.org/10.1145/3830398.3830694) | UIST 2026 · Best Paper | Browser | Generates an editable assembly tree of parts, operations, and repeats. Designers can adjust part parameters directly or prompt the AI to revise a selected subtree. | [Paper](https://doi.org/10.1145/3830398.3830694) · [Project](https://www.aid-lab.org/treellis) · [Demo](https://www.treellis.art/) |
| **BlenderFORGE** | [2026-11](https://arxiv.org/abs/2611.10768v1) | NeurIPS 2026 | Blender Python | Trains open-weight vision-language models to edit scenes over multiple turns. Supervised trajectories come first, followed by reinforcement learning with rewards computed from scene state in a Blender sandbox. | [Paper](https://arxiv.org/abs/2611.10768) · [Project](https://sensetime-fvg.github.io/BlenderFORGE/) · [Data pipeline](https://github.com/SenseTime-FVG/BlenderFORGE) |
| **CoDimRecon** | [2026-09](https://arxiv.org/abs/2609.36024v1) | arXiv 2026 | Blender + IPC-based simulator | Reconstructs multi-view images as a simulation-ready scene by combining several pretrained 3D models. It is especially suited to deformable objects and codimensional representations, including curves, surfaces, and volumes. | [Paper](https://arxiv.org/abs/2609.36024) |
| **LEGO-Anything** | [2026-09](https://arxiv.org/abs/2609.36380v1) | arXiv 2026 | Blender Python | Reconstructs a scene from one image by inspecting and revising a running Blender program. Its benchmark scores visible geometry separately from rendered appearance. | [Paper](https://arxiv.org/abs/2609.36380) |
| **Recursive Code World Models** | [2026-09](https://arxiv.org/abs/2609.11499v1) | arXiv 2026 | Recursive scene programs | Reconstructs a scene from a reference image by giving individual components their own render-and-edit loop, then revisits their placement in the full scene. | [Paper](https://arxiv.org/abs/2609.11499) |
| **AgenticCADedit** | [2026-08](https://arxiv.org/abs/2609.29621v1) | arXiv 2026 | Persistent CAD session | Applies one code edit at a time, highlights affected faces or edges for inspection, and rolls back individual operations when the selection is wrong. | [Paper](https://arxiv.org/abs/2609.29621) |
| **Scenix** | [2026-08](https://arxiv.org/abs/2608.07012v1) | arXiv 2026 | Executable indoor scene programs | Uses sparse views to identify assets and refine their positions. Executing the resulting program produces an editable room. | [Paper](https://arxiv.org/abs/2608.07012) |
| **Thinking in Blender (SEIG)** | [2026-06](https://arxiv.org/abs/2606.02580v1) | arXiv 2026 | Blender | Reconstructs one image as an editable scene by refining geometry, materials, composition, and lighting in stages. | [Paper](https://arxiv.org/abs/2606.02580) |
| **Edit-As-Act** | [2026-03](https://arxiv.org/abs/2603.17583v1) | CVPR 2026 | EditLang | Expresses requested scene changes as goal predicates and produces edits with explicit preconditions and effects. | [Paper](https://arxiv.org/abs/2603.17583) · [Proceedings](https://openaccess.thecvf.com/content/CVPR2026/papers/Noh_Edit-As-Act_Goal-Regressive_Planning_for_Open-Vocabulary_3D_Indoor_Scene_Editing_CVPR_2026_paper.pdf) |
| **VIGA** | [2026-01](https://arxiv.org/abs/2601.11109v1) | arXiv 2026 | Blender Python | Alternates between writing code, rendering a scene, and inspecting differences from the target to guide the next edit. | [Paper](https://arxiv.org/abs/2601.11109) · [Code](https://github.com/Fugtemypt123/VIGA) |
| **FlexCAD** | [2024-11](https://arxiv.org/abs/2411.05823v1) | ICLR 2025 | Hierarchical CAD token sequences | Masks the field a designer wants to change and infills it, allowing edits at different levels of a CAD model’s construction history. | [Paper](https://arxiv.org/abs/2411.05823) · [Code](https://github.com/microsoft/FlexCAD) |
| **ParSEL** | [2024-05](https://arxiv.org/abs/2405.20319v1) | SIGGRAPH Asia 2024 / ACM TOG | Parametric edit program | Synthesizes edit programs from a segmented mesh and text and propagates changes to preserve geometric relations between parts. | [Paper](https://arxiv.org/abs/2405.20319) · [Project](https://bardofcodes.github.io/parsel/) |
| **BlenderAlchemy** | [2024-04](https://arxiv.org/abs/2404.17672v1) | ECCV 2024 | Blender | Proposes program edits and evaluates the renders against the visual goal. The examples show how changes to procedural materials affect a scene. | [Paper](https://arxiv.org/abs/2404.17672) · [Code](https://github.com/ianhuang0630/BlenderAlchemyOfficial) |
| **CADTalk** | [2023-11](https://arxiv.org/abs/2311.16703v1) | CVPR 2024 | CAD programs and rendered part labels | Runs a program, identifies semantic parts in rendered views, and maps those labels back to code blocks so a reader can locate the lines that build a part. | [Paper](https://arxiv.org/abs/2311.16703) · [Project](https://enigma-li.github.io/CADTalk/) |
| **Sketch2CAD** | [2020-09](https://arxiv.org/abs/2009.04927v1) | SIGGRAPH Asia 2020 | Interactive CAD modeler | Interprets each new freehand stroke against the current solid and fits a CAD operation that applies the sketched change. | [Paper](https://arxiv.org/abs/2009.04927) |

### World Models and Interaction

These systems use code to maintain world state or control interactions in 3D environments.

| System | Release date | Publication | Runtime | Role of generated code | Resources |
| --- | --- | --- | --- | --- | --- |
| **Seoul World Model 2** | [2026-12](https://arxiv.org/abs/2612.05086v1) | arXiv 2026 | GIS-grounded urban planning and dual-altitude video | Plans scenario consequences over real city geography and coordinates street-to-aerial camera controls for synchronized multi-altitude urban simulation. | [Paper](https://arxiv.org/abs/2612.05086) · [Project](https://seoul-world-model-2.github.io/) |
| **Code World Model 2.0** | [2026-11](https://arxiv.org/abs/2611.22925v1) | arXiv 2026 | Structural proxies and video renderer | Uses a proxy scene, an appearance reference, and text to control a streaming renderer. The proxy can specify coarse layout or detailed articulated geometry. | [Paper](https://arxiv.org/abs/2611.22925) · [Project](https://www.inclusion-ai.org/CodeWorldModel/) |
| **Eidetic Code World Model** | [2026-11](https://arxiv.org/abs/2611.28878v1) | arXiv 2026 | Executable geometry and 3D Gaussian appearance memory | Stores newly generated appearance in the same coordinate frame as the scene program. On revisiting a location, the renderer can recover details from the earlier visit. | [Paper](https://arxiv.org/abs/2611.28878) · [Project](https://gabrielinger.github.io/Eidetic-Code-World-Model/) |
| **AW-0 (Agentic World Action Models)** | [2026-10](https://arxiv.org/abs/2610.30136v1) | arXiv 2026 | Python skill APIs / RoboTwin 2.0 | Jointly predicts reusable Python skill programs, future video, and robot actions. Hybrid execution runs validated programs through perception and control APIs, falling back to predicted action chunks. | [Paper](https://arxiv.org/abs/2610.30136) · [Project](https://agentic-wam.github.io/) · [Code](https://github.com/ZhuoyangLiu2005/agentic-wam) · [Weights](https://huggingface.co/miniFranka/agentic-wam-pretrain-yamego3k-soup-e1) |
| **Code World Model (CWM)** | [2026-08](https://arxiv.org/abs/2608.25927v1) | arXiv 2026 | Executable world state + MiniMax-H3 | A coding agent updates persistent world state with executable programs. Frame-wise proxies compiled from that state condition a video model to generate visual observations. | [Paper](https://arxiv.org/abs/2608.25927) · [Project](https://buaacyw.github.io/cwm/) · [Inference code](https://github.com/buaacyw/code-world-model) |
| **OpenGame** | [2026-04](https://arxiv.org/abs/2604.18394v1) | arXiv 2026 | Web game engine / browser runtime | Combines reusable template and debugging skills with a game-specialized code LLM trained via execution-grounded RL to build and repair playable multi-file web games. | [Paper](https://arxiv.org/abs/2604.18394) |
| **Voyager** | [2023-05](https://arxiv.org/abs/2305.16291v1) | TMLR 2024 | Minecraft / Mineflayer | Writes and tests JavaScript skills in the game. Successful skills enter a library that later programs can call to perform longer tasks. | [Paper](https://arxiv.org/abs/2305.16291) · [Code](https://github.com/MineDojo/Voyager) |
| **Code as Policies** | [2022-09](https://arxiv.org/abs/2209.07753v1) | ICRA 2023 | Python + robot perception and control APIs | Turns instructions into policies that query object positions and call motion primitives, so a command can react to changes in the scene. | [Paper](https://arxiv.org/abs/2209.07753) |
| **CityGML Dynamizers** | [2016-10](https://isprs-annals.copernicus.org/articles/IV-2-W1/31/2016/) | ISPRS Annals 2016 | CityGML extension | Binds sensor observations and other time series to attributes of individual objects in semantic city models. | [Paper](https://isprs-annals.copernicus.org/articles/IV-2-W1/31/2016/) |

### Simulation and Animation

| System | Release date | Publication | Runtime | What the code does | Resources |
| --- | --- | --- | --- | --- | --- |
| **Program2Video** | [2026-12](https://arxiv.org/abs/2612.13678v1) | arXiv 2026 | Visual-program DSL and video renderer | Compiles spatial layout, motion, and timing into compact visual programs whose deterministic control renders condition a video diffusion model. | [Paper](https://arxiv.org/abs/2612.13678) · [Project](https://program2video.github.io/) |
| **CodeV** | [2026-12](https://arxiv.org/abs/2612.07890v1) | arXiv 2026 | 3D/4D clay proxies and video renderer | Uses hierarchical coding agents to author and execution-verify spatiotemporal proxy programs that guide fine-grained compositional video generation. | [Paper](https://arxiv.org/abs/2612.07890) |
| **SpriteStage** | [2026-10](https://arxiv.org/abs/2610.24869v1) | arXiv 2026 | Scene scripts and engine replay | Runs each scene from the preceding scene’s accepted checkpoint. Runtime feedback guides revisions before events and timing are replayed with production assets. | [Paper](https://arxiv.org/abs/2610.24869) |
| **Agentic Real2Sim** | [2026-07](https://arxiv.org/abs/2607.19190v1) | arXiv 2026 | Physics simulation | Recovers geometry, physical parameters, and trajectories from a recorded interaction, then assembles them into a runnable episode for policy evaluation. | [Paper](https://arxiv.org/abs/2607.19190) · [Project](https://agentic-real2sim.github.io) |
| **ChronoAgentic** | [2026-05](https://arxiv.org/abs/2605.14398v1) | arXiv 2026 | PyChrono | Turns a scene plan into a simulation script and repairs it using both the rendered rollout and numerical checks on the simulated trajectories. | [Paper](https://arxiv.org/abs/2605.14398) · [Project](https://uwsbel.github.io/chrono-agentic-website/) |
| **Δynamics** | [2026-05](https://arxiv.org/abs/2605.20576v1) | CVPR 2026 | Rigid-body simulator | Infers a structured scene configuration from monocular video for replaying rigid-body dynamics. | [Paper](https://arxiv.org/abs/2605.20576) |
| **Code2Video** | [2025-10](https://arxiv.org/abs/2510.01174v1) | ICML 2026 | Python / Manim | Converts a teaching topic into a storyboard and writes animation code for its scenes. The timing and visual elements can be edited in the program. | [Paper](https://proceedings.mlr.press/v306/chen26bx.html) · [Code](https://github.com/showlab/Code2Video) · [Examples](https://showlab.github.io/Code2Video/) |
| **Foam-Agent** | [2025-05](https://arxiv.org/abs/2505.04997v1) | arXiv 2025 | OpenFOAM | Builds case files from a fluid-simulation request, runs the solver, and uses errors from execution to repair the setup. | [Paper](https://arxiv.org/abs/2505.04997) · [Code](https://github.com/csml-rpi/Foam-Agent) |
| **PhysTwin** | [2025-03](https://arxiv.org/abs/2503.17973v1) | ICCV 2025 | Spring-mass simulator | Fits a deformable object and its spring-mass parameters from multiview RGB-D videos to simulate new interactions. | [Paper](https://arxiv.org/abs/2503.17973) |
| **RoboGen** | [2023-11](https://arxiv.org/abs/2311.01455v1) | ICML 2024 | Robot simulation | Constructs a task scene and breaks the task into steps. For steps learned by reinforcement learning, it generates reward code tied to the simulated state. | [Paper](https://arxiv.org/abs/2311.01455) · [Code](https://github.com/Genesis-Embodied-AI/RoboGen) |
| **GenSim** | [2023-10](https://arxiv.org/abs/2310.01361v1) | ICLR 2024 | Tabletop robot simulation | Writes programs defining new manipulation tasks and their success conditions, providing training environments for policies across multiple tasks. | [Paper](https://arxiv.org/abs/2310.01361) · [Demo](https://huggingface.co/spaces/Gen-Sim/Gen-Sim) · [Code](https://github.com/liruiw/GenSim) |

<a name="evaluation-metrics"></a>

## 📐 Evaluation Metrics

Dates refer to the linked scoring implementation or evaluation protocol.

| Property | Release date | Measure | What the evaluator inspects | Implementation or protocol |
| --- | --- | --- | --- | --- |
| **Drawing agreement (DrawScore)** | [2026-11](https://arxiv.org/abs/2611.24681v1) | Projected curve discrepancy | Compares visible and hidden edges in three orthographic views, making a misplaced hole or slot count even when its volume is small. | [Paper](https://arxiv.org/abs/2611.24681) · [Code](https://github.com/UESTC-Simon/DrawScore) |
| **Interactive behavior** | [2026-06](https://arxiv.org/abs/2606.01869v1) | Verification coverage | Runtime states and transitions observed while the evaluator interacts with the generated scene. | [StateProbe](https://arxiv.org/abs/2606.01869) |
| **Executability** | [2026-05](https://github.com/gaoypeng/3dcodebench/blob/fe881f4c15b7273aedbccb6725ec98f11f8d18d1/metrics/README.md) | Execution rate | Whether each script completes in the target runtime. | [3DCodeBench scorers](https://github.com/gaoypeng/3dcodebench/blob/main/metrics/README.md) |
| **Shape** | [2026-05](https://github.com/gaoypeng/3dcodebench/blob/fe881f4c15b7273aedbccb6725ec98f11f8d18d1/metrics/README.md) | Chamfer distance | Distances between points sampled on generated and reference surfaces. | [3DCodeBench scorers](https://github.com/gaoypeng/3dcodebench/blob/main/metrics/README.md) |
| **Appearance** | [2026-05](https://github.com/gaoypeng/3dcodebench/blob/fe881f4c15b7273aedbccb6725ec98f11f8d18d1/metrics/README.md) | Multi-view image similarity | Corresponding renders of the generated and reference assets. Camera placement affects the comparison. | [3DCodeBench scorers](https://github.com/gaoypeng/3dcodebench/blob/main/metrics/README.md) |
| **CAD requirements** | [2026-05](https://arxiv.org/abs/2605.07807v1) | Test pass rate | Predicates over a solid's geometry and topology, derived from the design brief. | [CADTests](https://github.com/dimitrismallis/CADTestBench) |

<a name="development-tools"></a>

## 🛠️ Tools

| Tool | Release date | Description | Resources |
| --- | --- | --- | --- |
| **Vision-as-a-Tool (VHarness)** | [2026-11](https://arxiv.org/abs/2611.17797v1) | Gives coding agents access to an external vision model. In the image-to-3D task, the agent compares Blender renders with reference views and uses the differences to revise its Python script. | [Paper](https://arxiv.org/abs/2611.17797) · [Code](https://github.com/TidalHarley/Vision-as-a-Tool) · [Project](https://vision-as-a-tool.github.io/) |
| **sand3d** | [2026-11](https://github.com/Sandflow-ai/sand3d/releases/tag/v1.6.1) | A Python library over Blender's `bpy` for writing 3D objects as short programs of named profiles, solids, edits, joints, and assemblies. LLMs can generate it with fewer tokens than Blender Python or CadQuery, and the same program always produces an identical mesh. Exports GLB, URDF, USD, IFC, OBJ, and STL. | [Code](https://github.com/Sandflow-ai/sand3d) · [Docs](https://sand3d.sandflow.ai/) · [Datasets](https://huggingface.co/collections/Sandflow/sand3d-6aec268fbdcd3bc174236168) · [Project](https://sandflow.ai/sand3d/) |
| **Mint Three.js Skills & QA** | [2026-11](https://github.com/mintdotgg/mint-threejs-qa/commit/4fa8a78f4355a504028adf576e5c50fb753f5c13) | Helps coding agents build Three.js scenes and check the rendered WebGL canvas with Playwright. The inspector captures screenshots, canvas measurements, and browser errors. | [Skills](https://github.com/mintdotgg/mint-threejs-skills) · [QA](https://github.com/mintdotgg/mint-threejs-qa) · [MCP docs](https://mcp.mint.gg/docs) |
| **threenative-sculpt-mcp** | [2026-08](https://www.npmjs.com/package/threenative-sculpt-mcp/v/0.1.0) | Provides twelve fail-closed MCP tools that turn a reference image into procedural Three.js source. The generated code belongs to the user and can be edited like any other script. | [Code](https://github.com/ThreeNativeHQ/threenative-sculpt-mcp) · [Package](https://www.npmjs.com/package/threenative-sculpt-mcp) |
| **CADIR** | [2026-08](https://arxiv.org/abs/2608.00891v1) | Records operations, parameter dependencies, and selected edges and faces in a construction graph. Adapters rebuild editable feature histories in FreeCAD, SolidWorks, and Fusion 360. | [Paper](https://arxiv.org/abs/2608.00891) |
| **ProcFunc** | [2026-04](https://arxiv.org/abs/2604.26943v1) | Provides composable Python functions for Blender geometry and materials. A generator can reuse a component to build different objects or furnish different rooms. | [Paper](https://arxiv.org/abs/2604.26943) · [Code](https://github.com/princeton-vl/procfunc) |
| **MCP for Blender** | [2025-03](https://github.com/ahujasid/mcp-for-blender/commit/320461d2fec4f911b5fa73272d4c5cc3c496bc46) | Connects a coding agent to a running Blender session to inspect objects and execute Python edits. | [Code](https://github.com/ahujasid/mcp-for-blender) |
| **Infinigen** | [2023-06](https://arxiv.org/abs/2306.09310v1) | Generates Blender assets and scenes from procedural rules. Researchers can reuse its generators to sample variations of the same asset or scene. | [Code](https://github.com/princeton-vl/infinigen) · [Project](https://infinigen.org/) |
| **CQ-editor** | [2020-05](https://github.com/CadQuery/CQ-editor/releases/tag/0.1) | Provides a graphical debugger for CadQuery. Step through a generated script to see which operation changes a face, edge, or solid. The date is for the stable 0.1 release. | [Code](https://github.com/CadQuery/CQ-editor) |
| **DiffTaichi** | [2019-10](https://arxiv.org/abs/1910.00935v1) | Differentiates through a physical simulator by generating gradient kernels for its steps and replaying them in reverse, enabling optimization of the simulator’s inputs. | [Paper](https://arxiv.org/abs/1910.00935) |

<a name="related-collections"></a>

## 📚 Related Collections

| Collection | Release date | Description | Resources |
| --- | --- | --- | --- |
| **Awesome 3D Skills** | [2026-11](https://github.com/zhuyansen/awesome-3d-skills/blob/bf2344b7d58acd3a8e7a702effce6e2824d97ded/README.md) | Catalogs agent integrations for Blender, CAD systems, and game engines. | [Repository](https://github.com/zhuyansen/awesome-3d-skills) |
| **Awesome Code as X** | [2026-09](https://github.com/kkakkkka/awesome-code-as-x/blob/ac951e90bc000ceed89bcdc6add960af403fb392/README.md) | Covers executable representations for agents. Its *Code as World* section includes scene and simulation programs. | [Repository](https://github.com/kkakkkka/awesome-code-as-x) |
| **Awesome AIGC 3D** | [2023-11](https://github.com/hitcslj/Awesome-AIGC-3D/blob/7ddf2592ed42d47e05defd23908ac85f3e04c000/README.md) | Organizes 3D generation research by asset type and production stage. Its survey tables inspired the format of this collection. | [Repository](https://github.com/hitcslj/Awesome-AIGC-3D) |

<a name="contributing"></a>

## 🤝 Contributing

To add a resource or correct an entry, see the [contribution guide](how-to-PR.md). You can also join the [3D Coding WeChat group](assets/community.md).

*Release date* links point to the first arXiv submission, online publication, software release, or dataset upload.

This collection is available under the [MIT License](LICENSE). Linked papers, datasets, and software carry their own terms.

<a name="citation"></a>

## 🔖 Citation

[**3D Coding: Foundations, Representations, Methods, Benchmarks, and Applications**](https://arxiv.org/abs/2612.17181) · [**PDF (v2)**](paper/3D-Coding-Survey.pdf)

```bibtex
@misc{he20263dcodingfoundationsrepresentations,
  title={3D Coding: Foundations, Representations, Methods, Benchmarks, and Applications},
  author={Junwei He and Hongbo Ma and Qinfeng Xiao and Jiakui Hu and Heyuan Li and
          Xiangchen Yin and Meng Luo and Runyi Yang and Liaoyuan Fan and Yapeng Mi and
          Song Wang and Yanjun Zhao and Yuanhao Su and Xiao Cui and Jie Huang and
          Zhe Cao and Dubing Chen and Sibo Wang and Shuangkang Fang and
          Guanting Dong and Guanyu Jiang and Rui Huang and Yiwu Zhong and
          Yanye Lu and Xiaoguang Han and Chenfanfu Jiang and Hao Zhang and
          Peter Wonka and Yizhou Yu and Houqiang Li and Ping Luo and
          Marc Pollefeys and Luc Van Gool},
  year={2026},
  eprint={2612.17181},
  archivePrefix={arXiv},
  primaryClass={cs.GR},
  url={https://arxiv.org/abs/2612.17181},
}
```

<details>
<summary>Cite the collection</summary>

[Citation file](CITATION.cff)

```bibtex
@misc{awesome3dcoding2026,
  author = {{Awesome-3D-Coding contributors}},
  title  = {{Awesome-3D-Coding}},
  year   = {2026},
  url    = {https://github.com/Halley-Lab/Awesome-3D-Coding}
}
```

</details>
