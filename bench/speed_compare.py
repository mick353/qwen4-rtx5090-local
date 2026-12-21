"""Engine-neutral speed test (client-side timing, streaming), same prompts as bench-dflash2.py.
Usage: python speed_compare.py <label> <chat_completions_url> <model_id>
Writes speed-compare.jsonl next to this script
- decode tok/s: completion tokens / time from first streamed token to end (thinking at 'high' included)
- prefill tok/s: a ~16K-token prompt, 1 output token, reasoning off: prompt_tokens / time to first token
"""
import json, os, sys, time, urllib.request
LABEL, URL, MODEL = sys.argv[1], sys.argv[2], sys.argv[3]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "speed-compare.jsonl")
# Long-context prompt: the original run used a private ~24K-character Python file; this public version
# uses the scripts in this repo instead, so long-ctx numbers will differ slightly.
HERE = os.path.dirname(os.path.abspath(__file__))
LONG = "".join(open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("speed_compare.py", "conc_test.py", os.path.join("qbench", "tasks.py"), os.path.join("qbench", "tasks_hard.py")))[:24000]
PROMPTS = [
    ("code", "Write a Python function that parses an ISO-8601 duration string like P3DT4H5M6.5S into total seconds, with input validation and a few unit tests."),
    ("code", "Implement an LRU cache class in Python with O(1) get/put, thread safety, and a short usage example."),
    ("prose", "Explain to a non-technical reader, in about 400 words, why speculative decoding can make an AI model reply faster without changing its answer."),
    ("prose", "Write a 400-word friendly guide for a single dad on planning a week of simple, healthy dinners on a budget in Australia."),
    ("long-ctx", "Here is a Python program:\n\n" + LONG + "\n\nSummarise what this program does and list three possible improvements."),
]


def stream(body, timeout=900):
    body = dict(body, model=MODEL, stream=True, stream_options={"include_usage": True})
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.time(); first = None; usage = None; chunks = 0
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            j = json.loads(data)
            if j.get("usage"):
                usage = j["usage"]
            for ch in j.get("choices") or []:
                d = ch.get("delta") or {}
                if d.get("content") or d.get("reasoning_content") or d.get("reasoning"):
                    chunks += 1
                    if first is None:
                        first = time.time()
    return t0, first, time.time(), usage, chunks


def row(**k):
    k["label"] = LABEL
    open(OUT, "a", encoding="utf-8").write(json.dumps(k) + "\n"); print(json.dumps(k), flush=True)


stream({"messages": [{"role": "user", "content": "hi"}], "max_tokens": 16, "reasoning_effort": "off"})  # warm-up / load
for seed in (1, 2):
    for kind, prompt in PROMPTS:
        t0, first, end, usage, chunks = stream({"messages": [{"role": "user", "content": prompt}], "max_tokens": 6000,
                                                "seed": seed, "reasoning_effort": "high"})
        n = (usage or {}).get("completion_tokens") or chunks
        row(test="decode", kind=kind, seed=seed, tokens=n, ttft=round(first - t0, 2),
            tps=round(n / max(end - first, 1e-6), 1), wall=round(end - t0, 1))
filler = ("The quick brown fox jumps over the lazy dog while the committee reviews section %d of the quarterly report. " * 1)
big = "".join(filler % i for i in range(800))
for rep in (1, 2):
    t0, first, end, usage, chunks = stream({"messages": [{"role": "user", "content": big + f"\n\n(Run {rep}) Reply with OK."}],
                                            "max_tokens": 1, "reasoning_effort": "off"})
    p = (usage or {}).get("prompt_tokens")
    row(test="prefill", rep=rep, prompt_tokens=p, ttft=round(first - t0, 2) if first else None,
        tps=round(p / max((first or end) - t0, 1e-6), 1) if p else None)
