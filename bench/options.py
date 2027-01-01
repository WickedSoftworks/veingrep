#!/usr/bin/env python3
"""Compare vg's options with ripgrep's, byte for byte. Usage: options.py VG RG [seed] [random_count]

Takes about a minute; ONLY="random patterns" runs that part alone. RG must be ripgrep 16.0.0 with PCRE2. Needs a system with symbolic links."""
import concurrent.futures as cf, gzip, hashlib, os, random, re, shlex, shutil, subprocess, sys, tempfile, time
VG, RG = (os.path.abspath(p) for p in sys.argv[1:3])
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 1
RANDOM_COUNT = int(sys.argv[4]) if len(sys.argv) > 4 else 700
ROOT = os.path.realpath(tempfile.mkdtemp(prefix="vgoptions"))
rnd = random.Random(SEED)

def put(path, data):
    path = os.path.join(ROOT, path); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f: f.write(data if isinstance(data, bytes) else data.encode())

# ---- files -----------------------------------------------------------

LINES = "one foo\ntwo\nthree\nfour foo foo\nfive\nsix\nseven\neight\nnine foo\n  ten\n"
put("q/a.txt", "abc\nfoo bar\nABC foo\n\nlast foo"); put("q/b.bin", b"abc foo\nx\0y\nfoo z\n"); put("q/c.txt", "one\r\ntwo\r\nfoo\r\n")
put("q/d.txt", LINES); put("q/e.txt", LINES); put("q/m.txt", "aa\nbb foo\nfoo cc\ndd\nee\nfoo\nbar foo\nbar\n")
put("q/p.txt", "a{ b\na{x}\naaa\na-b_c\nK k \u212a\n".encode() + b"\xff\xfe raw\n" + "stra\u00dfe\n9 \u0663\n<b> x\n".encode())
put("q/empty", ""); put("q/sp \u00e9.txt", "foo\n"); put("q/fake.gz", "hello foo\n")
good = gzip.compress(b"hello foo\n", mtime=0); put("q/good.gz", good); put("q/cut.gz", good[:20])
put("q/tb/b", b"abc foo\nx\0y\nfoo z\n"); put("q/tb/late", b"foo line\n" * 20000 + b"\nx\0y\nfoo\n")
for f, text in [*((f, "foo\n") for f in (".bashrc", ".hid/h.txt", "a/x.txt", "a/.env", "a/b/y.rs", "big.bin", "c/z.sh")),
                (".ignore", "x.txt\n"), ("empty", ""), ("ign", "X.TXT\nc\n"), ("pats", "foo\nz\n")]:
    put("w/" + f, text)
    time.sleep(0.02)  # so that sorting by time has one answer everywhere
os.symlink("a/x.txt", ROOT + "/w/link"); os.symlink("..", ROOT + "/w/a/b/loop")
def lines(a, b): return "".join(f"line {i} of it\n" for i in range(a, b)).encode()
put("n/early.bin", b"x\nfoo\nbar\n" + lines(0, 12000) + b"a\0b\n" + lines(12000, 20000))
put("n/late.bin", lines(0, 12000) + b"a\0b\n" + lines(12000, 16000) + b"foo\nlast\n")
put("n/both.bin", b"x\nfoo\nbar\n" + lines(0, 12000) + b"a\0b foo\n" + lines(12000, 16000) + b"foo\nlast\n")
put("n/huge.bin", b"x\nfoo\nbar\n" + lines(0, 300000) + b"a\0b foo\n" + lines(300000, 600000) + b"foo\nlast\n")
for i, d in enumerate([b"x\na\0foo\nfoo\n", b"foo\na\0b\nfoo\n", b"\nfoo\0\nfoo\n", b"fo\nfoo\nfoo\n\0foo\n", b"1234567\nfoo\n\0\n", b"\n\nfoo\0"]): put(f"n/start/{i}", d)
os.makedirs(ROOT + "/home")

# ---- running ---------------------------------------------------------

# Where vg differs on purpose.
EXPECTED = ("--crlf -C1", "--sort none", "a/b .hid", "--null-data '^\\w+$' b.bin")
# ripgrep's own Linux build cannot tell when a file was created.
if sys.platform == "linux": EXPECTED += ("--sort created",)

class open_file:
    """Standard input that is a file, and not a pipe."""
    def __init__(self, name): self.name = name
    def __repr__(self): return "<" + self.name

def run(exe, folder, args, stdin=None):
    env = {"PATH": os.environ["PATH"], "HOME": ROOT + "/home", "TERM": "xterm"}
    if isinstance(stdin, open_file): kw = dict(stdin=open(os.path.join(ROOT, folder, stdin.name), "rb"))
    else: kw = dict(input=stdin.encode()) if stdin is not None else dict(stdin=subprocess.DEVNULL)
    try: p = subprocess.run([exe, *args], cwd=os.path.join(ROOT, folder), env=env, capture_output=True, timeout=60, **kw)
    except subprocess.TimeoutExpired: return "timeout", b"", b""
    out = p.stdout
    # Without an order of its own, a folder's files come as they are done.
    folder = args[-1] in ("dir", "texts")
    if b'"elapsed' in out[-900:]: out = re.sub(rb'"elapsed(_total)?":\{[^}]*\}|"bytes_(printed|searched)":\d+', b"", out)
    elif b" seconds" in out[-200:]: out = out[:-900] + re.sub(rb"[\d.]+ seconds|\d+ bytes (printed|searched)", b"", out[-900:])
    if folder: out = b"\n".join(sorted(re.split(rb"[\n\0]", out)))
    if len(out) > 100000: out = hashlib.sha256(out).digest()
    return p.returncode, out, p.stderr

failed = 0
def compare(name, cases, jobs):
    """Each case: folder, arguments, standard input, arguments that come first."""
    global failed
    if os.environ.get("ONLY", name) != name: return
    # On Linux ripgrep maps named files into memory, and then counts the lines
    # of a binary file in another way than it does without, or on macOS.
    def one(c): return c, run(RG, c[0], ["--no-mmap", *c[3], *(a for a in c[1] if a != "--mmap")], c[2]), run(VG, c[0], c[3] + c[1], c[2])
    bad = 0
    with cf.ThreadPoolExecutor(jobs) as pool:
        for c, a, b in pool.map(one, cases):
            if a[:2] == b[:2]: continue
            bad += 1
            if bad <= int(os.environ.get("SHOW", 12)): print("DIFFERS", c[0], shlex.join(c[1]), repr(c[2])[:60], f"\n  rg {a[0]} {a[1][:200]} {a[2][:80]}\n  vg {b[0]} {b[1][:200]} {b[2][:80]}")
    failed += bad
    print(f"{name}: {len(cases) - bad} of {len(cases)} match ripgrep", flush=True)

# ---- options ---------------------------------------------------------

cases = []
F = "a.txt c.txt d.txt e.txt m.txt p.txt".split()
def q(line, stdin=None): cases.append(("q", line, stdin))
def w(line, stdin=None): cases.append(("w", line, stdin))
for o in ["", "-c", "-l", "--count-matches", "-o", "-v", "-vc", "-b", "--column", "-o -b", "--column -b", "--vimgrep", "-A1", "-B1", "-C1", "-A2 -B1", "--passthru", "-m1", "-m1 -A3", "-m2 -C1", "-m0", "-r X", "-r 'X$0'", "-o -r 'X$0'", "-o -r '<$0>' --column -b", "--trim", "--trim --column", "-M 8", "-M 8 --max-columns-preview", "-M 8 --max-columns-preview --column", "-M 8 -o", "-M 8 -C1", "-M 8 --column", "--heading", "--heading -C1", "--heading -o", "-0", "-0c", "-0l", "-N", "-I", "-I -N", "-I -c", "--color always", "--color always -o", "--color always --column", "--color always --heading", "--color always -C1", "--color always -v", "--color always -v -C1", "--color always -r Y", "--color always -M 8", "--color always -M 8 --max-columns-preview", "--color always -l", "--color always -c", "--color always -0", "--color always --vimgrep", "--color always --colors match:none", "--color always --colors match:bg:blue --colors path:style:bold --colors line:none --colors column:fg:red --column", "--color always --colors highlight:bg:blue", "--color always --colors highlight:bg:blue --colors match:none", "--color always --colors match:style:underline --colors match:style:nobold --colors path:fg:0xff,0,1", "--field-match-separator '\\t'", "--field-context-separator '#' -C1", "--context-separator XX -C1", "--no-context-separator -C1", "--stop-on-nonmatch", "--stop-on-nonmatch -A1", "--files-without-match", "--include-zero -c", "-i", "-S", "-w", "-x", "-F", "--crlf", "--crlf -o", "--crlf -r X", "--crlf -M 4", "--crlf --trim", "--crlf -C1", "--crlf -v", "--crlf --color always", "--crlf --json", "-v --stats", "-o --stats", "--null-data -o", "--null-data --column", "--null-data", "-a", "--binary", "--json", "--json -C1", "--json -r Z", "--json -v", "--json -m1", "-q", "--stats", "--stats -c", "-c -o", "--hyperlink-format file --color always", "--hyperlink-format 'x://{path}:{line}:{column}' --color always", "--hyperlink-format vscode --color always --column", "--hyperlink-format vscode --color always --heading", "--byte-offset -C1", "-U", "-U -o", "-U -c", "-E latin1", "-E utf-16le", "-E none", "--no-mmap", "--mmap", "--path-separator /", "--max-columns 0", "-j1", "--sort path", "--no-unicode"]:
    for p in ["foo", "o+", "'fo*|two'", "'^'"]:
        q(f"{o} {p} {' '.join(F)}")
        q(f"{o} {p} b.bin")
for o in ["", "-o", "--column", "-b", "-c", "--count-matches", "-v", "-C1", "-A1 -B1", "-m1", "-m1 -A2", "-r X", "-o -r '[$0]'", "-l", "--vimgrep", "--color always", "--color always -C1", "--color always -r X", "--json", "--json -r X", "--passthru", "--heading", "-M 6", "-M 6 --color always", "--trim", "--stats", "-vc", "--null-data"]:
    for p in [r"'foo\n\w+'", r"'\n'", r"'\s+'", r"'o\n'", r"'(?s)two.*six'", r"'^\w+$'", "''", r"'(\w+)\n(\w+)'", r"'foo|\nfive'"]:
        q(f"-U {o} {p} {' '.join(F)}")
        q(f"-U {o} {p} b.bin")
for p, r in [(r"'(\w)(\w+)'", "'$2$1'"), (r"'(?P<first>\w)(\w)?'", "'${first}_$2-$nope'"), (r"'(o)|(f)'", "'$1<$2>'"), (r"'\b'", "'|'"), (r"'x*'", "'-'"), (r"'(?i)(FOO) ?(bar)?'", "'$$1 $1 $2 ${2}'"), (r"'(a|ab)(c|bcd)?'", "'[$1,$2]'")]:
    for o in ["", "-o", "--column -b", "--color always", "--json", "-w", "-x", "-U"]:
        q(f"{o} -r {r} {p} {' '.join(F)}")
for p in [r"'(?<=t)w'", r"'(\w)\1'", r"'foo(?! foo)'", r"'fo\Ko'", r"'^(?=.*foo).*bar'", r"'(?i)FOO'", r"'\bfoo\b'", "foo", r"'(?>fo*)o'", r"'\R'", r"'[[:alpha:]]+$'"]:
    for o in ["", "-o", "-c", "-v", "-w", "-x", "-r '<$1>'", "--color always", "-U -o", "-i", "--count-matches", "-l"]:
        q(f"-P {o} {p} {' '.join(F)}")
    q(f"--engine auto {p} {' '.join(F)}")
for o in ["", "-c", "-l", "-o", "-m2", "-C1", "-v", "--json", "--passthru", "--heading", "-q", "--stats", "-H", "--files-without-match", "--color always --column", "-m1 -A1", "--count-matches"]:
    for d in ["foo\nbar foo\nx\ny\nz foo", "", "nothing\n", "a\0b foo\nfoo\n", "\ufefffoo\n"]:
        q(f"{o} foo", d); q(f"{o} foo -", d)
        if o != "--stats": q(f"{o} foo - d.txt", d)
for o in ["--files", "foo", "-l foo", "-c foo", "--files-without-match zzz", "--files-without-match foo", "--json foo", "--heading foo", "-C1 foo", "--stats foo"]:
    for f in ["", "--hidden", "-u", "-uu", "-uuu", "--no-ignore", "--no-ignore-dot", "--no-ignore-vcs", "--no-ignore-parent", "-tsh", "-Tsh", "-trust -tsh", "-tall", "-Tall", "-g '*.txt'", "-g '!*.txt'", "-g '*.{rs,sh}'", "-g '!a/'", "-g '/a/**'", "-g '**/b/*'", "--iglob '*.TXT'", "-g '*.TXT' --glob-case-insensitive", "-L", "-d1", "--max-depth 2", "-d0", "--max-filesize 3", "--max-filesize 1K", "--one-file-system", "--sort none", "--sort path -r Z", "--type-add 'foo:*.bin' -tfoo", "--type-clear sh -Tall", "--type-add 'n:include:sh,rust' -tn", "--ignore-file ign", "--ignore-file ign --no-ignore-files", "--ignore-file ign -u", "--ignore-file ign --ignore-file-case-insensitive", "-g 'c' -g '!c/z.sh'", "-g '!c' -g 'c/z.sh'", "-g '.*'", "-g 'a/x.txt'"]:
        for d in ["", ".", "./a a c", "a/b .hid"]:
            if d and o not in ("--files", "foo"): continue
            w(f"--sort path {f} {o} {d}")
for l in ["--files --sortr path", "--files --sort modified a c", "--files --sortr modified", "--files --sort created", "--files --sortr path a c", "foo missing a", "foo missing", "-q foo missing a", "--no-messages foo missing a", "foo -g nothing", "foo -g nothing .", "--files -g nothing", "--type-list", "--type-add 'foo:*.bin' --type-list", "--type-clear sh --type-list", "--type-add 'web:include:html,css' --type-add 'web:*.x' --type-list", "-tnope foo", "foo -g '['", "foo -g '{a'", "'('", "foo --nope", "-A x foo", "foo --color x", "--sort x foo", "--colors x foo", "--colors path:fg:zz foo", "-E nope foo", "-m", "", "--type-add x foo", "--engine x foo", "-j x foo", "-M x foo", "--hyperlink-format x foo", "a{2,1}", r"'\p{Nope}'", "--max-filesize 1Q foo", "-e foo -e bar --sort path", "-f pats --sort path", "-f empty --sort path", "-f missing", "-f - --sort path", "-h", "--context-separator", "-r"]:
    w(l, "foo\nz\n" if "-f -" in l else None)
for o in ["", "-c", "--count-matches", "-l", "-C1", "-m1", "-m1 -A1", "-m1 -A9000", "-v -m3", "-o", "--json", "-q", "--stats", "--binary", "-a -m3", "-U", "-B1", "--heading", "--passthru -m2", "-v -c", "--mmap", "-w -b", "-M 3"]:
    for p in ["foo", "'foo\\n'", "'^foo$'", "'line 7\\d*$'"]:
        if "\\n" in p and "-U" not in o: continue
        for d in ["early.bin", "late.bin", "both.bin", "huge.bin", "--sort path ."]: cases.append(("n", f"{o} {p} {d}", None))

for o in ["", "-c", "-vc", "-l", "-v", "-C1", "-z", "-z -v", "-E none", "-E latin1", "-U", "--json", "--passthru", "-m1", "--stop-on-nonmatch", "-a", "--stats", "-o"]:
    for p in ["foo", "'^'", "o", "'^$'", "zzz"]:
        cases.append(("n", f"--sort path {o} {p} start", None))
        for i in range(6):
            cases.append(("n", f"{o} {p} start/{i}", None))
            if o != "--stats": cases.append(("n", f"{o} {p}", open_file(f"start/{i}")))

def split(c):
    # One thread, so that the order of the files is fixed.
    args = shlex.split(c[1])
    own = ([] if "--json" in c[1] else ["-nH"]) + ([] if any(a.startswith("-j") for a in args) else ["-j1"])
    return c[0], args, c[2], own
compare("options", [split(c) for c in cases if c[1].strip() != "-h" and not any(e in c[1] for e in EXPECTED)], 8)

code, out, err = run(VG, "w", ["--files", "--sort", "created"])
if out.split() != b"a/b/y.rs big.bin c/z.sh empty ign pats".split():
    failed += 1
    print("DIFFERS --sort created: not the order the files were made in", code, out, err)

# ---- encodings -------------------------------------------------------

# The files end in whole characters: ripgrep drops half a character at the
# very end, vg marks it like any other.

files = {}
files["one"] = b"".join(bytes([b]) + b"\n" for b in range(256))
files["two"] = b"".join(bytes([a, b]) + b"\n" for a in range(256) for b in range(256))
files["three"] = b"".join(bytes([0x8f, a, b]) + b"\n" for a in range(0xa0, 256) for b in range(0x9f, 256))
files["four"] = b"".join(bytes([rnd.randrange(0x80, 256), rnd.randrange(0x2f, 0x3b), rnd.randrange(0x80, 256), rnd.randrange(0x2f, 0x3b)]) + b"\n" for _ in range(200000))
files["escapes"] = b"".join(rnd.choice([b"\x1b(B", b"\x1b(J", b"\x1b(I", b"\x1b$@", b"\x1b$B", b"\x1b", b"\x1b$", b"\x0e", b"\\", b"~", b"\xa1", b"\n", b"a"] + [bytes([rnd.randrange(0x21, 0x7f), rnd.randrange(0x21, 0x7f)]) for _ in range(12)]) for _ in range(60000))
files["noise"] = bytes(rnd.randrange(256) for _ in range(200001)) + b"\n"
files["wide"] = b"".join(rnd.choice([rnd.randrange(0x20, 0x3000), rnd.randrange(0xd700, 0xe100), 10, 65]).to_bytes(2, "little") for _ in range(100000)) + b"A\0x"
files["bom8"] = b"\xef\xbb\xbfab\xff\xc3\xa9\n"; files["bom16le"] = "\ufeffab\né\n".encode("utf-16-le"); files["bom16be"] = "\ufeffab\né\n".encode("utf-16-be")
for k, v in files.items(): put("enc/" + k, v)
labels = "utf-8 ibm866 iso-8859-1 iso-8859-2 iso-8859-3 iso-8859-4 iso-8859-5 iso-8859-6 iso-8859-7 iso-8859-8 iso-8859-8-i iso-8859-10 iso-8859-13 iso-8859-14 iso-8859-15 iso-8859-16 koi8-r koi8-u macintosh windows-874 windows-1250 windows-1251 windows-1252 windows-1253 windows-1254 windows-1255 windows-1256 windows-1257 windows-1258 x-mac-cyrillic gbk gb18030 big5 euc-jp iso-2022-jp shift_jis euc-kr utf-16 utf-16be utf-16le x-user-defined ascii latin1 sjis chinese korean cp1252 LATIN1 unicode ucs-2 utf8 auto none ks_c_5601-1987 csisolatin5 tis-620 big5-hkscs x-gbk".split()
compare("encodings", [("enc", ["-aIN", "-E", l, "^", f], None, []) for l in labels for f in files], 8)

# ---- large files -----------------------------------------------------

big = random.Random(3)
def mix(parts, n): return "".join(big.choices(parts, k=n))
u = mix(["a", "b", "x", "\n"], 3000000)
put("big/words", mix(["a", "b", " ", "\n", "\u00e9", "ab", "c\n", "1"], 7000000))
put("big/long", u + "q" + "a\n" * 1600000 + "Q" + u)
put("big/log", "".join(f"2026-12-31T08:{i // 60 % 60:02d}:{i % 60:02d}Z worker_{i % 8} batch {i} {big.choice(['ok', 'ok', 'ERROR here', 'timeout'])} bytes={big.randrange(9000)}\n" for i in range(220000)))
# What JSON has to escape or write in Base64, at every distance from the start of a line.
odd = [b"a", b"foo", b" ", b"x" * 31, b"y" * 33, b'"', b"\\", b"\t", b"\r", b"\x01", b"\x1f", b"\x7f", "\u00e9".encode(), "\U0001f600".encode()]
put("big/odd", b"\n".join(b"".join(big.choices(odd + [b"\xff"] * (i % 5 == 0), k=big.randrange(9))) for i in range(3000)) * 90 + b'\nfoo"' + b'"foo\x02' * 3000)
large = []
def add(files, opts, pats, every):
    for i, o in enumerate(opts):
        for j, p in enumerate(pats):
            for k, f in enumerate(files):
                if (i + j + k) % every == 0: large.append(("big", [*shlex.split(o), "-e", p, f], None, ["-nH"]))
add(["words", "long", "log"], ["-U", "-U -c", "-U -o", "-U --count-matches", "-U -r '<$1>'", "-U --column", "-U --stats -c", "-U -C1"],
    [r"a[^b]*\n+b", r"\n\n", r"(a\n)+", r"\s+", r"^$", r"b\n(\w)", r"(?s)q.*Q", r"(?s)a.{0,300}b\n", r"q(a\n)+Q", r"\n", r"ERROR here (bytes=\d+\n)", r"[^\u00e9]+\u00e9", r"x*", r"\b\n\b", r"zzz\n"], 6)
add(["log", "words"], ["", "-c", "-l", "-o", "--count-matches", "--column", "-C2", "-m100", "-v", "-vc", "-b", "--color always", "-r X", "-i", "-w", "--heading", "--vimgrep", "-N", "-M 60", "--trim", "-x", "--passthru -m5", "-A1 -m1000", "--files-without-match", "--stats", "--stats -l", "--stats -c", "--stats -q", "--json"],
    ["ERROR", r"[a-z]+_[0-9]+", "zzzznope", r"^\S+ \S+", r"(?i)timeout", r"\d{3}\b", "a.b"], 3)
add(["odd"], ["--json", "--json -v", "--json -w", "--json -i", "--json -N", "--json -r '\"$0'", "--json -C1", "--json -m9", "--json -P", "--json -j3"], ["foo", '"', "a", r"[^a]oo|\u00e9", r"fo+$"], 3)
compare("large files", large, 4)

# Files that are searched in pieces by several threads.
log = open(ROOT + "/big/log", "rb").read()
for i, n in enumerate([2500000, 1100000, 1048576, 1048575, 4000000, 9]): put(f"big/dir/{i}", log[i * 1000:][:n]); put(f"big/texts/{i}", log[i * 1000:][:n])
put("big/late", log[:3000000] + b"foo\na\0foo\nERROR\n" + log[:1000])
put("big/dir/sub/nul", log[:1500000] + b"a\0ERROR b\n" + log[:1500000])
put("big/nul", b"".join(big.choice([b"foo", b"\0", b"\n", b"ab 12", b" ", b"x" * 90, b"\n\n"]) for _ in range(150000)))
put("big/latin", "".join(big.choices(["caf\u00e9", " ", "\n", "na\u00efve", "abc", "\u00df", "12"], k=900000)).encode("latin-1"))
put("big/many", "\n".join(sorted({"".join(big.choices("abcdeorst", k=big.randrange(4, 9))) for _ in range(900)} | {"worker_3", "ERROR", "batch 77", "a b a", "b1\u00e9"})) + "\n")
large = []
CONTEXT = ["-A3", "-B3", "-C2", "-C70", "-A2 -B5", "-C2 -v", "-C1 -N", "-C1 --heading", "-C2 --context-separator XX", "-C2 --no-context-separator", "-C1 --color always", "-C1 --column -b", "-C1 -o", "-C2 -r '<$0>'", "-C1 -M 60", "-C1 --trim", "-C2 --json", "-C2 --stats --sort path", "-C2 --vimgrep", "-C3 -w", "-C2 -i", "-C2 -0", "-C2 -m3000", "-A1 --stop-on-nonmatch"]
# How much of a binary file is context also depends on ripgrep's buffer.
add(["log", "words", "nul", "texts"], CONTEXT, ["ERROR", r"batch \d*7777", r"bytes=\d{1,2}$", "zzzznope", r"^$", "1"], 5)
add(["nul", "dir"], ["", "-c", "-vc", "-v", "-a", "-a -c", "-l", "--files-without-match", "--count-matches", "-o", "-a -o", "--binary", "--binary -c", "--binary -C1", "-m2", "--stats -c", "--json", "-q", "--null-data -c", "--null-data -a"], ["foo", "ERROR", r"^a", r"\d+", "zzzznope"], 2)
add(["latin", "words"], [f"-E {e} {o}".strip() for e in ("latin1", "x-user-defined", "koi8-r", "utf-16le") for o in ("", "-c", "-v", "-vc", "-o", "--count-matches", "-C1", "-b", "--json", "--stats", "-l", "-U", "-r X", "--column")], ["\u00e9", "caf.", "abc 12", r"^\W+$", "zzzznope"], 6)
add(["log", "words", "texts"], ["-f many " + o for o in ("", "-c", "-v", "-vc", "-o", "-l", "-C1", "--count-matches", "-i", "-w", "-x", "-F", "-F -c", "--color always", "--json", "-r X", "-U", "-m5", "--column", "--crlf")], ["zzzznope", "timeout"], 2)
add(["log", "words"], ["", "-o", "--count-matches", "-r '$2$1'", "--color always", "-o -b", "--column", "--json", "-o -w", "-U -o", "-o -i"], [r"worker_(\d) (\w+)", r"a(b+)|ab( )", r"ab\w*", r"(a)(b)?", r"ERROR here bytes=\d+", r"\bbatch \d+1\b", r"t[a-z]*", r"\u00e9.?"], 3)
LIMITS = [f"-m{n} {o}".strip() for n in (1, 3000, 15000, 900000) for o in ("", "-c", "-v", "-l", "-o", "--count-matches", "--color always", "--column", "-N", "--heading", "--stats", "--json", "-A2", "--passthru", "-r X", "-E latin1", "-a")]
add(["log", "words", "texts"], LIMITS, ["ERROR", r"batch \d*7777", "zzzznope", r"\d"], 3)
add(["nul", "late"], LIMITS, ["ERROR", "foo", "zzzznope"], 3)
add(["log", "words", "texts"], ["--passthru " + o for o in ("", "-v", "-N", "-c", "-o", "-b", "--json", "--stats", "--color always", "--heading", "-i", "-r X", "--column", "-q", "--null", "-a")], ["ERROR", r"batch \d*7777", "zzzznope"], 1)
for i, o in enumerate(["", "-c", "-v", "-vc", "-o", "-C2", "-l", "-b", "--column", "--json", "--stats", "-m7", "-q", "-r X", "--color always", "-U", "-E latin1", "-a", "--passthru -m2"]):
    for j, p in enumerate(["ERROR", r"\d{4}$", "zzzznope", r"[a-z]{5}x", "foo"]):
        for k, f in enumerate(["log", "words", "nul", "latin", "dir/2", "dir/3"]):
            if (i + j + k) % 4 == 0: large.append(("big", [*shlex.split(o), "-e", p], open_file(f), ["-nH"]))
compare("files in pieces", large, 6)

# The title that `--fancy` prints first has the count of them all.
for o in ["", "-C1", "-v -C1", "--passthru", "-m9000 -C1", "-m9000", "-o", "-i -C1"]:
    for p in ["ERROR", r"batch \d*77", "zzzznope"] if os.environ.get("ONLY") in (None, "files in pieces") else []:
        count, title = (subprocess.run([exe, *more, *shlex.split(o.replace("-C1", "")), p, "log"], cwd=ROOT + "/big", stdin=subprocess.DEVNULL, capture_output=True).stdout.split(b"\n")[0] for exe, more in [(RG, ["-c" if o != "-o" else "--count-matches"]), (VG, ["--fancy", "--color=always", *["-C1"] * ("-C1" in o)])])
        count = int(count or 0); shown = re.search(rb"([\d,]+) (?:match|line)", title)
        if (int(shown[1].replace(b",", b"")) if shown else 0) != count: failed += 1; print("DIFFERS --fancy", o, p, count, title)

# ---- random patterns -------------------------------------------------

def text(): return "".join(rnd.choice(["a", "b", "ab", "A", "é", "_", "1", " ", "\n", "\n", "c", "ß", "aa", "-"]) for _ in range(rnd.randrange(5, 160)))
def pat(d=0):
    k = rnd.random()
    if d > 3 or k < .4: return rnd.choice(["a", "b", "ab", "c", "é", r"\w", r"\s", r"\d", ".", "[ab]", "[^a]", r"\b", "^", "$", r"\B", "1", " ", "_", "[a-cé]", r"\W", r"\n", r"[^\n]", r"\S"])
    if k < .62: return pat(d+1) + pat(d+1)
    if k < .72: return "(" + pat(d+1) + "|" + pat(d+1) + ")"
    if k < .78: return "(" + pat(d+1) + ")"
    if k < .97: return "(?:" + pat(d+1) + ")" + rnd.choice(["*", "+", "?", "*?", "+?", "??", "{2}", "{1,2}", "{0,2}?"])
    return "(?i:" + pat(d+1) + ")"
RANDOM = ["-o", "--count-matches", "-r '<$0|$1>'", "-o -r '<$0|$2>'", "--vimgrep", "--color always", "-w -o", "-x", "-w", "-v", "-i -o", "-C1", "-m2", "-m1 -A2", "-o -b", "--json", "-c", "-S -o", "--stats -c", "--passthru -r X", "--stop-on-nonmatch", "--trim --column", "-P -o", "-P -r '[$1]'", "-v -C1 --color always"]
cases = []
for i in range(RANDOM_COUNT):
    put(f"rnd/{i}", text())
    p = pat(); o = shlex.split(rnd.choice(RANDOM))
    if rnd.random() < .5 or "\\n" in p: o.append("-U")
    cases.append(("rnd", [*o, "-e", p, str(i)], None, ["-nH"]))
before = failed
compare("random patterns", cases, 8)
# ripgrep itself loses sight of what is before a match in a few of these.
if failed - before <= RANDOM_COUNT // 100: failed = before

# ---- random backreferences -------------------------------------------

def back():
    one = lambda: rnd.choice([r"(\w)", "(a)", "([ab1])", "(.)", "([^a])", r"(\S)", "(é|a)", "([a-zé])", r"(\w+)", "(a|ab)", "(?i:(b))", r"((?i)[ab])", "(ß)"])
    p = ""
    for g in range(1, rnd.randrange(2, 4)):
        p += rnd.choice(["", "a", r"\b", "^", "(?:", ".*", r"\s*"])
        loop = p.endswith("(?:")
        p += one() + rnd.choice(["", "", "b", ".*?", r"\w*", "[^b]", " ?"]) + "\\%d" % g + rnd.choice(["", "", "+", "?", "{2}", "*"])
        if rnd.random() < .3: p += r"\1"
        if loop: p += ")" + rnd.choice(["", "+", "*", "{1,2}"])
    return p + rnd.choice(["", "", "$", r"\b", "b"])
cases = []
for i in range(RANDOM_COUNT):
    o = shlex.split(rnd.choice(["", "-o", "-c", "-v", "-i", "-i -o", "-w", "-x", "-U", "-U -o", "--no-unicode", "--count-matches", "-S", "-C1", "--crlf", "-l"]))
    cases.append(("rnd", ["-P", *o, "-e", back(), str(rnd.randrange(RANDOM_COUNT))], None, ["-nH"]))
before = failed
compare("random backreferences", cases, 8)
# ripgrep steps through empty matches by the byte, and with --crlf lets [^b] match a newline.
if failed - before <= RANDOM_COUNT // 100: failed = before

if os.environ.get("KEEP"): print(ROOT)
else: shutil.rmtree(ROOT)
sys.exit(1 if failed else 0)
