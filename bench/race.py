"""Four-agent race: one job split across 4 sub-agents, all sent at once.
Logs every streamed chunk's timestamp per agent so the race can be animated from real data.
usage: python race.py <label> <backend: basalt|ollama> [model]
"""
import json, sys, threading, time, urllib.request, subprocess

LABEL, BACKEND = sys.argv[1], sys.argv[2]
MODEL = sys.argv[3] if len(sys.argv) > 3 else ("swift-basalt" if BACKEND == "basalt" else "qwen4-35b")
OUT = rf"C:\Users\mickg\Videos\Voiceovers\yt1\video2\race-{LABEL}.json"
JOB = "We are building 'gpuwatch', a small open-source command-line tool that logs an NVIDIA GPU's power, temperature and VRAM every second and prints a daily summary. Shared spec every agent must follow: one module gpuwatch.py that does import pynvml at top level and exposes read_sample(handle) -> dict with keys ts, power_w, temp_c, vram_used_mb; log_loop(csv_path, interval=1.0, count=None); summarize(csv_path) -> dict with keys samples, avg_power_w, max_power_w, max_temp_c, max_vram_used_mb; main(argv=None) with flags --out, --interval, --count, --summary. Tests do import gpuwatch and patch gpuwatch.pynvml."
AGENTS = [
    ("Researcher", JOB + " Your role: researcher. Compare three ways to read GPU stats from Python (nvidia-smi parsing, pynvml, DCGM): accuracy, overhead, install pain. Recommend one."),
    ("Builder",    JOB + " Your role: builder. Write the complete Python implementation using pynvml, with CSV logging and a --summary flag."),
    ("Reviewer",   JOB + " Your role: reviewer/tester. Write a thorough pytest suite (at least 10 tests) for gpuwatch with the GPU calls mocked, covering logging, summary maths and missing-GPU errors."),
    ("Writer",     JOB + " Your role: writer. Write the README: what it does, install, usage examples, sample output, FAQ."),
]
MAXTOK = int(sys.argv[4]) if len(sys.argv) > 4 else 2000
peak = [0]; stop = [False]

def gpu():
    while not stop[0]:
        try:
            m = int(subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], creationflags=0x08000000).split()[0])
            peak[0] = max(peak[0], m)
        except Exception: pass
        time.sleep(0.5)

res = {}
T0 = [0.0]

def run(name, prompt):
    ticks = []; text = []; first = None; usage = None
    if BACKEND == "basalt":
        import os; url = os.environ.get("RACE_URL", "http://127.0.0.1:8096/v1/chat/completions")
        body = {"model": MODEL, "max_tokens": MAXTOK, "reasoning_effort": "high", "stream": True,
                "stream_options": {"include_usage": True}, "messages": [{"role": "user", "content": prompt}]}
    else:
        url = "http://127.0.0.1:11434/api/chat"
        body = {"model": MODEL, "stream": True, "think": True, "options": {"num_predict": MAXTOK, "num_ctx": 16384},
                "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=3600) as r:
        for raw in r:
            line = raw.decode("utf-8", "ignore").strip()
            if not line: continue
            if BACKEND == "basalt":
                if not line.startswith("data:"): continue
                line = line[5:].strip()
                if line == "[DONE]": break
            try: j = json.loads(line)
            except Exception: continue
            now = time.time() - T0[0]
            if BACKEND == "basalt":
                if j.get("usage"): usage = j["usage"].get("completion_tokens")
                for c in j.get("choices", []):
                    d = c.get("delta", {})
                    piece = (d.get("reasoning_content") or "") + (d.get("content") or "")
                    if piece:
                        first = first or now; ticks.append(round(now, 3))
                        if d.get("content"): text.append(d["content"])
            else:
                m = j.get("message", {})
                piece = (m.get("thinking") or "") + (m.get("content") or "")
                if piece:
                    first = first or now; ticks.append(round(now, 3))
                    if m.get("content"): text.append(m["content"])
                if j.get("done"): usage = j.get("eval_count")
    end = time.time() - T0[0]
    res[name] = {"first_token_s": round(first or end, 2), "done_s": round(end, 2), "tokens": usage or len(ticks),
                 "chunks": len(ticks), "ticks": ticks, "answer": "".join(text)}

threading.Thread(target=gpu, daemon=True).start()
T0[0] = time.time()
th = [threading.Thread(target=run, args=a) for a in AGENTS]
import os
if os.environ.get("SEQ"):
    for t in th: t.start(); t.join()
else:
    [t.start() for t in th]; [t.join() for t in th]
wall = time.time() - T0[0]; stop[0] = True
tot = sum(v["tokens"] for v in res.values())
summary = {"label": LABEL, "backend": BACKEND, "model": MODEL, "wall_s": round(wall, 1), "total_tokens": tot,
           "agg_tps": round(tot / wall, 1), "peak_vram_mib": peak[0],
           "agents": {k: {kk: vv for kk, vv in v.items() if kk not in ("ticks", "answer")} for k, v in res.items()}}
print(json.dumps(summary, indent=1))
json.dump({"summary": summary, "detail": res}, open(OUT, "w"))




