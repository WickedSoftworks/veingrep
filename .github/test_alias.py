#!/usr/bin/env python3
"""Try the `grep` alias that install.sh offers, in each shell this system has.
VG_VERSION and VG_BASE_URL say what to install."""
import os, pty, shutil, subprocess, sys, tempfile

MAC = sys.platform == "darwin"
FILES = {"bash": ".bash_profile" if MAC else ".bashrc", "zsh": ".zshrc", "fish": ".config/fish/conf.d/vg.fish"}
failed = 0

def check(name, got, want=True):
    global failed
    if got != want: failed += 1
    print("ok  " if got == want else "FAIL", name, "" if got == want else f"{got!r} is not {want!r}")

def install(env, answer=None):
    """Run install.sh the way `curl | sh` does. The answer is typed on a terminal; None means there is none."""
    script = ["sh", "-c", "cat install.sh | sh"]
    if answer is None:
        p = subprocess.run(script, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, start_new_session=True, timeout=60)
        return p.returncode, p.stdout + p.stderr
    pid, fd = pty.fork()
    if pid == 0: os.execvpe("sh", script, env)
    seen = b""
    while True:
        try: data = os.read(fd, 1000)
        except OSError: break  # how Linux says that the terminal is closed
        if not data: break
        if b"[y/N]" in seen + data and b"[y/N]" not in seen: os.write(fd, answer.encode())
        seen += data
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), seen.decode()

for name in FILES:
    shell = shutil.which(name)
    if not shell: print("--", name, "is not here"); continue
    print("==", name)
    home = tempfile.mkdtemp()
    env = {k: v for k, v in os.environ.items() if k not in ("ZDOTDIR", "XDG_CONFIG_HOME", "VG_ALIAS_GREP")} | {"HOME": home, "SHELL": shell, "TERM": "dumb"}
    file = os.path.join(home, FILES[name])
    real = os.path.join(home, "dotfiles")
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(real, "w") as f: f.write("# mine")  # with no line end
    os.symlink(real, file)
    lines = lambda: open(file).read().split("\n")
    def run(command, *options):
        p = subprocess.run([shell, *options, "-c", command], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
        return p.stdout.strip()
    new = ["-l", "-i"] if MAC else ["-i"]
    vg = "vg " + env["VG_VERSION"]

    code, out = install(env)
    check("nobody to ask: installs, asks nothing", (code, "[y/N]" in out, lines()), (0, False, ["# mine"]))
    code, out = install(env, "\n")
    check("Enter means no", (code, "[y/N]" in out, lines()), (0, True, ["# mine"]))
    code, out = install(env, "y\n")
    check("yes adds one line", (code, lines()[0], len(lines())), (0, "# mine", 3))
    code, out = install(env, "y\n")
    check("the next install does not ask", (code, "[y/N]" in out, len(lines())), (0, False, 3))
    check("a linked file stays a link", os.path.islink(file))
    check("grep is vg in a new terminal", run("grep --version", *new), vg)
    check("command grep is not", vg not in run("command grep --version", *new))
    check("nor is grep in a script", vg not in run("grep --version"))
    os.remove(os.path.join(home, ".local/bin/vg"))
    check("without vg, grep is the real one", run("echo word | grep -c word", *new), "1")
    shutil.rmtree(home)
sys.exit(1 if failed else 0)
