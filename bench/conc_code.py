"""Concurrency test: N simultaneous 'write new code from scratch' requests against a Basalt server."""
import json, os, subprocess, sys, threading, time, urllib.request

URL = os.environ.get("CONC_URL", "http://127.0.0.1:8099/v1/chat/completions")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "conc64-results.jsonl")
LEVELS = [int(x) for x in sys.argv[1:]] or [1, 8, 32, 64]

TASKS = [
    "a command-line todo app that stores tasks in a JSON file (add, list, done, delete)",
    "an LRU cache class with get/put in O(1), plus unit tests",
    "a function that validates and parses IPv4 and IPv6 addresses without libraries",
    "a tokenizer and recursive-descent parser for arithmetic expressions with + - * / and parentheses",
    "a rate limiter using the token-bucket algorithm, thread-safe",
    "a small HTTP server that serves files from a folder and returns 404s",
    "a Markdown-to-HTML converter for headings, bold, italics, links and lists",
    "a Sudoku solver using backtracking, with a sample puzzle",
    "a CSV report generator that groups sales by month and product and prints totals",
    "a priority-queue based Dijkstra shortest-path implementation with a test graph",
    "a URL shortener service class with collision handling and expiry",
    "a file-watcher that prints created, modified and deleted files in a folder",
    "a simple bank account system with deposits, withdrawals, transfers and overdraft checks",
    "a Conway's Game of Life simulation printed to the terminal",
    "an in-memory key-value store with TTL expiry and a background cleanup thread",
    "a JSON schema validator for objects with required fields, types and nested objects",
]
LANGS = ["Python", "JavaScript (Node.js)", "Go", "Rust"]
PROMPTS = [f"Write {t} in {l}. Write complete, working code from scratch with brief comments." for l in LANGS for t in TASKS]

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
    body = {"model": "conc64", "max_tokens": 2048, "reasoning_effort": "high",
            "messages": [{"role": "user", "content": PROMPTS[i % len(PROMPTS)]}]}
    t = time.time()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=1800))
        dt = time.time() - t; toks = r["usage"]["completion_tokens"]
        res.append({"toks": toks, "secs": round(dt, 2), "tps": round(toks / dt, 1), "finish": r["choices"][0]["finish_reason"]})
    except Exception as e:
        res.append({"toks": 0, "secs": round(time.time() - t, 2), "tps": 0, "finish": "error: " + str(e)[:120]})

threading.Thread(target=gpu, daemon=True).start()
# warm-up
one(0); res.clear()
for n in LEVELS:
    res.clear(); peak[0] = 0; t0 = time.time()
    th = [threading.Thread(target=one, args=(i,)) for i in range(n)]
    [x.start() for x in th]; [x.join() for x in th]
    wall = time.time() - t0; tot = sum(r["toks"] for r in res)
    ok = [r for r in res if r["toks"]]
    row = {"n": n, "wall_s": round(wall, 1), "total_toks": tot, "agg_tps": round(tot / wall, 1),
           "mean_per_req_tps": round(sum(r["tps"] for r in ok) / max(1, len(ok)), 1),
           "min_per_req_tps": min((r["tps"] for r in ok), default=0),
           "errors": sum(1 for r in res if not r["toks"]),
           "finish": {f: sum(1 for r in res if r["finish"] == f) for f in set(r["finish"] for r in res)},
           "peak_vram_mib": peak[0]}
    print(json.dumps(row), flush=True); open(OUT, "a").write(json.dumps(row) + "\n")
stop = True
