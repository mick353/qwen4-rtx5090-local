"""high vs xhigh graded quality test on the Hermes router. Usage: python run.py <model> <seeds,comma>"""
import json, os, re, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib; T = importlib.import_module(os.environ.get("QB_TASKS", "tasks"))

MODEL = sys.argv[1] if len(sys.argv) > 1 else "qwen4-35b-a3b"
SEEDS = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "1,2").split(",")]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.environ.get("QB_OUT", "results.jsonl"))

def post(body):
    body["model"] = MODEL
    r = urllib.request.Request(os.environ.get("QB_URL", "http://127.0.0.1:8081/v1/chat/completions"), data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=3600))

TESTS = {}
for key, sig, spec, fn, ref, gen in T.CODING:
    T.R.seed(sum(map(ord, key)))
    ins = [gen() for _ in range(150)]
    TESTS[key] = (ins, [ref(*json.loads(json.dumps(i))) for i in ins])

DRIVER = """
import json, sys
sys.setrecursionlimit(10000)
ns = {}
exec(open(sys.argv[1], encoding='utf-8').read(), ns)
f = ns[sys.argv[2]]
ins = json.load(open(sys.argv[3]))
out = []
for a in ins:
    try: out.append(f(*a))
    except Exception as e: out.append('ERR:' + type(e).__name__)
json.dump(out, open(sys.argv[4], 'w'))
"""

def grade_code(key, fn, text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    code = next((b for b in reversed(blocks) if f"def {fn}" in b), None)
    if not code: return 0.0, "no code"
    if key == "expr" and re.search(r"\b(eval|exec|compile)\s*\(|import\s+ast|from\s+ast", code): return 0.0, "used eval"
    ins, exp = TESTS[key]
    d = tempfile.mkdtemp()
    for name, content in (("c.py", code), ("d.py", DRIVER)): open(os.path.join(d, name), "w", encoding="utf-8").write(content)
    json.dump(ins, open(os.path.join(d, "in.json"), "w"))
    try:
        subprocess.run([sys.executable, "-I", os.path.join(d, "d.py"), os.path.join(d, "c.py"), fn, os.path.join(d, "in.json"), os.path.join(d, "out.json")], timeout=30, capture_output=True)
        got = json.load(open(os.path.join(d, "out.json")))
    except Exception:
        return 0.0, "crash/timeout"
    ok = sum(1 for g, e in zip(got, exp) if json.loads(json.dumps(g)) == json.loads(json.dumps(e)))
    return ok / len(exp), f"{ok}/{len(exp)}"

def grade_math(ans, text):
    m = re.findall(r"ANSWER:\s*\**\s*(-?\d[\d,]*)", text)
    if not m: return 0.0, "no answer"
    v = int(m[-1].replace(",", ""))
    return (1.0 if v == ans else 0.0), f"{v} vs {ans}"

if __name__ == "__main__":
    for seed in SEEDS:
        for effort in ("high", "xhigh"):
            jobs = [("code", k, f"Write a correct, efficient Python 3 function.\n\n{sig}\n\n{spec}\n\nReturn only the complete function (plus any helpers/imports it needs) in one ```python code block.", (k, fn))
                    for k, sig, spec, fn, ref, gen in T.CODING]
            jobs += [("math", k, q + "\n\nWork it out carefully without code. End with a final line of the form ANSWER: <integer>", a) for k, q, a in T.MATH]
            for kind, key, prompt, extra in jobs:
                t0 = time.time()
                try:
                    r = post({"messages": [{"role": "user", "content": prompt}], "max_tokens": 32000, "seed": seed, "reasoning_effort": effort})
                    text = r["choices"][0]["message"].get("content") or ""; gen = r.get("timings", {}).get("predicted_n"); fin = r["choices"][0].get("finish_reason")
                except Exception as e:
                    text, gen, fin = "", None, "error:" + str(e)[:80]
                score, note = grade_code(extra[0], extra[1], text) if kind == "code" else grade_math(extra, text)
                row = {"model": MODEL, "effort": effort, "seed": seed, "kind": kind, "task": key, "score": round(score, 3), "note": note, "gen": gen, "wall": round(time.time()-t0, 1), "finish": fin}
                open(OUT, "a").write(json.dumps(row) + "\n"); print(json.dumps(row), flush=True)
    print("DONE")
