WorldTruth
Benchmarking Failure Fidelity in Robotic World Models
WorldMind Team
GitHub
|
Project Page
|
Paper
|
Hugging Face
|
Live Leaderboard
The robot fails. The world model predicts success.
Can we trust it?
WorldTruth
is a benchmark for failure fidelity in robotic world models, powered by an automated multi-agent construction harness. Through iterative programming, simulation, review, and revision, WorldTruth makes failure scenarios
controllable, verifiable, and extensible
, enabling precise failure simulation and systematic evaluation across an expanding range of failure definitions.
📑 Table of Contents
Abstract
|
News
|
Release Checklist
|
Highlights
|
Live Leaderboard
Getting Started
|
Contact
|
Citation
|
Contributors
📝 Abstract
Robotic world models simulate action consequences for planning and policy evaluation. When they simulate successful outcomes for failed robot actions, this success hallucination obscures risks and leads to overly optimistic policy assessments. To address this problem, we introduce a benchmark for evaluating whether world models faithfully simulate robot action failures.
We propose a failure mode taxonomy comprising approach and localization failures, contact and grasping failures, motion and bimanual coordination failures, and placement failures. Scenarios cover object handling, bimanual manipulation, and other tabletop operations. Building on this taxonomy, an agent-driven harness constructs and reviews robot executions through iterative task-program refinement, yielding a benchmark of 506 task-specific failure-mode templates.
We then establish an evaluation framework covering visual fidelity, temporal stability, action consistency, physical consistency, and failure-event consistency. We evaluate text-conditioned and action-conditioned world models on our benchmark alongside successful scenarios for comparison, and analyze the limitations of existing world models.
📰 News
Dec 11, 2026
· Released the evaluation code for both tracks.
Dec 9, 2026
· Published the
WorldTruth paper
on arXiv.
Dec 8, 2026
· Published the
Track A challenge dataset
on Hugging Face.
Dec 4, 2026
· Launched the
project page and leaderboard
.
📦 Release Checklist
Paper (arXiv)
Project Page
Live Leaderboard
Hugging Face Dataset
Evaluation Code
Construction Harness
Review UI
✨ Highlights
Benchmark Scale.
506 executable and reusable failure templates covering 50 manipulation tasks and 14 failure modes.
Controllable Failures.
Precisely construct specified failures across different manipulation stages and mechanisms.
Verifiable Failures.
Recorded executions undergo independent agent review and human verification to confirm target failures and subsequent robot actions.
Extensible Construction.
An automated multi-agent harness supports continuous expansion through new failure definitions and reusable simulation programs.
Failure Fidelity Metrics.
Five newly defined agent-driven metrics assess action consistency, physical consistency, and failure-event consistency.
Dual Evaluation Tracks.
Systematically evaluate both action-conditioned and text-conditioned world models.
Explore failure cases
to see how predictions compare with reference videos.
🏆 Live Leaderboard
View the full leaderboard · 15 model configurations
🚀 Getting Started
Use Python 3.10 or later.
git clone https://github.com/worldtruth-benchmark/WorldTruth.git
cd
WorldTruth
python -m pip install -e
.
Try the evaluator offline with two synthetic videos and fixed judge responses.
worldtruth-demo outputs/demo
worldtruth-evaluate outputs/demo/pairs.csv --track A --metrics VAM VSD WPA OPA FEP \
  --judge-responses outputs/demo/judge-responses.json \
  --output outputs/demo/scores.json
Resource
Purpose
Contents
🎯
Challenge Data
Generate and submit Track A predictions
Initial frames, robot actions, end-effector poses, and
submission guide
📊
Evaluation Guide
Evaluate Track A and Track T predictions
Offline demo, metric definitions, evaluation scripts, and judge prompts
🛠️
Construction Guide
(Coming soon)
Construct and verify failure scenarios
Failure taxonomy, executable templates, construction harness, and review UI
✉️ Contact
For questions about WorldTruth or leaderboard submissions, contact Wentao Tan at
tan.wt.lucky@gmail.com
.
📖 Citation
@article
{
worldtruth2026
,
title
=
{
WorldTruth: Benchmarking Failure Fidelity in Robotic World Models
}
,
author
=
{
{WorldMind Team}
}
,
year
=
{
2026
}
,
journal
=
{
arXiv preprint arXiv:2612.11851
}
,
url
=
{
https://arxiv.org/abs/2612.11851
}
}
🙏 Contributors
Wentao Tan, Lei Zhu, Yang Sun, Zhe Li, Bowen Wang, Zequn Wang, Wenhao Liu, Xuebin Fang, Xin Li, Fengling Li, Heng Tao Shen