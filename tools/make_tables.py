"""Write type_list.blood and encoding_tables.blood.

    python3 tools/make_tables.py RG

Both come from ripgrep: its list of file types, and what its decoder makes
of every byte sequence of the older encodings (the tables of
https://encoding.spec.whatwg.org).
"""
import os, subprocess, sys, tempfile, unicodedata

RG = sys.argv[1]
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BAD = "\ufffd"
HEAD = [
    "// Copyright (c) 2026 Dylan aka mostwise. See LICENSE, and NOTICE for the",
    "// credit that copies must keep. SPDX-License-Identifier: AGPL-3.0-or-later",
    "namespace veingrep", "",
]


def rg(*args):
    return subprocess.run([RG, "--no-config", *args], stdout=subprocess.PIPE, check=True).stdout


def decode(encoding, sequences):
    """What each byte sequence becomes. Each is followed by a newline."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b"".join(s + b"\n" for s in sequences))
    out = rg("-a", "-N", "-I", "-E", encoding, "", f.name).decode().split("\n")[:-1]
    os.unlink(f.name)
    assert len(out) == len(sequences), (encoding, len(out), len(sequences))
    return out


def one(s):
    return s if len(s) == 1 else BAD


def text(s):
    assert not set(s) & set('"\\$\n'), s
    # Keep what nobody could see in an editor out of the source.
    return '"' + "".join("\\u{%X}" % ord(c) if unicodedata.category(c)[0] in "CZ" else c for c in s) + '"'


def rows(name, doc, encoding, leads, trails, prefix=b""):
    out = [f"/// {doc}", f"pub const {name}: [str; {len(leads)}] = ["]
    chars = decode(encoding, [prefix + bytes([a, b]) for a in leads for b in trails])
    for i in range(len(leads)):
        out.append("    " + text("".join(map(one, chars[i * len(trails):(i + 1) * len(trails)]))) + ",")
    return out + ["]", ""]


SINGLE = ("ibm866 iso-8859-2 iso-8859-3 iso-8859-4 iso-8859-5 iso-8859-6 iso-8859-7 iso-8859-8 iso-8859-10 iso-8859-13 "
          "iso-8859-14 iso-8859-15 iso-8859-16 koi8-r koi8-u macintosh windows-874 windows-1250 windows-1251 windows-1252 "
          "windows-1253 windows-1254 windows-1255 windows-1256 windows-1257 windows-1258 x-mac-cyrillic").split()

out = [*HEAD,
       "// Made by tools/make_tables.py. The characters of older encodings, in the",
       "// order of their bytes; U+FFFD where a sequence means nothing.", "",
       "/// The characters of the bytes 0x80 to 0xFF.",
       f"pub const SINGLE_BYTE: [(str, str); {len(SINGLE)}] = ["]
for e in SINGLE:
    out.append(f"    (\"{e}\", {text(''.join(map(one, decode(e, [bytes([b]) for b in range(128, 256)]))))}),")
out += ["]", ""]
high = range(0xA1, 0xFF)
out += rows("JIS0208", "EUC-JP and ISO-2022-JP: lead bytes 0xA1 to 0xFE, second bytes 0xA1 to 0xFE.", "euc-jp", high, high)
out += rows("JIS0212", "EUC-JP after 0x8F, the same bytes.", "euc-jp", high, high, b"\x8f")
out += rows("SHIFT_JIS", "Lead bytes 0x81 to 0x9F and 0xE0 to 0xFC, second bytes 0x40 to 0x7E and 0x80 to 0xFC.", "shift_jis",
            [*range(0x81, 0xA0), *range(0xE0, 0xFD)], [*range(0x40, 0x7F), *range(0x80, 0xFD)])
out += rows("GB18030", "Lead bytes 0x81 to 0xFE, second bytes 0x40 to 0x7E and 0x80 to 0xFE.", "gb18030",
            range(0x81, 0xFF), [*range(0x40, 0x7F), *range(0x80, 0xFF)])
out += rows("EUC_KR", "Lead bytes 0x81 to 0xFE, second bytes 0x41 to 0xFE.", "euc-kr", range(0x81, 0xFF), range(0x41, 0xFF))
out += rows("BIG5", "Lead bytes 0x81 to 0xFE, second bytes 0x40 to 0x7E and 0xA1 to 0xFE.", "big5",
            range(0x81, 0xFF), [*range(0x40, 0x7F), *range(0xA1, 0xFF)])

# Four-byte GB18030 for the characters below 0x10000: where each unbroken
# run of characters starts.
def four(n):
    return bytes([0x81 + n // 12600, 0x30 + n // 1260 % 10, 0x81 + n // 10 % 126, 0x30 + n % 10])

chars = decode("gb18030", [four(n) for n in range(39420)])
runs = []
for n, s in enumerate(chars):
    c = 0 if one(s) == BAD and n != 39417 else ord(s)
    if not runs or (c != runs[-1][1] + n - runs[-1][0] if c else runs[-1][1] != 0):
        runs.append((n, c))
out += ["/// Four-byte GB18030: the number of the first sequence of each run and its",
        "/// character, or 0 for a run without any.",
        f"pub const GB18030_RUNS: [(u32, u32); {len(runs)}] = ["]
for i in range(0, len(runs), 8):
    out.append("    " + " ".join(f"({n}, {c})," for n, c in runs[i:i + 8]))
out += ["]", ""]
open(os.path.join(HERE, "encoding_tables.blood"), "w").write("\n".join(out))

types = rg("--type-list").decode().strip().split("\n")
open(os.path.join(HERE, "type_list.blood"), "w").write("\n".join(
    [*HEAD, "// Made by tools/make_tables.py from `rg --type-list`.", "",
     "/// File types and the names they stand for.",
     f"pub const TYPES: [(str, str); {len(types)}] = ["]
    + ['    ("%s", "%s"),' % tuple(p.replace("\\", "\\\\").replace("$", "$$") for p in t.split(": ", 1)) for t in types] + ["]", ""]))
