# Four-agent race (video 2)

Watch it: https://youtu.be/47Rk_vLjADU

One job, four roles sent at the same moment (researcher, builder, tester, writer), all following one short shared spec.
The job: `gpuwatch`, a small CLI that logs an NVIDIA GPU's power, temperature and VRAM. Script: [`bench/race.py`](../../bench/race.py).
Measured on one RTX 5090 (32 GB), Ryzen 9 9950X, 64 GB RAM, Windows 11, 22 Dec 2026. Each agent max 12,000 tokens.

| Setup | Runs (tok/s combined) | Median | Files |
|---|---|---|---|
| Basalt v0.8.0 · Swift-Qwen4-35B-A3B NVFP4 · `--max-running 4` · drafting on | 1,030 · 1,062 · 1,011 | **1,030** | race-s1..s3 |
| Basalt, drafting off (`spec 0`, `suffix-draft 0`), 4 together | 420 · 382 · 446 | 420 | race-nd1..nd3 |
| Basalt, drafting off, one agent at a time | 243 | 243 | race-ndseq |
| Basalt, drafting on, one agent at a time | 340 | 340 | race-seq2 |
| Ollama v0.40.25 default (`OLLAMA_NUM_PARALLEL` unset = 1) · Qwen4-35B-A3B Q4_K_M | 216 · 219 | 217 | race-ollama-default, -default2 |
| Ollama, `OLLAMA_NUM_PARALLEL=4` | 144 · 249 · 366 | 249 | race-ollama-p4-1..3 |
| llama.cpp `llama-server` b12977 `-ngl 99 -fa on -np 4 -c 65536 --jinja` · same Q4_K_M | 123 · 178 · 368 | 178 | race-lc1..lc3 |

**Read this before comparing:**
- Basalt runs **Swift**, a reasoning-efficient fine-tune of Qwen4-35B-A3B (ukisai), as an NVFP4 pack. Ollama and llama.cpp run the base Qwen4-35B-A3B as Q4_K_M GGUF (no Swift Q4_K_M GGUF was available). Swift writes shorter answers, so compare **tokens per second**, not finish times.
- Basalt: `reasoning_effort: high`. Ollama: `think: true`, `num_ctx 16384` (raised from the default so answers weren't cut off), `num_predict 12000`. llama.cpp: default sampling, thinking on via the chat template.
- Ollama reported the model 100% on GPU (`ollama ps`); Qwen4's per-layer embeddings are memory-mapped to CPU there, which is normal for this model.
- Basalt's drafting is exact (the big model still decides every token).
- Runs are warm (model already loaded). Cold: Basalt first token ~29 s; Ollama load + first reply ~84 s.
- The race sends four role prompts in parallel with one shared spec; the fix loop (`bench/fixloop.py`) is the only agent loop.

**Code check (`fixloop.py`, on race-s1):** the tester wrote 17 tests. First run 13 passed, 4 failed (2 code bugs, 2 mistakes in the tests). One fixer pass (6.3 s, same model) changed the code and two tests; then 17/17 passed. Final files in `gpuwatch/`.

**Power (`power-race.csv`, sampled by gpuwatch every 0.25 s during a race):** GPU ~361 W average at full load, max 369 W, max 54 °C.
