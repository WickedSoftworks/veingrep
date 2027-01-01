#!/usr/bin/env python3
"""Bugs that were found by comparing with ripgrep 16.0, and random globs. Usage: reported.py VG RG [seed] [random_count]

Takes about 20 seconds. RG must be ripgrep 16.0.0 with PCRE2. Needs a system with symbolic links."""
import concurrent.futures as cf, gzip, os, random, re, shlex, shutil, subprocess, sys, tempfile, time
VG, RG = (os.path.abspath(p) for p in sys.argv[1:3])
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 1
RANDOM_COUNT = int(sys.argv[4]) if len(sys.argv) > 4 else 1000
ROOT = os.path.realpath(tempfile.mkdtemp(prefix="vgreported"))
cases = []

def put(path, data):
    path = os.path.join(ROOT, path); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f: f.write(data if isinstance(data, bytes) else data.encode())

def folder(name, files, links={}):
    for f, d in files.items(): put(name + "/" + f, d)
    for f, to in links.items(): os.symlink(to, os.path.join(ROOT, name, f))

def check(name, where, line, stdin=None, env={}, first=("-nH", "-j1"), err=False):
    """`err` compares whether there was an error message, too."""
    cases.append((name, where, [os.fsencode(a) for a in (shlex.split(line) if isinstance(line, str) else line)], stdin, env, first, err))

def run(exe, c):
    name, where, args, stdin, env, first, err = c
    e = {"PATH": os.environ["PATH"], "HOME": ROOT + "/home", "TERM": "xterm", **{k.replace("@", "VG" if exe == VG else "RIPGREP"): v.replace("ROOT", ROOT) for k, v in env.items()}}
    kw = dict(input=stdin) if stdin is not None else dict(stdin=subprocess.DEVNULL)
    start = time.time()
    try: p = subprocess.run([exe, *(["--no-mmap"] if exe == RG else []), *first, *args], cwd=os.path.join(ROOT, where), env=e, capture_output=True, timeout=10, **kw)
    except subprocess.TimeoutExpired: return "timeout", b"", b"", 10
    out = re.sub(rb'"elapsed(_total)?":\{[^}]*\}|"bytes_searched":\d+|\d+ bytes searched|[\d.]+ seconds', b"", p.stdout)
    if name == "broken settings": out = b""
    return p.returncode, out, p.stderr, time.time() - start

os.makedirs(ROOT + "/home")

# ---- cases -----------------------------------------------------------

NUL = b"foo\0b\n"
folder("one", {"f": "foo\n", "x": "x foo\n", "two": "foo\nfoo\nx\nfoo\n", "nul": NUL, "nulv": b"foo a\nfoo\0b\n", "nul3": b"foo\nfoo\0foo\nx\n", "bad": b"foo\xff\n\xfffoo\nxfoo\xff\n", "vim": "foo\nx\n",
               "many": "foo foo foo foo\nfoo\n", "crlf": "foo\r\nx\r\ny\r\nz\r\nfoo\r\n", "rec": b"foo\na\0b\nfoo\0c\0", "ms": "foo foo\nfoo foo\n", "tabs": "\t" * 20 + "foo bar\n"})

for p in [r"\p{Lu}", r"\P{Lu}", r"\p{Ll}", r"\PL", r"[\p{Lu}]", r"\p{Greek}"]: check("case of classes", "one", ["-i", "-o", p, "f"]); check("case of classes", "one", ["-o", "(?i)" + p, "f"])
for o in ["-l", "-q", "--files-without-match", "-c", "-l -x", "-l -v", "-q -v", "--files-without-match -v", "-l --binary", "-l -a"]:
    for p in ["'foo$'", "foo", "'^b'", "'^foo$'"]:
        for f in ["nul", "nulv", "nul3", "."]: check("lists of binary files", "one", f"--sort path {o} {p} {f}")
for o in ["-w", "-w -o", "-w -c", "-x", "-w -v"]: check("-w in broken text", "one", f"-P {o} foo bad"); check("-w in broken text", "one", f"{o} foo bad")

folder("repo", {".git/HEAD": "x", "sub/.gitignore": "*.log\n", "sub/x.log": "foo\n", "sub/y": "foo\n", "sub/deep/z.log": "foo\n", ".gitignore": "y\n", "top.log": "foo\n"}, {"../lnk": "repo/sub", "sub/l2": "deep"})
for o in ["--no-ignore-parent", "", "--no-ignore-parent --no-require-git", "--no-ignore-vcs --no-ignore-parent"]:
    for d in ["", ".", "deep", "./deep/"]: check("--no-ignore-parent", "repo/sub", f"--sort path -l {o} foo {d}"); check("--no-ignore-parent", "repo", f"--sort path -l {o} foo {d.replace('deep', 'sub')}")
for o in ["", "-L", "--no-ignore-parent"]:
    for d in ["lnk", "lnk/", "repo/sub", "lnk/deep", "repo"]: check("links to folders", ".", f"--sort path -l {o} foo {d}")
    check("links to folders", "lnk", f"--sort path -l {o} foo"); check("links to folders", "lnk", f"--sort path -l {o} foo ./")
folder("jj", {".jj/x": "", ".gitignore": "*.log\n", "a.log": "foo\n", "b": "foo\n", "sub/c.log": "foo\n", "sub/.gitignore": "d\n", "sub/d": "foo\n"})
folder("jj/in/", {".git/x": "", "e.log": "foo\n"}); folder("repo2", {".git/HEAD": "", ".gitignore": "*.log\n", "jj/.jj/x": "", "jj/a.log": "foo\n", "jj/b": "foo\n"})
for o in ["", "--no-ignore-vcs", "--no-ignore-parent", "--no-require-git", "-u"]:
    for d in ["jj", "jj/sub", "jj/in", "repo2", "repo2/jj"]: check(".jj", d, f"--sort path -l {o} foo"); check(".jj", ".", f"--sort path -l {o} foo {d}")
folder("glob", {".git/HEAD": "", "a.one": "foo\n", "a.two": "foo\n", "a.three": "foo\n", "a.four": "foo\n"})
folder("conf", {"g": "[core]\n\texcludesFile = ROOT/conf/ig1\n", "s": "[core]\n excludesfile = ~/ig3\n", "none": "[user]\nname = x\n", "ig1": "*.one\n", "ig2": "*.two\n", "section": "[other]\nexcludesfile = ROOT/conf/ig2\n"})
put("conf/g", "[core]\n\texcludesFile = " + ROOT + "/conf/ig1\n"); put("conf/section", "[other]\nexcludesfile = " + ROOT + "/conf/ig2\n")
folder("home1", {".gitconfig": f"[core]\nexcludesfile = {ROOT}/conf/ig2\n", "ig3": "*.three\n", ".config/git/ignore": "*.four\n"}); folder("home2", {".config/git/ignore": "*.four\n", "ig3": "*.three\n"})
for h in ["home", "home1", "home2"]:
    for g in [None, "ROOT/conf/g", "ROOT/conf/none", "ROOT/conf/missing", "", "ROOT/conf/section"]:
        for s in [None, "ROOT/conf/s", "ROOT/conf/g", ""]: check("Git settings", "glob", "--files --sort path", env={"HOME": ROOT + "/" + h, **({} if g is None else {"GIT_CONFIG_GLOBAL": g}), **({} if s is None else {"GIT_CONFIG_SYSTEM": s})}, first=())

for o in ["-c", "--count-matches", "--passthru", "-c -v", "-l", "", "-C1", "--stats -c", "--json", "-c -m2", "-c -m5", "--count-matches -m1"]:
    check("--stop-on-nonmatch", "one", f"{o} --stop-on-nonmatch foo two" + ("" if "stats" not in o and "json" not in o else " --no-stats" if "stats" in o else " -l")); check("--stop-on-nonmatch", "one", f"{o.replace('--stats', '').replace('--json', '-o')} --stop-on-nonmatch foo", b"foo\nfoo foo\nx\nfoo\n")
for o in ["--vimgrep", "-o", "", "--vimgrep -C1", "--vimgrep -o", "--vimgrep --passthru", "--column", "-r X --vimgrep", "-r X"]: check("-U -v", "one", f"-U -v {o} 'foo$' vim"); check("-U -v", "one", f"-U -v {o} 'foo\\n' ms"); check("-U -v", "one", f"-U {o} 'foo$' vim")
good = gzip.compress(b"foo\nbar\nfoo two\n", mtime=0); crc = bytearray(good); crc[-7] ^= 1; big = gzip.compress(b"foo line\n" * 30000, mtime=0)
folder("zip", {"junk.gz": good + b"junk", "crc.gz": bytes(crc), "good.gz": good, "two.gz": good + good, "cut.gz": good[:-9], "cutbig.gz": big[:200], "none.gz": good[:12], "len.gz": good[:-1] + b"\1"})
for f in ["junk", "crc", "good", "two", "cut", "cutbig", "none", "len"]: check("broken gzip", "zip", f"-z foo {f}.gz", err=True); check("broken gzip", "zip", f"-z -c foo {f}.gz", err=True)
check("broken gzip", "zip", "-z -l --sort path foo .", err=True)
put("pre/half", "#!/bin/sh\necho foo; echo bar; echo foo\nexit 3\n"); put("pre/say", "#!/bin/sh\necho foo; echo oops >&2\nexit 1\n"); put("pre/quiet", "#!/bin/sh\ncat \"$1\"\necho warn >&2\n")
put("pre/loud", "#!/usr/bin/perl\nfor (1..20000) { print \"foo $_\\n\"; print STDERR \"a longer message $_\\n\" }\n")
for f in ["half", "say", "quiet", "loud"]: os.chmod(ROOT + "/pre/" + f, 0o755)
for s in ["half", "say", "quiet", "nope", "cat"]:
    for o in ["", "-c"] + ["-l"] * (s not in ("half", "say")): check("--pre", "one", [*shlex.split(o), "--pre", s if s in ("cat", "nope") else ROOT + "/pre/" + s, "foo", "f"], err=True)
for o in ["--max-bytes 9", "--max-bytes 70000 -c"]: check("--pre", "zb", [*o.split(), "--pre", "cat", "foo", "late"], err=True)
for o in ["-c", "-o"]: check("--pre", "one", [*o.split(), "--pre", ROOT + "/pre/loud", "foo", "f"], err=True)
# Rows of `-o` are written some hundred at a time.
put("one/long", "ab1 cd_2 " * 700 + "\n" + "x\n" + "ab1 " * 256 + "\n" + "ab1 " * 257 + "\n")
for o in ["", "--column", "--color=always", "-N", "-I", "--stats -q", "-m2"]:
    for p in ["[a-z]+", "ab", ".", "x*", "ab(?=1)"]: check("-o", "one", [*o.split(), *["-P"] * ("?=" in p), "-o", p, "long"])
folder("pat", {"bad": b"foo\n\xff\n", "badf": b"\xff\n", "f": b"foo\n\xff\n"})
check("broken patterns", "pat", ["-f", "bad", "f"], err=True); check("broken patterns", "pat", ["-F", "-f", "badf", "f"], err=True)
for a in [[b"\xff"], [b"fo\xffo", "f"], ["-e", b"\xff", "f"], [b"-e\xff", "f"], ["-r", b"\xff", "foo", "f"], ["-g", b"\xff", "foo"], ["foo", b"\xff"], ["\ufffd", "f"]]: check("broken patterns", "pat", a, err=True)
check("no Unicode", "pat", ["--no-unicode", "[é]", "f"], err=True); check("no Unicode", "pat", ["--no-unicode", "é", "f"], err=True); check("no Unicode", "pat", [r"(?-u)[é]", "f"], err=True); check("no Unicode", "pat", [r"(?-u)[\xff]", "f"], err=True); check("no Unicode", "pat", [r"(?-u)[^é]", "f"], err=True); check("no Unicode", "pat", ["--no-unicode", "[a-é]", "f"], err=True); check("no Unicode", "pat", ["-P", "--no-unicode", "[é]", "f"])

folder("deep", {".git/HEAD": "", ".gitignore": "**/a/" * 12 + "z\n", "/".join(["a"] * 32) + "/f": "foo\n"}); check("many **", "deep", "-l foo .")
folder("deep2", {".ignore": "**/a*/**/*b/**/**/c\nx/**/**/y\n/**/q/**\n", "a1/xb/c": "foo\n", "a1/b/d/c": "foo\n", "x/y": "foo\n", "x/1/2/y": "foo\n", "q/a": "foo\n", "r/q/b/c": "foo\n", "c": "foo\n"}); check("many **", "deep2", "--files --sort path")
check("--max-bytes", "one", "--max-bytes 9 -c foo /dev/zero"); check("--max-bytes", "one", "--max-bytes 9 -c foo", b"foo\n" * 9)
for o in ["", "-c", "-l", "-C1", "-U", "--json -q"]:
    for n in [1, 3, 4, 5, 9, 100]: check("--max-bytes", "one", f"--max-bytes {n} {o} foo two"); check("--max-bytes", "one", f"--max-bytes {n} {o} foo", b"foo\nfoo\nx\nfoo\n")
folder("brace", {".ignore": "{a,b}" * 24 + "\n{x,y}*{1,2}\n", "ab" * 12: "foo\n", "ab" * 11 + "ac": "foo\n", "x1": "foo\n", "y332": "foo\n", "z1": "foo\n"}); check("many {}", "brace", "--files --sort path")

for o in ["-n", "-n --vimgrep", "-o", "--column", "-b", "-c", "--json", "-C1", "-U", "-U -o"]: check("-r with lines", "one", [*shlex.split(o), "-r", "X\nY", "foo", "two"]); check("-r with lines", "one", [*shlex.split(o), "-r", "X\n", "foo", "many"])
for o in ["-b --vimgrep", "-b --vimgrep -o", "-b --column", "-b -o", "-U -b --vimgrep", "-b --vimgrep -r Z", "-b --vimgrep -C1"]: check("-b --vimgrep", "one", f"{o} foo x many")
check("-b --vimgrep", "one", "-U -b --vimgrep 'foo\\nfoo' two")
for o in ["-c", "--count-matches", "-c -0", "-c --field-context-separator %", "-c -I", "", "-C1"]: check("separators", "one", f"{o} --field-match-separator @ foo f x")
for o in ["-l", "-c", "--count-matches", "--files-without-match", "--heading", "-c -0", "-l -0", "--heading -C1", "-C1", "--files", "--heading --column", "-c -I", "--color always -l"]:
    check("--null-data", "one", f"--null-data {o} foo rec f two"); check("--crlf", "one", f"--crlf {o} foo crlf f two"); check("--crlf", "one", f"--crlf {o} 'foo$' crlf two")
check("--crlf", "one", "--crlf --heading -A0 -B0 foo crlf f"); check("--crlf", "one", "--crlf -C0 foo crlf f"); check("--crlf", "one", "--crlf -B1 --context-separator XX foo crlf f")
for o in ["--vimgrep", "", "--column", "-o", "--vimgrep -o", "-U --vimgrep", "--vimgrep -r Zap"]:
    for n in [1, 5, 9, 11, 12]: check("cut rows", "one", f"-M{n} --max-columns-preview {o} foo many"); check("cut rows", "one", f"-M{n} {o} foo many")
for o in ["-v", "", "-v -c", "-l", "-v -l", "-v -m1", "-c", "-v -C1", "-v -U", "-v --files-without-match", "-v --count-matches", "-v --json"]:
    for f in ["two", "nul3", "many", "nulv"]: check("--stats", "one", f"-q --stats {o} foo {f}"); check("--stats", "one", f"--stats {o} foo {f}")
put("conf/badline", "--nope\n")
for a in ["--help", "--version", "-h", "-V", "--type-list", "foo f", "--files"]: check("broken settings", "one", a, env={"@_CONFIG_PATH": "ROOT/conf/badline"}, first=())

folder("g", {"!f": "", "f": "", "cf": "", "foo/baz": "", "foo/x": "", "a b": "", "a": "", "x": "", "[x": "", "{x": "", "{}": "", "sub/x": "", "sub/f": "", "b/c": "", "zz": "", "-": ""})
for g in ["[z-a]*", "{*,!f}", "!{f,x}", "{f,!x}", "{}", "{,c}f", "[a/]*", "[!a/]*", "a[/]b", "b[/]c", "/x", "/sub", "sub/x", "!/x", "{a,b}/c", "{}f", "{,}f", "{f}", "{{f,x},a}", "a{,b}", "[]a]", "[a-]*", "[--a]", "**", "/", "!", "foo//baz", "//x", "./x", "b/**", "\\!f", "!!f", "x\\", "[", "{", "}", "a}", "[[:alpha:]]", "[^a]", "{[,],x}", "b/", "sub/", "**/x", "**x", "x**", "s**/x", "sub/**/x", "*/x", "?", "{sub,b}/*", "{**/x,f}", "{/x,f}"]:
    check("globs", "g", ["--files", "--sort", "path", "-g", g], first=(), err=True); check("globs", "g", ["--files", "--sort", "path", "-g", g, "./."], first=())
for i, r in enumerate(["foo//baz", "{}", "{,c}f", "[a/]*", "x\\", "{x", "[x", "{*,!f}", "!{f,x}", "*\n!{f,x}", "[z-a]*", "/x", "//x", "a\\ b", "a b ", "a b\\ ", "\\!f", "\\#x", "}", "a}", "{f,x}", "sub//", "foo/baz/", "[[:alpha:]]", "**", "/**", "b/**", "[!a]", "{}f\nx", "{foo/baz,x}", "[x\nf", "!", "! f", "/", "//", "[[:alpha:]", "[x[a]", "[x[f]*", "[[:x:]{f,[x]}"]):
    folder(f"ig{i}", {".ignore": r + "\n", "!f": "", "f": "", "cf": "", "foo/baz": "", "foo/x": "", "a b": "", "a b ": "", "a": "", "x": "", "[x": "", "{x": "", "{}": "", "sub/x": "", "sub/f": "", "b/c": "", "x\\": "", "}": "", "a}": ""})
    check("globs", f"ig{i}", "--files --sort path", first=(), err=True)

folder("zb", {"b": b"abc foo\nx\0y\nfoo z\n", "b2": b"foo line\n" * 20000 + b"\nx\0y\nfoo\n", "t": "foo\n", "late": b"foo\n" + b"line\n" * 200000 + b"a\0b foo\n", "b.gz": gzip.compress(b"abc foo\nx\0y\nfoo z\n", mtime=0)})
for o in ["", "-c", "-l", "-o", "-a", "--binary", "-C1", "-v", "--json", "-m1"]:
    for f in ["b", "b2", "t", "b.gz", "--sort path .", "late"]: check("-z on binary files", "zb", f"-z {o} foo {f}" if o != "--json" else f"-z --json -q foo {f}")

check("types", "one", "--type-list", first=())
folder("in", {"a": "foo\n", "b": "foo\n", "c d": "foo\n", "one": "a\nb\n", "gap": "a\n\nb\n", "none": "", "miss": "a\nnope\n", "nl": "\n", "crlf": "a\r\nb\r\n", "zero": b"a\0b\0", "sub/x": "foo\n", "dir": "sub\n", "noend": "a\nb"})
for f in ["one", "gap", "none", "miss", "nl", "crlf", "dir", "noend"]:
    for more in ["", "b", "b a", "sub"]: check("--in", "in", f"--in {f} foo {more}", err=True)
    check("--in", "in", f"--files --sort path --in {f}", first=(), err=True); check("--in", "in", f"--in {f} --in one -l foo c", err=True)
check("--in", "in", "--in0 zero foo c", err=True); check("--in", "in", "--in - foo b", b"a\n", err=True); check("--in", "in", "--in missing foo", err=True)
for p in [r"\s", r"foo\nfoo", "foo", r"\n", r"foo$", r"(?s)foo.*", "^", "x*", r"o\s"]:
    for o in ["", "-C1", "-v", "-m1", "-r Z", "-A1"]: check("-U --json", "one", ["-U", "--json", *shlex.split(o), "--no-stats", p, "ms"]); check("-U --json", "one", ["-U", "--json", *shlex.split(o), p, "two"])
for p in ["^", "$", "^foo", "foo$", "^.", "x*", r"^\w", r"\w$"]:
    for o in ["-o", "-c", "--count-matches", "", "-o -b", "--column", "-l"]: check("anchors with --null-data", "one", ["--null-data", *shlex.split(o), p, "rec"])
folder("tab", {"x": "", "x\t": "", ".ignore": "x\t\n", "y ": "", "y": "", "z\t ": "", "z\t": "", "z": ""}); check("spaces in rules", "tab", "--files --sort path", first=())
folder("tab2", {"x": "", "x\t": "", ".ignore": "y \nz\t \n", "y ": "", "y": "", "z\t ": "", "z\t": "", "z": ""}); check("spaces in rules", "tab2", "--files --sort path", first=())
folder("gn", {"x": "", "x.toml": "", "y.toml": "", "sub/z.toml": "", "sub/q": ""})
for a in [["-G", "!*.toml"], ["-G", "*.toml"], ["-G", "!sub"], ["-G", "sub", "-g", "*.toml"], ["-g", "*", "-G", "!x"], ["-G", "!!x"], ["-G", ""], ["-g", ""], ["-g", "!"]]: check("spaces in rules", "gn", ["--files", "--sort", "path", *a], first=())

# ---- random globs ----------------------------------------------------

rnd = random.Random(SEED)
names = ["a","b","ab","ba","aa","A","c","a.b","b.a",".a","]","[","!a","{a","a}","a,b","-","^","\\","a\\","#a"," a","[a]","ac","abc","x y"]
dirs = ["a","b","ab","a/b","a/a","b/a/b","a/b/a/b","c","c/ab",".a","[a"]
atoms = ["a","b","c","*","**","?","/","/","{","}",",","[","]","!","-","\\","^","[ab]","[!a]","[a-c]","{a,b}","{a,}","**/","/**","*/","a/","{*,a/b}"," ","[]a]","[a/b]","[:alpha:]","[[:alpha:]]",".","#","\\!","\\*","{a,{b,c}}","[a-]","[\\]]","[\\a]","\t","[a-b-c]","[!]a]","[:a:]","[[:digit:]b]","[a-[:alpha:]]","[[:x:]]","[^a]","--"]
for d in dirs: os.makedirs(os.path.join(ROOT, "rnd", d), exist_ok=True)
for d in ["", *dirs]:
    for f in rnd.sample(names, 9) + ["a1"]:
        if not os.path.isdir(os.path.join(ROOT, "rnd", d, f)): put(os.path.join("rnd", d, f), "")
def glob(): return "".join(rnd.choice(atoms) for _ in range(rnd.randint(1, 6)))
for i in range(RANDOM_COUNT):
    kind = rnd.choice("gGIf")
    # ripgrep takes a glob for a comment if it starts with a #.
    if kind in "gG": args = ["-" + kind + glob().lstrip("#") for _ in range(rnd.choice([1, 1, 1, 2]))]
    else: put(f"rules/{i}", glob() + "\n" + (glob() + "\n") * rnd.randint(0, 1)); args = ["--ignore-file", f"{ROOT}/rules/{i}"]
    # These are beyond reason.
    if any(x in (a[2:] if kind in "gG" else open(args[1]).read()) for a in args for x in ("//", "\\/", "[/--")): continue
    args += rnd.choice([[], [], [], ["--glob-case-insensitive"], ["--ignore-file-case-insensitive"]]) + rnd.choice([[], [], ["--hidden"]])
    check("random globs", "rnd", ["--files", "--sort", "path", *args, *rnd.choice([[], [], ["./"], ["a"], ["./."], [ROOT + "/rnd"]])], first=(), err=True)

# ---- running ---------------------------------------------------------

tally = {}
with cf.ThreadPoolExecutor(8) as pool:
    for c, a, b in pool.map(lambda c: (c, run(RG, c), run(VG, c)), cases):
        ok = a[:2] == b[:2] and (not c[6] or bool(a[2]) == bool(b[2])) and b[3] < 5
        t = tally.setdefault(c[0], [0, 0]); t[ok] += 1
        if not ok and t[0] <= 8: print("DIFFERS", c[0] + ":", b" ".join(c[2])[:160], f"\n  rg {a[0]} {a[1][:200]} {a[2][:110]}\n  vg {b[0]} {b[1][:200]} {b[2][:110]} {b[3]:.1f} s")
for name, (bad, good) in tally.items(): print(f"{name}: {good} of {good + bad} match ripgrep")
shutil.rmtree(ROOT)
sys.exit(any(bad for bad, _ in tally.values()))
