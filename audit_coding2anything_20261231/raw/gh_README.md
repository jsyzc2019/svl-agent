# Coding2Anything

**Code as an Interface for Generation**

> 🏆 **[#1 on Hugging Face Daily Papers](https://huggingface.co/papers/date/2026-12-10)** · December 10, 2026

[arXiv:2612.11844](https://arxiv.org/abs/2612.11844) · [HTML (v2)](https://arxiv.org/html/2612.11844v2) · [PDF](https://arxiv.org/pdf/2612.11844) · [Hugging Face](https://huggingface.co/papers/2612.11844)

**Latest revision:** [arXiv v2](https://arxiv.org/abs/2612.11844v2) · December 10, 2026. [First version (v1)](https://arxiv.org/abs/2612.11844v1)

Coding agents can write and execute programs to create artifacts, construct environments, and operate tools. This survey examines how those programs specify what happens, how execution provides feedback, and how to evaluate whether the resulting artifact or action satisfies the user’s request.

[中文导读](README.zh-CN.md) · [Literature updates](LITERATURE_UPDATES.md) · [Domains](#read-by-domain) · [Figures](#figures) · [Companion materials](#companion-materials) · [Citation](#citation)

## Figures

### How Coding2Anything works

![Coding2Anything framework linking user requests, executable code, domain tools, and verified outputs](coding2anything-framework.png)

The framework traces how a coding agent turns task intent into programs that run in domain-specific tools and produce observable results.

<details>
<summary>Research landscape and open questions</summary>

![Research landscape across seven application domains](research-landscape.png)

![Research questions on reliability, persistence, transfer, and value](research-questions.png)

</details>

## Read by domain

| Application domain | Examples covered |
| --- | --- |
| [Software engineering](https://arxiv.org/html/2612.11844v2#S5.SS1) | Repository repair, tests, and maintained projects |
| [Web applications and software operation](https://arxiv.org/html/2612.11844v2#S5.SS2) | Building web applications and controlling existing software |
| [Documents, design, and data expression](https://arxiv.org/html/2612.11844v2#S5.SS3) | Editable documents, visual design, and data visualization |
| [Audio and video](https://arxiv.org/html/2612.11844v2#S5.SS4) | Music, animation, and video editing |
| [CAD and 3D design](https://arxiv.org/html/2612.11844v2#S5.SS5) | Parametric modeling and assembly reconstruction |
| [Games, embodiment, and simulation](https://arxiv.org/html/2612.11844v2#S5.SS6) | World generation, robot control, and simulation |
| [Research software and scientific workflows](https://arxiv.org/html/2612.11844v2#S5.SS7) | Reproducible analysis, experiments, and formal reasoning |

For cross-domain comparisons, see [Methodologies](https://arxiv.org/html/2612.11844v2#S3), [Benchmarks and Empirical Performance](https://arxiv.org/html/2612.11844v2#S4), and [Discussion and Future Directions](https://arxiv.org/html/2612.11844v2#S6).


## Companion materials

- [Offline reference explorer](https://raw.githubusercontent.com/OpenDCAI/Coding2Anything/main/reference-explorer.html). Download the HTML and open it in a browser to filter references and export a CSV.
- [Curated reading catalog](catalog-evidence.md). Browse evidence notes for 71 selected works, or download the [catalog JSON](papers.json) and [domain definitions](domains.json).
- [December 3 bibliography snapshot](manuscript-references-2026-12-03.md). This historical index is separate from the [published paper bibliography](https://arxiv.org/html/2612.11844v2#bib).
- [Companion ZIP](https://raw.githubusercontent.com/OpenDCAI/Coding2Anything/main/coding2anything-companion.zip). Download the explorer, data, evidence notes, and companion figures together.
- [Scope](scope.md) and [evidence policy](evidence-policy.md). See how works are classified and what was checked.

## Contribute

If you find a missing paper, benchmark, or correction, [open an issue](https://github.com/OpenDCAI/Coding2Anything/issues/new). See the [contribution guide](CONTRIBUTING.md) for what to include.

## Authors

Ke Wang, Jingtong Tan, Chengyu Shen, Zhen Hao Wong, Runming He, Haoyuan Liang, Xi Chen, Dave Christian Thio, Yunpu Xu, Guowen Li, Qiuyan Sun, Zhen Huang, Yizhi Gao, Yukang Huo, Fanyu Lin, Xinyu Liu, Bohan Zeng, Zhou Liu, Hongcheng Gao, Shipeng Luo, Gangtao Xin, Chong Chen, Zhenyu Liu, and Wentao Zhang.

## Citation

GitHub provides APA and BibTeX exports through the [citation file](CITATION.cff).

```bibtex
@misc{wang2026coding2anything,
  title         = {Coding2Anything: Code as an Interface for Generation},
  author        = {Wang, Ke and Tan, Jingtong and Shen, Chengyu and Wong, Zhen Hao
                   and He, Runming and Liang, Haoyuan and Chen, Xi and Thio, Dave Christian
                   and Xu, Yunpu and Li, Guowen and Sun, Qiuyan and Huang, Zhen
                   and Gao, Yizhi and Huo, Yukang and Lin, Fanyu and Liu, Xinyu
                   and Zeng, Bohan and Liu, Zhou and Gao, Hongcheng and Luo, Shipeng
                   and Xin, Gangtao and Chen, Chong and Liu, Zhenyu
                   and Zhang, Wentao},
  year          = {2026},
  eprint        = {2612.11844},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  doi           = {10.48550/arXiv.2612.11844},
  url           = {https://arxiv.org/abs/2612.11844}
}
```
