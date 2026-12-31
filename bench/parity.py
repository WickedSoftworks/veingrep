#!/usr/bin/env python3
"""Compare veingrep's results with ripgrep's. Usage: parity.py VEINGREP RG [seed] [fuzz_count]"""
import os, random, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

VG, RG = (os.path.abspath(p) for p in sys.argv[1:3])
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
# byte-order marks; e/fffe.txt is the case from Muse's diff_test.py
enc = "foo one\r\ncafé foo 😀\n\nbar end foo"
put("e/le.txt", b"\xff\xfe" + enc.encode("utf-16-le")); put("e/be.txt", b"\xfe\xff" + enc.encode("utf-16-be"))
put("e/odd.txt", b"\xff\xfe" + enc.encode("utf-16-le") + b"\x41"); put("e/nomark.txt", enc.encode("utf-16-le"))
put("e/lone.txt", b"\xff\xfe\x00\xd8f\0o\0o\0\n\0\x00\xdcx\0"); put("e/nul.txt", b"\xff\xfe" + "foo\0x\n".encode("utf-16-le"))
put("e/utf8.txt", b"\xef\xbb\xbffoo\nbar\n"); put("e/only16.txt", b"\xff\xfe"); put("e/only8.txt", b"\xef\xbb\xbf")
put("e/fffe.txt", b"\xff\xfe foo bad() {}\nfoo ok() {}\x80\x81\nplain line\n")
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
put("big16.txt", b"\xff\xfe" + (big + "tail bar").encode("utf-16-le")); put("big8.txt", b"\xef\xbb\xbf" + (big + "tail bar").encode())

# names that mean something to cmd.exe
for f in ("a b.txt", "a&echo foo&.txt", "100%.txt", "%PATH%.txt", "a^b.txt", "!x!.txt"): put("pre/" + f, "foo " + f)
put("pre.cmd", "@type %1\r\n")

def run(argv, cwd=None):
    try:
        r = subprocess.run(argv, capture_output=True, timeout=4, stdin=subprocess.DEVNULL, cwd=cwd)
        return r.returncode, r.stdout
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b""

def check(name, args, path, rgx=None):
    # Without a path, the current folder is searched.
    p, cwd = ([os.path.join(ROOT, path)], None) if path else ([], os.path.join(ROOT, "t"))
    v = run([VG, *args, *p], cwd)
    r = run([RG, "--no-config", "-nH", "--no-heading", "--color=never", "--path-separator=/", *(rgx or args), *p], cwd)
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
 ("no path, no standard input", ["foo"], None), ("missing file is an error", ["foo"], "does-not-exist"),
 ("bad pattern is an error", ["(foo"], "t"),
 ("count", ["-c", "foo"], "t"), ("list", ["-l", "foo"], "t"), ("fixed", ["-F", "a.b"], "t"),
 ("big file literal", ["foo3 bar"], "big.txt"), ("big file alternation", ["foo3 bar$|^tail"], "big.txt"),
 ("big file count", ["-c", "foo[1-3]"], "big.txt"), ("big file no match", ["zzz"], "big.txt"),
 *[(f"marks {a}", a, "e") for a in (["foo"], ["^foo"], ["-v", "foo"], ["-c", "foo"], ["-l", "foo"], ["é foo ."], ["foo$"], ["-v", "zzz"], ["-vc", "zzz"], ["-c", ""])],
 *[(f"named {f}", ["foo"], f"e/{f}.txt") for f in ("le", "be", "odd", "nomark", "lone", "nul", "utf8", "only16", "only8", "fffe")],
 ("big UTF-16 file", ["foo3 bar"], "big16.txt"), ("big UTF-16 anchors", ["^line 0 |^tail"], "big16.txt"), ("big UTF-8 mark", ["-c", "^line 0 "], "big8.txt"),
 *([("--pre with a batch file", ["--pre", os.path.join(ROOT, "pre.cmd"), "foo"], "pre")] if os.name == "nt" else []),
]
fails = 0
for c in cases:
    ok, name, args, path, v, r, norm = check(*c)
    if not ok:
        fails += 1
        a, b = norm(v[1]), norm(r[1])
        print(f"FAIL {name}: {args} exit {v[0]} vs {r[0]}, rows {len(a)} vs {len(b)}")
# Like `vg foo | head -1`. Elsewhere a signal may end it.
for f in ("big.txt", "big16.txt", "t"):
    if f == "t": put("t/long.txt", "foo line\n" * 500000)
    p = subprocess.Popen([VG, "foo", os.path.join(ROOT, f)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.stdout.read(10); p.stdout.close(); err = p.stderr.read()
    if p.wait() not in (0, -13) or err:
        fails += 1
        print(f"FAIL closed pipe, {f}: exit {p.returncode}, {err}")
total = len(cases) + 3
print(f"CASES {total-fails}/{total} match ripgrep")

# catastrophic backtracking
put("evil.txt", "a" * 40 + "!\n")
import time
for pat in ("(a+)+b", "(a|aa)+$", "(a|a)*b"):
    t = time.time(); c, _ = run([VG, pat, os.path.join(ROOT, "evil.txt")])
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
    res = list(ex.map(lambda p: check("fuzz", ["-e", p], "f"), pats))
bad = [x for x in res if not x[0]]
print(f"FUZZ {len(res)-len(bad)}/{len(res)} random patterns match ripgrep")
for _, _, args, _, v, r, norm in bad[:8]:
    print("   ", args[1], "rows", len(norm(v[1])), "vs", len(norm(r[1])), "exit", v[0], r[0])
shutil.rmtree(ROOT)
sys.exit(1 if fails or bad else 0)
