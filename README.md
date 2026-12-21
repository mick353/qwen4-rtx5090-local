# Qwen4-35B on one RTX 5090 — Basalt NVFP4 setup, switchboard and benchmarks

Scripts and raw results behind the video **[Qwen4 35B + Basalt on One RTX 5090: Up to 800 tok/s and Smarter](https://youtu.be/O6lQAFuFZ4Y)** on [One GPU Lab](https://www.youtube.com/@OneGPULab).

[![Video thumbnail](media/thumbnail.jpg)](https://youtu.be/O6lQAFuFZ4Y)

**Video 2: [4 AI agents at once on one RTX 5090](https://youtu.be/47Rk_vLjADU)**. Scripts and raw runs: [four-agent race](results/four-agent-race/README.md).

Moving the same model (UkisAI's Swift-Qwen4-35B-A3B) from llama.cpp to the [Basalt](https://github.com/jesdga95/basalt) engine in NVFP4 roughly doubled writing speed, sped up reading about 2.5×, and scored higher on our hardest questions.

## Results (our tests, one PC, Dec 2026)

| | llama.cpp Q4_K_M | Basalt NVFP4 |
|---|---|---|
| Writing speed, average of 10 prompts | ~244 tok/s | ~470 tok/s |
| Long code answers (1,800 tokens, 3 runs) | — | 720–820 tok/s |
| Reading an 18,323-token prompt | 12,320 tok/s | 31,238 tok/s |
| Full 111-question test, 3 thinking levels | 70 min | 22 min |
| Hard set, highest thinking (xhigh) | 86.9% | 94.5% |
| Answers cut off for length | 12 | 0 |

All three thinking levels (hard set 63 questions · standard set 48):

| Level | Hard: before → now | Standard: before → now |
|---|---|---|
| low | 89.4% → 86.4% | 92.7% → 96.6% |
| high | 86.3% → 82.2% | 93.4% → 97.3% |
| xhigh | 86.9% → 94.5% | 96.5% → 97.7% |

Low/high hard-set changes are 2–3 questions, within run-to-run noise; we run the highest level by default.

Parallel requests on one card (main Swift pack, 2,500-token answers): 1 → ~473 tok/s total, 2 → ~584, **4 → ~864 (1.8×)**, 6 → ~1,009. We use 4 slots.

Abliterated variant ([andrewting's Swift abliterated](https://huggingface.co/andrewting/Swift-Qwen4-35B-A3B-Abliterated), Basalt pack re-hosted by [alruma](https://huggingface.co/alruma/Swift-Qwen4-35B-A3B-Abliterated-Basalt-NVFP4)): ~255 → ~600 tok/s, full test 63 → 25 min, equal or higher scores on every set.

These are one machine's numbers with our own test set — please run them on yours.

## Hardware and software

RTX 5090 32 GB · Ryzen 9 9950X · 64 GB RAM · Windows 11 · NVIDIA driver 621.40
Basalt v0.8.0 (Windows x64) · Hermes Agent v1.0.6 · Python 3.11+

Model pack: `ukisai/Swift-Qwen4-35B-A3B-Basalt` → `Swift-Qwen4-35B-A3B-NVFP4.basalt` (34.4 GB, includes vision and the MTP drafter).

## What's here

| Path | What it does |
|---|---|
| `switch/local_switch.py` | A tiny OpenAI-compatible proxy on `127.0.0.1:8096`. Starts Basalt on demand when a model is requested, swaps packs when a different model is asked for, unloads after 2 min idle (Basalt's `--idle-sleep` is Linux-only), and frees the GPU for gaming. Main pack runs 4 requests at once. |
| `switch/abl_config.example.json` | Basalt config for a second pack (the abliterated model). |
| `hermes/config-snippet.yaml` | The Hermes settings we changed: point the local provider at the switch, thinking level per model. |
| `bench/speed_compare.py` | Engine-neutral streaming speed test: decode tok/s on 5 prompts × 2 seeds, plus prefill on a long prompt. |
| `bench/conc_test.py` | Runs N requests at once and records total and per-request speed. |
| `bench/qbench/` | Our 111-question graded test (coding tasks checked against reference implementations on 150 inputs each, plus maths with exact answers). `bench2.py <label> <effort> <seeds>`; set `QB_URL`, `QB_SERVED_MODEL`, `QB_TASKS=tasks|tasks_hard`. |
| `results/` | Raw JSONL from every run in the video. `python bench/qbench/summary_full.py results/accuracy_results.jsonl` prints the per-category summary. |

## Quick start

1. Download Basalt v0.8.0 for Windows x64, put the cuBLAS 13 DLLs on PATH or in `bin`, run `bin\basalt doctor`.
2. Download the Swift NVFP4 pack and set `BASALT_DIR` and `BASALT_PACK` (see the top of `switch/local_switch.py`).
3. Run `python switch\local_switch.py` (or as a logon task) and point your client at `http://127.0.0.1:8096/v1`, model `qwen4-35b-a3b`.
4. Benchmarks: `python bench\speed_compare.py my-label http://127.0.0.1:8097/v1/chat/completions swift-basalt`.

## Credits

[Basalt](https://github.com/jesdga95/basalt) by jesdga · [Swift-Qwen4-35B-A3B](https://huggingface.co/ukisai) by UkisAI, based on Qwen4-35B-A3B by Alibaba's Qwen team · [Hermes Agent](https://github.com/NousResearch/hermes-agent) by Nous Research · llama.cpp for the baseline.

Public comparison figures in the video: [AkitaOnRails](https://akitaonrails.com/en/2026/12/04/llm-open-source-benchmark-qwen-4-35b-the-new-champion/) (llama.cpp, 198–239 tok/s) and [Wccftech on the Magnitude engine](https://wccftech.com/alibabas-free-qwen4-ai-now-runs-at-a-blistering-710-tokens-per-second-on-an-rtx-5090-while-even-the-rtx-3060-manages-77/) (710 tok/s).

MIT licence.
