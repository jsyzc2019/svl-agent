<p align="center">
  <picture>
    <source media="(max-width: 480px)" srcset="assets/identity/puzzle-mobile.svg">
    <img src="assets/identity/puzzle.svg" width="100%" alt="RSI-Index: five capability domains for evaluating research agents.">
  </picture>
</p>

<p align="center"><sub><b>English</b> · <a href="README.zh-CN.md">简体中文</a></sub></p>

<h1 align="center">
  <a href="https://rsi-index.sh/"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/identity/rsi-index-dark.svg">
    <img src="assets/identity/rsi-index.svg" alt="RSI INDEX" width="173" height="36">
  </picture></a>
</h1>
<p align="center"><strong>Large-Scale Evaluation Infrastructure for Recursive Self-Improvement</strong></p>

<p align="center">📄 <a href="https://arxiv.org/pdf/2612.23623"><b>arXiv paper</b></a> &nbsp; · &nbsp; 🌐 <a href="https://rsi-index.sh/"><b>Project website</b></a></p>

<p align="center">
  <a href="#domains"><img alt="13 benchmarks" src="assets/badges/suites.svg" height="25"></a>
  <a href="#task-packages"><img alt="104 tasks" src="assets/badges/tasks.svg" height="25"></a>
  <a href="#run-a-task"><img alt="Harbor task format" src="assets/badges/harbor.svg" height="25"></a>
</p>

Research agents need more than a good first answer: they must experiment, learn from feedback, and improve their work over hours. Measuring that ability is difficult when benchmarks use different environments, hardware, budgets, and metrics. **RSI-Index brings 104 tasks from 13 benchmarks into a shared evaluation suite**, spanning general problem-solving, engineering, science, AI research, and AI infrastructure.

- 🧩 **Broad coverage**

  Evaluate sustained research and engineering across five capability domains.

- 🛠️ **Reusable task packages**

  Harbor-compatible instructions, environment recipes, resource budgets, and native task evaluators.

- 📊 **Comparable outcomes**

  The accompanying scoring protocol normalizes native metrics and combines benchmark scores into one index.

**Choose a task, prepare its environment, and put your agent to the test.**

**Contents**

[🧩 Capability Domains](#domains) · [🔁 RSI and Evaluation](#rsi) · [🚀 Run a Task](#run-a-task) · [➕ Add a Task Package](#add-task-package) · [📦 Task Packages](#task-packages) · [🗂️ Repository Structure](#repository-structure) · [📚 Citation](#citation) · [⚖️ License](#license)

<a id="domains"></a>

## 🧩 Capability Domains

| Domain | Benchmarks | Tasks | What agents improve |
|---|---|---:|---|
| General Long-Horizon Tasks | [Terminal-Bench 2.1](tasks/general-long-horizon-tasks/Terminal-Bench%202.1/), [RSI-Exam](tasks/general-long-horizon-tasks/RSI-Exam/) | 20 | Multi-stage terminal workflows and solutions across domains |
| AI for Engineering | [OPT-Bench](tasks/ai-for-engineering/OPT-Bench/), [Frontier-Eng](tasks/ai-for-engineering/Frontier-Eng/) | 16 | Combinatorial solvers, predictive pipelines, and engineering designs |
| AI for Science | [Terminal-Bench-Science](tasks/ai-for-science/Terminal-Bench-Science/), [ASI-Bench](tasks/ai-for-science/ASI-Bench/), [NatureBench](tasks/ai-for-science/NatureBench/) | 25 | Scientific inference, simulations, and molecular and clinical prediction |
| AI for AI Research | [PaperBench](tasks/ai-for-ai-research/PaperBench/), [PostTrainBench](tasks/ai-for-ai-research/PostTrainBench/), [MLS-Bench](tasks/ai-for-ai-research/MLS-Bench/) | 18 | Paper replications, post-training methods, and time-series learning |
| AI for AI Infrastructure | [KernelBench-Verified](tasks/ai-for-ai-infrastructure/KernelBench-Verified/), [FlashInfer-Bench](tasks/ai-for-ai-infrastructure/FlashInfer-Bench/), [KernelGenBench](tasks/ai-for-ai-infrastructure/KernelGenBench/) | 25 | GPU operators and kernels for model training and inference |

<a id="rsi"></a>

## 🔁 RSI and Evaluation

**Recursive self-improvement (RSI)** concerns AI systems improving capabilities that support further improvement. This suite evaluates a core ingredient: building a candidate, measuring its behavior, and using feedback to revise it under a fixed resource budget.

| Ability | What the tasks exercise |
|---|---|
| Experimentation | Form hypotheses, run tests, and interpret feedback |
| Solution refinement | Debug failures and improve correctness or performance |
| Research judgment | Allocate time and compute, compare candidates, and select a final artifact |

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/workflow/novix-en-mobile.svg">
    <img src="assets/workflow/novix-en.svg" width="100%" alt="Evaluation design: task packages, Novix research execution, isolated verification of frozen submissions, metric normalization, and the RSI-Index.">
  </picture>
</p>

The diagram shows the Novix evaluation design described in the accompanying research. RSI-Index normalizes task metrics, weights tasks by difficulty within benchmarks, and averages the 13 benchmark scores into a **0–100 index**. Final artifact scores measure outcomes; trajectories provide evidence of the improvement process. A score alone does not establish recursive improvement or persistent learning.

<a id="run-a-task"></a>

## 🚀 Run a Task

Run your agent on one task, from environment setup to final evaluation. Replace the command placeholders with your own values; the examples below use the AES-128 task from Frontier-Eng.

### 1. Set up the evaluation environment

Clone the repository, create a Python 3.12 environment with [uv](https://docs.astral.sh/uv/getting-started/installation/), and install Harbor. The final command checks Docker access for local execution.

```bash
command -v uv >/dev/null || { echo "Install uv first: https://docs.astral.sh/uv/getting-started/installation/" >&2; exit 1; }
git clone https://github.com/Novix-Lab/RSI-Index.git
cd RSI-Index
uv venv --python 3.12
source .venv/bin/activate
uv pip install harbor
harbor --version
docker info
```

### 2. Choose a task for your agent

Find a task in your target benchmark. For `<benchmark>`, use a benchmark name such as `Frontier-Eng`; short codes such as `OPT` also work.

```bash
python scripts/tasks.py list --bench "<benchmark>"
```

Inspect the selected task’s package metadata before preparing the run. Replace `<task>` with its name from the listing, such as `AES-128`.

```bash
python scripts/tasks.py show "<task>"
```

### 3. Prepare the task workspace

Unpack the task, e.g. `AES-128` for `<task>`.

```bash
python scripts/tasks.py unpack "<task>" --out work --require-assets
```

| Parameter | Purpose |
|---|---|
| `--out work` | Extract the task under `work/`. |
| `--require-assets` | Fail if files declared in the asset lock are missing. |
| `--fetch` | Download supported public files listed in the asset lock. |
| `--asset-dir ./authorized-assets` | Restore assets staged in this local directory. |

Before running, check `task.toml` for CPU/GPU, memory, and time limits, and the runtime handout for required data, services, and credentials. If the task requires Novix-specific workspace mounts or a separate verifier container, configure your runner to provide them. See the [runtime guide](docs/running.md) for details.

### 4. Run the agent evaluation

With the task environment and provider credentials configured, launch your chosen agent and model.

```bash
harbor run \
  --path "<task-directory>" \
  --agent "<agent>" \
  --model "<provider/model>"
```

Example values for the placeholders are listed below. The agent and model pair is also used in [Harbor's examples](https://github.com/harbor-framework/harbor).

| Placeholder | Example |
|---|---|
| `<task-directory>` | `work/Cryptographic_AES-128-passed`, printed when unpacking `AES-128` |
| `<agent>` | `claude-code` |
| `<provider/model>` | `anthropic/claude-opus-5-5` |

Harbor runs the agent under the task's limits and invokes final verification after it exits.

### 5. Inspect the outcome

Open the job viewer to review the task reward, execution logs, and agent trajectory.

```bash
harbor view ./jobs
```

Task rewards follow their native scoring contracts. The full RSI-Index additionally requires the research protocol's normalization and aggregation across benchmarks.

### Optional local checks

These checks run from the repository root with Python 3.11+ and the standard library. They require no Docker, GPU, or model API.

**Verify the package catalog**

Check all archive checksums and catalog entries before a batch evaluation. Expected: `Verified 104 task packages across 13 benchmarks.`

```bash
python3 scripts/tasks.py verify
```

**Run the local smoke example**

Exercise the OPT-01 workflow with a simple built-in candidate: one public check followed by final scoring over five instances. This is independent of your selected task and does not launch an agent. Success ends with `OPT-01 public smoke passed`.

```bash
python3 scripts/smoke.py --full
```

<a id="add-task-package"></a>

### Add a task package

Prepare a task with the core Harbor layout in the Task Packages section, its dependencies, source revision, and applicable licenses. For example, prepare an AES-128 variant in the extracted directory and use these values:

| Placeholder | Example |
|---|---|
| `<benchmark>` | `Frontier-Eng` |
| `<task-title>` | `AES-128 Variant`, a new task title |
| `<source-directory>` | `./work/Cryptographic_AES-128-passed`, after preparing your variant there |

Register the clean source directory, then verify the catalog before opening a pull request:

```bash
python scripts/add_package.py \
  --bench "<benchmark>" --task "<task-title>" --source "<source-directory>"
python scripts/tasks.py verify
```

Use `--replace` to update an intact registered package. Keep experiment outputs outside the repository. For setup issues, include the task name, command, and diagnostic output in a GitHub issue. The [contribution guide](docs/add-benchmark.md) covers packaging and asset conventions.

<a id="task-packages"></a>

## 📦 Task Packages

All **104 packages** share one catalog, `manifests/packages.json`. Browse the benchmarks below; each task page links to its `.tgz` archive.

| Benchmark | Tasks | Domain |
|---|---:|---|
| [Terminal-Bench 2.1](tasks/general-long-horizon-tasks/Terminal-Bench%202.1/) | 10 | General Long-Horizon Tasks |
| [RSI-Exam](tasks/general-long-horizon-tasks/RSI-Exam/) | 10 | General Long-Horizon Tasks |
| [OPT-Bench](tasks/ai-for-engineering/OPT-Bench/) | 10 | AI for Engineering |
| [Frontier-Eng](tasks/ai-for-engineering/Frontier-Eng/) | 6 | AI for Engineering |
| [Terminal-Bench-Science](tasks/ai-for-science/Terminal-Bench-Science/) | 8 | AI for Science |
| [ASI-Bench](tasks/ai-for-science/ASI-Bench/) | 10 | AI for Science |
| [NatureBench](tasks/ai-for-science/NatureBench/) | 7 | AI for Science |
| [PaperBench](tasks/ai-for-ai-research/PaperBench/) | 5 | AI for AI Research |
| [PostTrainBench](tasks/ai-for-ai-research/PostTrainBench/) | 8 | AI for AI Research |
| [MLS-Bench](tasks/ai-for-ai-research/MLS-Bench/) | 5 | AI for AI Research |
| [KernelBench-Verified](tasks/ai-for-ai-infrastructure/KernelBench-Verified/) | 10 | AI for AI Infrastructure |
| [FlashInfer-Bench](tasks/ai-for-ai-infrastructure/FlashInfer-Bench/) | 5 | AI for AI Infrastructure |
| [KernelGenBench](tasks/ai-for-ai-infrastructure/KernelGenBench/) | 10 | AI for AI Infrastructure |

Each task bundle uses the following core Harbor directory structure:

```text
task/
├── instruction.md          # Objective, constraints, and submission contract
├── task.toml               # Resources and execution limits
├── environment/
│   └── Dockerfile          # Task environment
└── tests/
    └── test.sh             # Verification entry point
```

Packages may also include reference solutions, runtime handouts, licenses, provenance, and an `assets.lock.json` for external files. Follow each package's submission and verification contract; adapted task rewards may differ from official upstream leaderboard scores.

<a id="repository-structure"></a>

## 🗂️ Repository Structure

| Location | Contents |
|---|---|
| `tasks/` | Task bundles. Organized as Domain → benchmark → task packages. Also contains special instructions for each benchmark. |
| `manifests/packages.json` | Unified package catalog, checksums, and provenance |
| `manifests/taxonomy.json` | Five-domain benchmark classification and study allocations |
| `scripts/` | Package lookup, verification, extraction, registration, and local smoke check |
| `docs/` | Runtime requirements, contribution guides, and benchmark scoring notes |
| `assets/` | Overview graphics, workflow diagrams, icons, and badges |
| `licenses/` | Upstream license texts and notices |

<a id="citation"></a>

## 📚 Citation

If you use these task packages in your research, cite this software release:

```bibtex
@software{novix_rsi_index,
  author = {{Novix Lab}},
  title = {{RSI-Index: Large-Scale Evaluation Infrastructure for Recursive Self-Improvement}},
  url = {https://github.com/Novix-Lab/RSI-Index}
}
```

<a id="license"></a>

## ⚖️ License and Credits

Original tooling and documentation are licensed under **Apache-2.0**. Benchmark code, datasets, papers, and models retain their upstream licenses and access terms. Package archives retain applicable attribution and notices; `THIRD_PARTY.md` records source revisions and license scope, and `licenses/` contains the corresponding texts. Cite the upstream benchmarks you use alongside RSI-Index.
