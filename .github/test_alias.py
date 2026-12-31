#!/usr/bin/env python3
"""Try what install.sh offers to add to the startup file, in each shell this
system has. VG_VERSION and VG_BASE_URL say what to install."""
import os, pty, select, shutil, subprocess, sys, tempfile, time

MAC = sys.platform == "darwin"
FILES = {"bash": ".bash_profile" if MAC else ".bashrc", "zsh": ".zshrc", "fish": ".config/fish/conf.d/vg.fish"}
GREP, LOOK = "[y/N] ", "[f/i/N] "
ICON = "\uf043"  # what --icons shows for .blood files
failed = 0

def check(name, got, want=True):
    global failed
    if got != want: failed += 1
    print("ok  " if got == want else "FAIL", name, "" if got == want else f"{got!r} is not {want!r}")

def on_terminal(command, env, cwd, answers={}):
    """Run a command on a terminal and type the answer to each question that shows up."""
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(cwd)
        os.execvpe(command[0], command, env)
    seen, waiting, end = b"", dict(answers), time.time() + 60
    while True:
        if not select.select([fd], [], [], max(0, end - time.time()))[0]:
            os.kill(pid, 9)
            seen += b"\n(stopped after a minute)"
            break
        try: data = os.read(fd, 1000)
        except OSError: break  # how Linux says that the terminal is closed
        if not data: break
        seen += data
        for question in [q for q in waiting if q.encode() in seen]: os.write(fd, waiting.pop(question).encode())
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), seen.decode(errors="replace")

for name in FILES:
    shell = shutil.which(name)
    if not shell: print("--", name, "is not here"); continue
    print("==", name)
    home = tempfile.mkdtemp()
    env = {k: v for k, v in os.environ.items() if k not in ("ZDOTDIR", "XDG_CONFIG_HOME", "VG_ALIAS_GREP", "VG_ALIAS_VG")} | {"HOME": home, "SHELL": shell, "TERM": "dumb"}
    # Else zsh stops to ask about the rights of folders on GitHub's Linux systems.
    env["skip_global_compinit"] = "1"
    file = os.path.join(home, FILES[name])
    real = os.path.join(home, "dotfiles")
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(real, "w") as f: f.write("# mine")  # with no line end
    os.symlink(real, file)
    code = os.path.join(home, "code")
    os.mkdir(code)
    with open(os.path.join(code, "main.blood"), "w") as f: f.write("word\n")
    lines = lambda: open(file).read().splitlines()
    new = ["-l", "-i"] if MAC else ["-i"]
    vg = "vg " + env["VG_VERSION"]
    def run(command, *options):
        p = subprocess.run([shell, *options, "-c", command], env=env, cwd=code, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
        return p.stdout.strip()
    def install(grep=None, look=None, **more):
        """Install the way `curl | sh` does. Without answers, there is no terminal to ask on."""
        script = ["sh", "-c", "cat install.sh | sh"]
        if grep is None:
            p = subprocess.run(script, env=env | more, stdin=subprocess.DEVNULL, capture_output=True, text=True, start_new_session=True, timeout=60)
            status, out = p.returncode, p.stdout + p.stderr
        else: status, out = on_terminal(script, env | more, ".", {GREP: grep, LOOK: look})
        return status, GREP in out, LOOK in out, len(lines())

    check("nobody to ask: installs, asks nothing", install(), (0, False, False, 1))
    check("Enter means no", install("\n", "\n"), (0, True, True, 1))
    check("yes to grep adds a line", install("y\n", "\n"), (0, True, True, 2))
    check("icons adds a line, and grep is not asked again", install("y\n", "i\n"), (0, False, True, 3))
    check("the next install does not ask", install("y\n", "i\n"), (0, False, False, 3))
    check("nor does it add the same again", install(VG_ALIAS_GREP="yes", VG_ALIAS_VG="icons"), (0, False, False, 3))
    check("own line is kept", lines()[0], "# mine")
    check("a linked file stays a link", os.path.islink(file))

    check("grep is vg in a new terminal", run("grep --version", *new), vg)
    check("command grep is not", vg not in run("command grep --version", *new))
    check("nor is grep in a script", vg not in run("grep --version"))
    status, out = on_terminal([shell, *new, "-c", "vg word"], env, code)
    check("vg shows icons on a terminal", ICON + " main.blood" in out or out)
    status, out = on_terminal([shell, *new, "-c", "vg -l word | cat"], env, code)
    check("but not in a pipe", ("main.blood" in out and ICON not in out) or out)
    check("options get through", run("vg -c -e 'w.r[d]' -- main.blood", *new), "main.blood:1")
    check("grep has no icons", run("grep --color=always -l word", *new) == run(os.path.join(home, ".local/bin/vg") + " --color=always -l word", *new) != run("vg --color=always -l word", *new))

    check("fancy instead of icons", install(VG_ALIAS_VG="fancy"), (0, False, False, 4))
    status, out = on_terminal([shell, *new, "-c", "vg word"], env, code)
    check("the last choice counts", ("main.blood  1 match" in out and ICON not in out) or out)
    os.remove(os.path.join(home, ".local/bin/vg"))
    check("without vg, grep is the real one", run("echo word | grep -c word", *new), "1")
    shutil.rmtree(home)
sys.exit(1 if failed else 0)
