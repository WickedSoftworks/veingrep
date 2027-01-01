#!/bin/sh
# Build one release archive, OUTDIR/vg-VERSION-PLATFORM.tar.gz (.zip in Git Bash
# on Windows). The source folder is not changed. Each system can build for itself,
# and also: macOS for macos-x86_64, Linux for its own processor's -musl, and
# Windows for windows-arm64.
#   .github/build.sh 0.1.0-rc.1 macos-arm64 dist
set -eu
[ $# -eq 3 ] || { echo "usage: .github/build.sh VERSION PLATFORM OUTDIR" >&2; exit 2; }
version=$1
name=vg-$1-$2
case "$(uname)" in MINGW* | MSYS*) windows=1 exe=vg.exe ;; *) windows=0 exe=vg ;; esac
# Blood's name for a platform other than this one, and whether its program runs here.
target= runs=1
case $2 in
    macos-x86_64) target=macos-x64 runs=0 ;;
    windows-arm64) target=windows-arm64 runs=0 ;;
    linux-x86_64-musl) target=x86_64-unknown-linux-musl ;;
    linux-arm64-musl) target=aarch64-unknown-linux-musl ;;
esac
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$3"
out=$(cd "$3" && pwd)
echo "$version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+(-(dev|rc)\.[0-9]+)?$' || { echo "bad version: $version" >&2; exit 2; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/src" "$work/$name"
cp "$root"/*.blood "$root/package.lock" "$work/src/"
sed "s/^const VERSION: str = .*/const VERSION: str = \"$version\"/" "$root/main.blood" > "$work/src/main.blood"
cp "$root/README.md" "$root/LICENSE" "$root/NOTICE" "$work/$name/"

# These two only matter on Linux: without them the program can need a newer
# glibc than it has to.
cd "$work/src"
BLOOD_DIRECT_LD=0 BLOOD_NO_RELR=1 blood build veingrep.main ${target:+--target "$target"} -o "$work/$name/$exe" --opt=3 --lto=full

[ $runs = 0 ] || [ "$("$work/$name/$exe" --version)" = "vg $version" ] || { echo "the program does not report version $version" >&2; exit 1; }
case $2 in
    linux-*-musl)
        if objdump -p "$work/$name/vg" | grep NEEDED; then echo "the program should not need any library" >&2; exit 1; fi ;;
    linux-*)
        needs=$(objdump -T "$work/$name/vg" | grep -o 'GLIBC_[0-9.]*' | sort -Vu | tail -n 1)
        echo "needs $needs"
        [ "$(printf '%s\nGLIBC_2.34\n' "$needs" | sort -V | tail -n 1)" = GLIBC_2.34 ] || { echo "install.sh gives this build to systems with glibc 2.34" >&2; exit 1; } ;;
esac
if [ $windows = 1 ]; then
    cd "$work" && 7z a -bso0 "$out/$name.zip" "$name"
else
    tar -czf "$out/$name.tar.gz" -C "$work" "$name"
fi
ls "$out/$name".*
