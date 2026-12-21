"""Swift vs original Qwen4: graded tasks at one reasoning level. Usage: python bench2.py <model> <effort> <seeds,comma>   (QB_TASKS = tasks | tasks_hard)"""
import json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MODEL, EFFORT, SEEDS = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(",")]
sys.argv = [sys.argv[0]]
import run as R
T = R.T; SET = os.environ.get("QB_TASKS", "tasks")
OUT = os.path.join(HERE, "results_full.jsonl")
DONE = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding="utf-8"):
        d = json.loads(l); DONE.add((d["model"], d["effort"], d["set"], d["seed"], d["task"]))

URL = os.environ.get("QB_URL", "http://127.0.0.1:8081/v1/chat/completions")
SERVED = os.environ.get("QB_SERVED_MODEL")  # model id the server expects, when the row label (MODEL) differs

def post(body):
    body["model"] = SERVED or MODEL
    r = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=3600))

for seed in SEEDS:
    jobs = [("code", k, f"Write a correct, efficient Python 3 function.\n\n{sig}\n\n{spec}\n\nReturn only the complete function (plus any helpers/imports it needs) in one ```python code block.", (k, fn))
            for k, sig, spec, fn, ref, gen in T.CODING]
    jobs += [("math", k, q + "\n\nWork it out carefully without code. End with a final line of the form ANSWER: <integer>", a) for k, q, a in T.MATH]
    for kind, key, prompt, extra in jobs:
        if (MODEL, EFFORT, SET, seed, key) in DONE: continue
        t0 = time.time()
        try:
            r = post({"messages": [{"role": "user", "content": prompt}], "max_tokens": 32000, "seed": seed, "reasoning_effort": EFFORT})
            m = r["choices"][0]["message"]; text = m.get("content") or ""; rch = len(m.get("reasoning_content") or m.get("reasoning") or "")
            gen = r.get("timings", {}).get("predicted_n") or (r.get("usage") or {}).get("completion_tokens"); fin = r["choices"][0].get("finish_reason")
        except Exception as e:
            text, rch, gen, fin = "", 0, None, "error:" + str(e)[:80]
        score, note = R.grade_code(extra[0], extra[1], text) if kind == "code" else R.grade_math(extra, text)
        row = {"model": MODEL, "effort": EFFORT, "set": SET, "seed": seed, "kind": kind, "task": key, "score": round(score, 3), "note": note,
               "gen": gen, "rchars": rch, "wall": round(time.time() - t0, 1), "finish": fin}
        open(OUT, "a", encoding="utf-8").write(json.dumps(row) + "\n"); print(json.dumps(row), flush=True)
