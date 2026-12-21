"""Harder graded set (spec-heavy coding + contest-style maths). References/answers computed here."""
import bisect, csv, io, itertools, math, random, re

R = random.Random(7)

def ref_justify(words, width):
    lines, cur = [], []
    for w in words:
        if cur and len(" ".join(cur + [w])) > width: lines.append(cur); cur = [w]
        else: cur.append(w)
    out = []
    for i, ln in enumerate(lines + [cur]):
        if i == len(lines) or len(ln) == 1:
            s = " ".join(ln); out.append(s + " " * (width - len(s)))
        else:
            gaps = len(ln) - 1; spaces = width - sum(map(len, ln)); q, r = divmod(spaces, gaps)
            out.append("".join(w + (" " * (q + (1 if j < r else 0)) if j < gaps else "") for j, w in enumerate(ln)))
    return out

def gen_justify():
    width = R.randint(10, 24)
    return [[ "".join(R.choice("abcdefgh") for _ in range(R.randint(1, min(9, width)))) for _ in range(R.randint(1, 14))], width]

def _semver_key(v):
    core, _, pre = v.partition("-")
    nums = tuple(int(x) for x in core.split("."))
    if not pre: return (nums, 1, ())
    ids = tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in pre.split("."))
    return (nums, 0, ids)

def ref_semver(a, b):
    ka, kb = _semver_key(a), _semver_key(b)
    if ka[0] != kb[0]: return -1 if ka[0] < kb[0] else 1
    if ka[1] != kb[1]: return -1 if ka[1] < kb[1] else 1
    pa, pb = ka[2], kb[2]
    for x, y in zip(pa, pb):
        if x != y: return -1 if x < y else 1
    return (len(pa) > len(pb)) - (len(pa) < len(pb))

def gen_ver():
    core = ".".join(str(R.randint(0, 2)) for _ in range(3))
    if R.random() < 0.6:
        core += "-" + ".".join(R.choice(["alpha", "beta", "rc", "1", "2", "11", "x"]) for _ in range(R.randint(1, 3)))
    return core

def ref_bool(e):
    return eval(e.replace("T", "True").replace("F", "False").replace("!", " not ").replace("&", " and ").replace("|", " or "))

def gen_bool(d=0):
    if d > 3 or R.random() < 0.3: return ("!" if R.random() < 0.3 else "") + R.choice("TF")
    e = f"{gen_bool(d+1)}{R.choice('&|')}{gen_bool(d+1)}"
    if R.random() < 0.5: e = "(" + e + ")"
    if R.random() < 0.2: e = "!(" + e + ")"
    return e

def ref_csv(text):
    return [row for row in csv.reader(io.StringIO(text, newline=""))]

def gen_csv():
    rows = []
    for _ in range(R.randint(1, 4)):
        cells = []
        for _ in range(R.randint(1, 4)):
            c = "".join(R.choice(['a', 'b', ' ', ',', '"', '\n']) for _ in range(R.randint(0, 5)))
            cells.append('"' + c.replace('"', '""') + '"' if any(ch in c for ch in ',"\n') or R.random() < 0.2 else c)
        rows.append(",".join(cells) or "a")
    return ["\n".join(rows)]

def ref_regex(s, p):
    return re.fullmatch(p, s) is not None

def gen_regex():
    p = ""
    for _ in range(R.randint(1, 6)):
        p += R.choice("ab.") + R.choice(["", "", "*", "+", "?"])
    return ["".join(R.choice("ab") for _ in range(R.randint(0, 8))), p]

def ref_digit_prime(lo, hi):
    P = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151, 157, 163}
    return sum(1 for n in range(lo, hi + 1) if sum(map(int, str(n))) in P)

def ref_window_median(nums, k):
    out = []
    for i in range(len(nums) - k + 1):
        w = sorted(nums[i:i + k]); out.append(float(w[k // 2]) if k % 2 else (w[k // 2 - 1] + w[k // 2]) / 2)
    return out

def ref_distinct_subseq(s, t):
    M = 10**9 + 7; dp = [1] + [0] * len(t)
    for c in s:
        for j in range(len(t), 0, -1):
            if t[j - 1] == c: dp[j] = (dp[j] + dp[j - 1]) % M
    return dp[len(t)]

def ref_wis(jobs):
    jobs = sorted(jobs, key=lambda j: j[1]); ends = [j[1] for j in jobs]; dp = [0] * (len(jobs) + 1)
    for i, (s, e, w) in enumerate(jobs):
        k = bisect.bisect_right(ends, s, 0, i); dp[i + 1] = max(dp[i], dp[k] + w)
    return dp[-1]

CODING = [
 ("justify", "def full_justify(words: list[str], max_width: int) -> list[str]", "Text justification: greedily pack as many words per line as fit (single spaces). Pad every line to exactly max_width. Distribute extra spaces between words as evenly as possible, giving the leftmost gaps one extra space when uneven. A line with one word and the last line are left-justified (single spaces between words) and padded with trailing spaces. Every word length <= max_width.",
  "full_justify", ref_justify, gen_justify),
 ("semver", "def compare_versions(a: str, b: str) -> int", "Compare two Semantic Versioning 2.0.0 strings MAJOR.MINOR.PATCH with optional -prerelease (dot-separated identifiers; no build metadata). Return -1, 0 or 1 following SemVer precedence rules exactly (a prerelease has lower precedence than the release; numeric identifiers compare numerically and are lower than alphanumeric ones; a larger set of prerelease fields wins if all preceding are equal).",
  "compare_versions", ref_semver, lambda: [gen_ver(), gen_ver()]),
 ("boolexpr", "def eval_bool(expr: str) -> bool", "Evaluate a boolean expression of T, F, ! (not), & (and), | (or) and parentheses, no spaces. Precedence: ! highest, then &, then |; & and | are left-associative. Do not use eval/exec.",
  "eval_bool", ref_bool, lambda: [gen_bool()]),
 ("csv", "def parse_csv(text: str) -> list[list[str]]", "Parse RFC 4180-style CSV text: fields separated by commas, records by \\n. A field may be quoted with double quotes; inside quotes, commas and newlines are literal and \"\" means one quote character. Return the list of records (each a list of field strings). Do not use the csv module.",
  "parse_csv", ref_csv, gen_csv),
 ("regex", "def is_match(s: str, p: str) -> bool", "Return True if the whole string s matches pattern p, where p contains letters, '.' (any one character), and postfix quantifiers '*' (zero or more), '+' (one or more), '?' (zero or one) applying to the preceding letter or '.'. Do not use the re module.",
  "is_match", ref_regex, gen_regex),
 ("digitprime", "def count_prime_digit_sum(lo: int, hi: int) -> int", "Count integers n with lo <= n <= hi whose decimal digit sum is a prime number. 1 <= lo <= hi <= 10**18, so it must be efficient (e.g. digit DP).",
  "count_prime_digit_sum", ref_digit_prime, lambda: (lambda a: [a, a + R.randint(0, 3000)])(R.randint(1, 50000))),
 ("winmedian", "def sliding_window_median(nums: list[int], k: int) -> list[float]", "Return the median of each window of size k sliding over nums (as floats; for even k the mean of the two middle values).",
  "sliding_window_median", ref_window_median, lambda: (lambda n: [[R.randint(-20, 20) for _ in range(n)], R.randint(1, n)])(R.randint(1, 20))),
 ("distinctsub", "def num_distinct(s: str, t: str) -> int", "Return the number of distinct subsequences of s that equal t, modulo 1_000_000_007 (t empty -> 1).",
  "num_distinct", ref_distinct_subseq, lambda: ["".join(R.choice("abc") for _ in range(R.randint(0, 30))), "".join(R.choice("abc") for _ in range(R.randint(0, 4)))]),
 ("wis", "def max_weight_schedule(jobs: list[list[int]]) -> int", "jobs are [start, end, weight] with start < end. Choose non-overlapping jobs (a job may start exactly when another ends) to maximise total weight. Return the maximum total.",
  "max_weight_schedule", ref_wis, lambda: [[(lambda s: [s, s + R.randint(1, 8), R.randint(1, 20)])(R.randint(0, 30)) for _ in range(R.randint(0, 12))]]),
]

def _phi(n):
    r, m, p = n, n, 2
    while p * p <= m:
        if m % p == 0:
            while m % p == 0: m //= p
            r -= r // p
        p += 1
    if m > 1: r -= r // m
    return r

def _distinct_partitions(n):
    dp = [1] + [0] * n
    for k in range(1, n + 1):
        for s in range(n, k - 1, -1): dp[s] += dp[s - k]
    return dp[n]

def _ndiv(n):
    c, p, res = n, 2, 1
    while p * p <= c:
        e = 0
        while c % p == 0: c //= p; e += 1
        res *= e + 1; p += 1
    return res * (2 if c > 1 else 1)

def _coef(n, k):
    poly = [1]
    for _ in range(n):
        new = [0] * (len(poly) + 2)
        for i, v in enumerate(poly):
            for d in range(3): new[i + d] += v
        poly = new
    return poly[k]

MATH = [
 ("powers", "How many integers n with 1 <= n <= 10^6 are a perfect square, a perfect cube, or a perfect fifth power?", len({b**e for e in (2, 3, 5) for b in range(1, 1001) if b**e <= 10**6})),
 ("phisum", "Compute the sum of Euler's totient phi(n) for n = 1 to 100.", sum(_phi(n) for n in range(1, 101))),
 ("subset5", "How many subsets of {1, 2, ..., 15} (including the empty set) have a sum divisible by 5?", sum(1 for m in range(1 << 15) if sum(i + 1 for i in range(15) if m >> i & 1) % 5 == 0)),
 ("incr3", "How many 6-digit positive integers have strictly increasing digits (left to right) and are divisible by 3?", sum(1 for c in itertools.combinations(range(1, 10), 6) if sum(c) % 3 == 0)),
 ("coef", "What is the coefficient of x^10 in the expansion of (1 + x + x^2)^8?", _coef(8, 10)),
 ("distparts", "In how many ways can 100 be written as a sum of distinct positive integers (order does not matter)?", _distinct_partitions(100)),
 ("sigmaodd", "For how many integers n with 1 <= n <= 1000 is the sum of the positive divisors of n odd?", sum(1 for n in range(1, 1001) if sum(d for d in range(1, n + 1) if n % d == 0) % 2 == 1)),
 ("div20", "How many positive divisors does 20! have?", _ndiv(math.factorial(20))),
 ("tower", "What is the remainder when 7^(7^7) is divided by 100?", pow(7, 7**7, 100)),
 ("lattice", "How many ordered pairs of integers (x, y) satisfy x^2 + y^2 <= 100?", sum(1 for x in range(-10, 11) for y in range(-10, 11) if x*x + y*y <= 100)),
 ("gridavoid", "Moving only right or up one unit at a time, how many paths go from (0,0) to (8,8) without passing through the point (4,4) or the point (2,6)?", (lambda: (lambda dp: dp[8][8])((lambda: [[0]*9 for _ in range(9)])()) if False else None)() or None),
 ("mod13", "How many integers n with 1 <= n <= 2026 satisfy n^3 = n (mod 13)?", sum(1 for n in range(1, 2027) if (n**3 - n) % 13 == 0)),
]

def _paths():
    dp = [[0] * 9 for _ in range(9)]
    for x in range(9):
        for y in range(9):
            if (x, y) in ((4, 4), (2, 6)): continue
            dp[x][y] = 1 if x == y == 0 else (dp[x - 1][y] if x else 0) + (dp[x][y - 1] if y else 0)
    return dp[8][8]
MATH[10] = (MATH[10][0], MATH[10][1], _paths())
