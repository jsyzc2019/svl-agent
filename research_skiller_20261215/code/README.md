<div align="center">

# SKILLER

### Language-Level Reinforcement Learning for Reusable Skill Extraction in Small Language Models

[![arXiv](https://img.shields.io/badge/arXiv-2608.10538-b31b1b.svg)](https://arxiv.org/abs/2608.10538)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![Benchmarks](https://img.shields.io/badge/Benchmarks-5-4C8BF5.svg)](#benchmark-adapters)
[![License: PolyForm Noncommercial](https://img.shields.io/badge/License-PolyForm%20Noncommercial-6B7280.svg)](LICENSE)

</div>

SKILLER is a language-level reinforcement learning framework for generating
executor-specific agent skills. It treats a textual skill as the policy, a
small language model agent loop as the environment, and verifier-grounded
natural-language feedback as the learning signal. The actor and critic improve
the skill without updating the executor's model weights.

This repository contains the public training and evaluation code, benchmark
adapters, prompt templates, configuration templates, and fixed skill snapshots
used by the paper.

## Method Overview

For a task instance, SKILLER repeatedly applies the following loop:

1. **Execute.** The target small model follows the current skill in the
   benchmark environment.
2. **Verify.** The benchmark verifier scores the resulting trajectory and
   artifacts.
3. **Diagnose.** A critic compares the task, rollout, reference evidence,
   current skill, and verifier result to identify the earliest causal error.
4. **Update.** An actor converts the diagnosis into bounded edits while
   preserving instructions that already work.
5. **Retain or restore.** The updated skill is evaluated and saved, with
   checkpoint restoration available when an update causes regression.

All policy state, feedback, memory, and updates are represented in natural
language. Skills follow the standard directory structure centered on a
`SKILL.md` file, with optional scripts, references, and assets.

## Benchmark Adapters

| Directory | Benchmark | Included functionality |
|---|---|---|
| [`clean_nlrl_skllsbench/`](clean_nlrl_skllsbench/) | [SkillsBench](https://github.com/benchflow-ai/skillsbench) | Task-local skill training, Docker execution, official verifier integration, and no-skill or human-authored baselines |
| [`clean_nlrl_swe/`](clean_nlrl_swe/) | [SWE-Skills-Bench](https://github.com/GeniusHTX/SWE-Skills-Bench) | Repository editing tools, per-task Docker sandboxes, iterative skill training, and execution-based evaluation |
| [`skilllearnbench/`](skilllearnbench/) | [SkillLearnBench](https://github.com/cxcscmu/SkillLearnBench) | Fixed skill snapshots for all compared methods and a Docker-based evaluation runner for Qwen3.5 executors |
| [`gaia/`](gaia/) | [GAIA](https://huggingface.co/datasets/gaia-benchmark/GAIA) | Search, document, code, and attachment tools with train and held-out evaluation splits |
| [`earthbench_g2/`](earthbench_g2/) | [EarthBench](https://github.com/opendatalab/Earth-Agent) | Earth-observation tools, fixed train and test splits, and evaluation of released skill snapshots |

Each adapter has its own README because the upstream datasets, Docker images,
tool dependencies, and evaluation protocols differ.

## Repository Contents

The public package includes:

- SKILLER actor, critic, executor, memory, and checkpoint logic
- benchmark-specific task and tool adapters
- prompt templates used for bootstrap, criticism, and skill modification
- configuration templates with empty credentials
- evaluation and result-analysis entry points
- released skill snapshots for SKILLER and the evaluated baselines

The package intentionally excludes:

- benchmark data governed by upstream distribution terms
- cached attachments and third-party repositories
- Docker task workspaces and model weights
- API keys, private endpoints, proxy settings, and machine-specific paths
- generated trajectories, model outputs, logs, and historical run directories

See each adapter's `DATA_NOT_INCLUDED.md` for the exact external inputs it
expects.

## Installation

Clone the repository and choose one benchmark adapter:

```bash
git clone https://github.com/DANG-ai/SKILLER.git
cd SKILLER
```

Create a separate virtual environment for each adapter. The benchmark stacks
have different dependency and Docker requirements, so there is intentionally
no single repository-wide requirements file.

```bash
cd clean_nlrl_skllsbench
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Common prerequisites are:

- Python 3.10 or newer
- Docker for SkillsBench, SWE-Skills-Bench, and SkillLearnBench evaluation
- an OpenAI-compatible endpoint for the small-model executor
- an OpenAI-compatible endpoint or supported CLI for the actor and critic
- benchmark-specific datasets and credentials described by each adapter

## Model and Credential Configuration

Configuration files contain no real endpoint or secret. Prefer environment
variables so credentials never enter version control. The core adapters use
role-specific variables such as:

```bash
export NLRL_ACTOR_MODEL="your-actor-model"
export NLRL_ACTOR_BASE_URL="https://provider.example/v1"
export NLRL_ACTOR_API_KEY="your-token"

export NLRL_CRITIC_MODEL="your-critic-model"
export NLRL_CRITIC_BASE_URL="https://provider.example/v1"
export NLRL_CRITIC_API_KEY="your-token"

export NLRL_EXECUTOR_MODEL="your-executor-model"
export NLRL_EXECUTOR_BASE_URL="http://127.0.0.1:8000/v1"
export NLRL_EXECUTOR_API_KEY="EMPTY"
```

Variable names differ slightly in the GAIA and SkillLearnBench launchers.
Follow the README inside the selected adapter and start with a dry run or a
single task before launching a full benchmark.

## Reproducing the Experiments

The recommended workflow is:

1. Install one adapter's dependencies.
2. Download the corresponding upstream benchmark data.
3. Copy or edit its configuration template with local paths and endpoint
   names.
4. Run the adapter's data preparation or conversion command.
5. Execute a one-task smoke test.
6. Launch the full training or evaluation matrix.
7. Summarize the generated run directory with the supplied analysis script.

Detailed commands are available here:

- [SkillsBench reproduction](clean_nlrl_skllsbench/README.md)
- [SWE-Skills-Bench reproduction](clean_nlrl_swe/README.md)
- [SkillLearnBench reproduction](skilllearnbench/README.md)
- [GAIA reproduction](gaia/README.md)
- [EarthBench reproduction](earthbench_g2/README.md)

Exact scores can depend on the model server, decoding implementation, Docker
runtime, network-access policy, and upstream benchmark revision. Use the
released configuration values and fixed skill snapshots when comparing with
the paper.

## Data and Artifact Policy

Do not commit `.env` files or populated API keys. Generated `runs/`, `output/`,
`runtime_state/`, dataset caches, and third-party checkouts are ignored by the
repository-level `.gitignore`.

The reference trajectories used during skill optimization are training-only
evidence. Executors do not receive oracle solution directories or hidden
verifier content. Benchmark-specific anti-leakage checks are documented in the
adapter READMEs.

## License and Third-Party Components

SKILLER-specific code and released artifacts are available under the
[PolyForm Noncommercial License 1.0.0](LICENSE). Third-party benchmark code and
bundled components retain their original copyright notices and licenses.
Review the license files in the relevant subdirectories before redistribution.

## Contact

Please use [GitHub Issues](https://github.com/DANG-ai/SKILLER/issues) for
reproducibility questions and bug reports.

## Citation

If you find SKILLER useful in your research, please cite our paper:

```bibtex
@article{dang2026skiller,
  title   = {SKILLER: Language-Level Reinforcement Learning for Reusable Skill Extraction in Small Language Models},
  author  = {Dang, Chenhao and Xiong, Siyuan and He, Conghui and Li, Weijia},
  journal = {arXiv preprint arXiv:2608.10538},
  year    = {2026},
  url     = {https://arxiv.org/abs/2608.10538}
}
```
