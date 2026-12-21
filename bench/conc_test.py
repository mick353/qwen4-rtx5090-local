"""Concurrency test for Basalt main Swift: N simultaneous requests at --max-running N."""
import json, os, subprocess, sys, threading, time, urllib.request

N = int(sys.argv[1]); URL = os.environ.get("CONC_URL", "http://127.0.0.1:8098/v1/chat/completions")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "conc-results.jsonl")
PROMPTS = [
    "Write a Python function that parses an ISO-8601 duration string like P3DT4H5M into total seconds, with tests.",
    "Explain how a B-tree insert with node splitting works, step by step, with a small worked example.",
    "Write a bash script that finds the 10 largest files under a directory and prints human-readable sizes.",
    "Compare TCP and QUIC for a mobile app backend: latency, reliability, NAT traversal. Give a recommendation.",
    "Write a SQL query that returns each customer's three most recent orders with order totals, using window functions.",
    "Summarise the trade-offs of event sourcing vs CRUD for an inventory system, with concrete failure scenarios.",
]
peak = [0]; stop = False

def gpu():
    while not stop:
        try:
            m = int(subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], creationflags=0x08000000).split()[0])
            peak[0] = max(peak[0], m)
        except Exception: pass
        time.sleep(0.5)

res = []
def one(i):
    body = {"model": "swift-basalt", "max_tokens": 2500, "reasoning_effort": "high",
            "messages": [{"role": "user", "content": PROMPTS[i % len(PROMPTS)]}]}
    t = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=1800))
    dt = time.time() - t; toks = r["usage"]["completion_tokens"]
    res.append({"toks": toks, "secs": round(dt, 2), "tps": round(toks / dt, 1), "finish": r["choices"][0]["finish_reason"]})

threading.Thread(target=gpu, daemon=True).start()
for rnd in range(2):
    res.clear(); t0 = time.time()
    th = [threading.Thread(target=one, args=(rnd * N + i,)) for i in range(N)]
    [x.start() for x in th]; [x.join() for x in th]
    wall = time.time() - t0; tot = sum(r["toks"] for r in res)
    row = {"n": N, "round": rnd, "wall": round(wall, 1), "total_toks": tot, "agg_tps": round(tot / wall, 1),
           "per_req_tps": [r["tps"] for r in res], "finish": [r["finish"] for r in res], "peak_vram_mib": peak[0]}
    print(json.dumps(row)); open(OUT, "a").write(json.dumps(row) + "\n")
stop = True
