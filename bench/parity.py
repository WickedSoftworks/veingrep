#!/usr/bin/env python3
"""Compare veingrep's results with ripgrep's. Usage: parity.py VEINGREP RG [seed] [fuzz_count]"""
import os, random, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

VG, RG = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 1
FUZZ = int(sys.argv[4]) if len(sys.argv) > 4 else 400
ROOT = os.path.realpath(tempfile.mkdtemp(prefix="vgparity"))

def put(p, b):
    p = os.path.join(ROOT, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(b if isinstance(b, bytes) else b.encode())

put("t/a.txt", "foo one\nbar two\nbaz three\nfoobar\n\nBAR upper\nword bar_x\n")
put("t/b.txt", "café au lait\nnaïve\nÉCOLE\nabc123\n  indented\n\ttab\nend$\n")
put("t/code.rs", "fn main() {\n    let x = foo(1);\n}\nfn helper(a: u8) -> u8 { a }\nstruct A { b: u8 }\n")
put("t/crlf.txt", b"one foo\r\ntwo bar\r\nthree\r\n")
put("t/nonl.txt", "last foo line")
put("t/empty.txt", "")
put("t/badutf8.txt", b"caf\xe9 foo bad\nfoo ok \x80\x81\nplain\n")
put("t/bin.dat", b"foo before\n\x00foo after\n")
# nested ignore files at every depth
put("g/.git/HEAD", "x"); put("g/.gitignore", "*.log\n/build/\ndeepout/\ndd/**\n/p/sub/seen.txt\n")
put("g/p/.gitignore", "local.txt\nsub/anch.txt\n!keep.log\n")
for d in ("", "p/", "p/q/", "p/q/r/", "p/sub/", "build/"):
    for f in ("local.txt", "x.log", "keep.log", "seen.txt", "anch.txt"):
        put("g/" + d + f, "foo here\n")
put("g/p/q/deepout/a.txt", "foo\n"); put("g/dd/a/b.txt", "foo\n"); put("g/nest/.git/HEAD", "x"); put("g/nest/x.log", "foo\n")
put("g/.git/info/exclude", "excluded.txt\n"); put("g/p/excluded.txt", "foo\n"); put("n/.gitignore", "a.txt\n"); put("n/a.txt", "foo\n")
put("g/br/.gitignore", "[!a]1\n"); put("g/br/a1", "foo\n"); put("g/br/b1", "foo\n")
big = "".join(f"line {i} foo{i%7} bar\n" for i in range(400000))
put("big.txt", big + "tail bar")

def run(argv):
    try:
        r = subprocess.run(argv, capture_output=True, timeout=4, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b""

def check(name, args, path, rgx=None):
    p = os.path.join(ROOT, path)
    v = run([VG, *args, p])
    r = run([RG, "--no-config", "-nH", "--no-heading", "--color=never", *(rgx or args), p])
    norm = lambda o: sorted(x.rstrip(b"\r") for x in o.splitlines() if b"binary file matches" not in x)
    ok = v[0] == r[0] and norm(v[1]) == norm(r[1])
    return ok, name, args, path, v, r, norm

cases = [
 ("alternation at top level", ["foo|bar"], "t"),
 ("alternation, 3 branches", ["one|two|three"], "t"),
 ("grouped alternation", ["(foo|ba[rz]) t"], "t"),
 ("ignore case", ["-i", "bar"], "t"), ("ignore case regex", ["-i", "ba[rz]"], "t"),
 ("invert match", ["-v", "foo"], "t"),
 ("word boundary", [r"\bbar\b"], "t"), ("word flag", ["-w", "bar"], "t"),
 ("pattern via -e", ["-e", "foo"], "t"), ("unknown flag is an error", ["--nope", "foo"], "t"),
 ("dash pattern via --", ["--", "-> u8"], "t"),
 ("dot matches a whole character", ["^caf. au"], "t"), ("dot count", ["^.{5}$"], "t"),
 ("unicode class", ["[é]"], "t"), ("unicode \\w", [r"^\w+$"], "t"), ("negated class", ["caf[^x] "], "t"),
 ("star matches empty lines", ["x*"], "t"), ("empty-line regex", ["^$"], "t"),
 ("anchors", ["^foo"], "t"), ("dollar", ["bar$"], "t"), ("optional group", ["(foo)?bar"], "t"),
 ("nested empty repeat", ["^(a*){2}b"], "t"), ("hex escape", [r"\x66oo"], "t"), ("\\S+", [r"\S+ \S+"], "t"),
 ("negated escape in class", [r"[^\s\w]"], "t"), ("\\W in class", [r"[\W]foo"], "t"),
 ("invalid UTF-8 file is searched", ["foo"], "t/badutf8.txt"),
 ("nested .gitignore", ["foo"], "g"), ("nested .gitignore --files", ["--files"], "g"),
 ("subfolder uses parent rules", ["foo"], "g/p"), ("no repo, no .gitignore", ["foo"], "n"), ("subfolder --files", ["--files"], "g/p/sub"),
 ("latin-1 dot", ["caf. foo"], "t"), ("invert + ignore case", ["-iv", "BAR"], "t"), ("invert count", ["-vc", "foo"], "t"), ("invert list", ["-vl", "foo"], "t"),
 ("empty pattern", [""], "t"), ("big file invert", ["-v", "foo[0-5]"], "big.txt"), ("lazy repeat", ["fo+?o"], "t"), ("-w regex", ["-w", "ba[rz]|one"], "t"), ("\\B", [r"\Bbar"], "t"),
 ("missing file is an error", ["foo"], "does-not-exist"),
 ("bad pattern is an error", ["(foo"], "t"),
 ("count", ["-c", "foo"], "t"), ("list", ["-l", "foo"], "t"), ("fixed", ["-F", "a.b"], "t"),
 ("big file literal", ["foo3 bar"], "big.txt"), ("big file alternation", ["foo3 bar$|^tail"], "big.txt"),
 ("big file count", ["-c", "foo[1-3]"], "big.txt"), ("big file no match", ["zzz"], "big.txt"),
]
fails = 0
for c in cases:
    ok, name, args, path, v, r, norm = check(*c)
    if not ok:
        fails += 1
        a, b = norm(v[1]), norm(r[1])
        print(f"FAIL {name}: {args} exit {v[0]} vs {r[0]}, rows {len(a)} vs {len(b)}")
print(f"CASES {len(cases)-fails}/{len(cases)} match ripgrep")

# catastrophic backtracking
put("evil.txt", "a" * 40 + "!\n")
import time
for pat in ("(a+)+b", "(a|aa)+$", "(a|a)*b"):
    t = time.time(); c, _ = run([VG, "-E", pat, os.path.join(ROOT, "evil.txt")])
    print(f"evil {pat!r}: exit {c}, {time.time()-t:.2f}s")

# random regexes over random small-alphabet files
rnd = random.Random(SEED)
def atom(d):
    k = rnd.random()
    if k < .5: return rnd.choice("abc")
    if k < .6: return "."
    if k < .72: return rnd.choice(["[ab]", "[^a]", "[a-c]", r"\w", r"\s", r"\d"])
    if k < .77 : return rnd.choice(["^", "$"]) if d < 2 else "a"
    if d >= 3: return rnd.choice("abc")
    return "(" + alt(d + 1) + ")"
def rep(d):
    a = atom(d)
    return a + rnd.choice(["", "", "", "*", "+", "?", "{2}", "{1,2}", "{0,1}"]) if a not in "^$" else a
def alt(d): return "|".join("".join(rep(d) for _ in range(rnd.randint(1, 4))) for _ in range(rnd.choice([1, 1, 2, 3])))
for i in range(8):
    put(f"f/{i}.txt", "\n".join("".join(rnd.choice("aabbcc 1é") for _ in range(rnd.randint(0, 9))) for _ in range(40)))
pats = [alt(0) for _ in range(FUZZ)]
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(lambda p: check("fuzz", ["-E", p], "f", ["-e", p]), pats))
bad = [x for x in res if not x[0]]
print(f"FUZZ {len(res)-len(bad)}/{len(res)} random patterns match ripgrep")
for _, _, args, _, v, r, norm in bad[:8]:
    print("   ", args[1], "rows", len(norm(v[1])), "vs", len(norm(r[1])), "exit", v[0], r[0])
shutil.rmtree(ROOT)
sys.exit(1 if fails or bad else 0)
