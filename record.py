#!/usr/bin/env python3
"""Write src/recorded.js and src/source.txt, the data the site is built from.

    python3 record.py PATH_TO_VG PATH_TO_ITS_SOURCE

recorded.js holds what vg really printed for every command shown on the page.
source.txt is vg's own source with runs of white space made into one space; the
background is drawn from it.
"""
import codecs, gzip, itertools, json, os, re, subprocess, sys, tempfile

VG, CODE = map(os.path.abspath, sys.argv[1:])
SITE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SITE, "src")
SOURCE = ["search.blood", "regex.blood", "walk.blood", "run.blood"]

FILES = {
    "src/pump.py": """# Moves blood. Do not refactor.
RATE = 72

def beat(rate=RATE):
    # TODO: skip fewer beats
    return 60 / rate

def flow(litres):
    if litres < 4:
        raise LowFlow("check for leaks")
    return litres * RATE
""",
    "src/valve.rs": """pub struct Valve { open: bool }

impl Valve {
    pub fn open(&mut self) { self.open = true }
    pub fn close(&mut self) { self.open = false }
    // TODO: stop the murmur
    pub fn leaks(&self) -> bool { self.open }
}
""",
    "tests/test_pump.py": """from src.pump import beat, flow

def test_beat():
    assert beat(60) == 1

def test_flow():
    assert flow(5) == 360
""",
    "docs/notes.md": """# Notes
The heart has four valves. One of them has a TODO.
Average flow: 5 litres a minute.
""",
    ".env": "RATE=72\n",
    ".github/ci.yml": "name: check\n# TODO: run on push\n",
    "build/out.log": "beat 1 ok\nbeat 2 ok\n",
    ".gitignore": "build/\n.env\n",
}

PATTERNS = [
    ("Plain text", ["TODO"]),
    ("Ignore case", ["-i", "flow|valves?"]),
    ("Whole words", ["-w", "open"]),
    ("No regex", ["-F", "flow(5)"]),
    ("Across lines", ["-U", r"def beat.*\n.*TODO"]),
    ("Lookbehind", ["-P", r"(?<=pub fn )\w+"]),
    ("Replace", ["-r", "RATE = 60", r"RATE = \d+"]),
    ("Inside gzip", ["-z", "murmur"]),
    ("UTF-16 files", ["pulse"]),
]
OUTPUTS = [
    ("On a terminal", []),
    ("With context", ["-C1"]),
    ("Counts", ["-c"]),
    ("Just the files", ["-l"]),
    ("Only the match", ["-o"]),
    ("For editors", ["--vimgrep"]),
    ("For scripts", ["--json"]),
    ("With totals", ["--stats"]),
]
LOOKS = [
    ("Fancy", ["--fancy", "TODO"]),
    ("With context", ["--fancy", "-C1", "TODO"]),
    ("Tree", ["--tree", "TODO"]),
    ("Tree of files", ["--tree", "--files"]),
]
FILTERS = ["-t py", "-g '!tests'", "--hidden", "--no-ignore"]
FILTER_ARGS = [["-t", "py"], ["-g", "!tests"], ["--hidden"], ["--no-ignore"]]


def quote(arg):
    return arg if re.fullmatch(r"[\w./=-]+", arg) else f"'{arg}'"


def shown(args):
    return " ".join(["vg", *map(quote, args)])


def run(folder, args):
    done = subprocess.run([VG, *args], cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
    if done.returncode != 0:
        sys.exit(f"{shown(args)}: exit code {done.returncode}: {done.stderr.decode()}")
    return done.stdout.decode()


def parts(text):
    """Colour codes to [class, text] pairs: p = path, l = line number, m = match.
    With --fancy also d = dim, and y (yellow) and g (green) for kinds of files."""
    out, kind = [], ""
    for code, plain in re.findall(r"\x1b\[([\d;]*)m|([^\x1b]+)", text):
        if plain:
            if out and out[-1][0] == kind:
                out[-1][1] += plain
            else:
                out.append([kind, plain])
        else:
            kind = {"35": "p", "32": "l", "31": "m", "1": kind, "34": "p", "1;34": "p", "2": "d", "1;33": "y", "1;32": "g"}.get(code, "")
    return out


with tempfile.TemporaryDirectory() as top:
    # The .git folder is one level up, so that --hidden does not list its files.
    subprocess.run(["git", "init", "-q", top], check=True)
    heart = os.path.join(top, "heart")
    for path, text in FILES.items():
        path = os.path.join(heart, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    every = run(heart, ["--files", "--sort", "path", "--hidden", "--no-ignore"]).split()
    kept = {}
    for on in itertools.product([0, 1], repeat=len(FILTERS)):
        args = [a for flag, use in zip(FILTER_ARGS, on) if use for a in flag]
        kept["".join(map(str, on))] = [every.index(f) for f in run(heart, ["--files", "--sort", "path", *args]).split()]

    outputs = []
    for name, args in OUTPUTS:
        look = [] if "--json" in args else ["--color", "always"] if "--vimgrep" in args else ["-p"]
        outputs.append([name, shown([*args, "TODO"]), parts(run(heart, [*look, "--sort", "path", *args, "TODO"]))])

    looks = [[name, shown(args), parts(run(heart, ["--color", "always", "--sort", "path", *args]))] for name, args in LOOKS]

    with gzip.open(os.path.join(heart, "docs/visit.txt.gz"), "wt") as f:
        f.write("Heard a murmur on Tuesday.\nGone by Friday.\n")
    with open(os.path.join(heart, "docs/chart.txt"), "wb") as f:
        f.write(codecs.BOM_UTF16_LE + "resting pulse: 62\nafter stairs: 118\n".encode("utf-16-le"))
    patterns = [[name, shown(args), parts(run(heart, ["-p", "--sort", "path", *args]))] for name, args in PATTERNS]

with open(os.path.join(OUT, "recorded.js"), "w") as f:
    f.write("// Written by record.py.\n")
    for name, value in dict(patterns=patterns, outputs=outputs, looks=looks, filters=FILTERS, files=every, kept=kept).items():
        f.write(f"export const {name} = {json.dumps(value, ensure_ascii=False)};\n")

with open(os.path.join(OUT, "source.txt"), "w") as f:
    text = " ".join(open(os.path.join(CODE, name)).read() for name in SOURCE)
    f.write(re.sub(r"[^\x21-\x7e]+", " ", text).strip())
