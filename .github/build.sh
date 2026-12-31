#!/bin/sh
# Build one release archive, OUTDIR/vg-VERSION-PLATFORM.tar.gz (.zip in Git Bash
# on Windows), for the system this runs on. The source folder is not changed.
#   .github/build.sh 0.1.0-rc.1 macos-arm64 dist
set -eu
[ $# -eq 3 ] || { echo "usage: .github/build.sh VERSION PLATFORM OUTDIR" >&2; exit 2; }
version=$1
name=vg-$1-$2
case "$(uname)" in MINGW* | MSYS*) windows=1 exe=vg.exe ;; *) windows=0 exe=vg ;; esac
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$3"
out=$(cd "$3" && pwd)
echo "$version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+(-(dev|rc)\.[0-9]+)?$' || { echo "bad version: $version" >&2; exit 2; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/src" "$work/$name"
cp "$root"/*.blood "$root/package.lock" "$work/src/"
sed "s/^const VERSION: str = .*/const VERSION: str = \"$version\"/" "$root/main.blood" > "$work/src/main.blood"
cp "$root/README.md" "$work/$name/"

# These two only matter on Linux: without them the program can need a newer
# glibc than it has to.
cd "$work/src"
BLOOD_DIRECT_LD=0 BLOOD_NO_RELR=1 blood build veingrep.main -o "$work/$name/$exe" --opt=3 --lto=full

[ "$("$work/$name/$exe" --version)" = "vg $version" ] || { echo "the program does not report version $version" >&2; exit 1; }
if [ "$(uname)" = Linux ]; then
    needs=$(objdump -T "$work/$name/vg" | grep -o 'GLIBC_[0-9.]*' | sort -Vu | tail -n 1)
    echo "needs $needs"
    [ "$(printf '%s\nGLIBC_2.35\n' "$needs" | sort -V | tail -n 1)" = GLIBC_2.35 ] || { echo "that is newer than Ubuntu 22.04 has" >&2; exit 1; }
fi
if [ $windows = 1 ]; then
    cd "$work" && 7z a -bso0 "$out/$name.zip" "$name"
else
    tar -czf "$out/$name.tar.gz" -C "$work" "$name"
fi
ls "$out/$name".*
