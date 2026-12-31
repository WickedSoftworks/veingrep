#!/bin/sh
# Build veingrep with the patched standard library.
#   patches/build.sh BLOOD_CHECKOUT OUTPUT
# The checkout (a clone of Blood that has the v0.0.28 tag) is only read:
# the work happens in a temporary copy.
set -eu
[ $# -eq 2 ] || { echo "usage: patches/build.sh BLOOD_CHECKOUT OUTPUT" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
out=$(cd "$(dirname "$2")" && pwd)/$(basename "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$1" archive v0.0.28 | tar -x -C "$work"
mkdir "$work/apps/veingrep"
cp "$here"/../*.blood "$work/apps/veingrep/"
# Inside Blood's own repository, `regex` is a neighbour and needs no lock.
sed 's/, source: \.Blood//' "$here/../package.blood" > "$work/apps/veingrep/package.blood"
cd "$work"
for name in 0002-std-fs-read-into-spare-room 0003-std-fs-list-end-flag; do
    patch -s -p1 < "$here/$name.patch"
done
blood build veingrep.main -o "$out" --opt=3 --lto=full
