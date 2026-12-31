#!/bin/sh
# Install vg on macOS or Linux:
#   curl -fsSL https://raw.githubusercontent.com/WickedSoftworks/veingrep/main/install.sh | sh
# Optional settings, as environment variables:
#   VG_VERSION      version to install, such as 0.1.0 (default: the newest full
#                   release, or the newest prerelease if there is none)
#   VG_INSTALL_DIR  folder to put vg in (default: ~/.local/bin)
#   VG_BASE_URL     where to download from; only for testing this script
set -eu

repo=WickedSoftworks/veingrep

die() { echo "install.sh: $*" >&2; exit 1; }

sha256() {
    if command -v sha256sum > /dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d ' ' -f 1
}

# Everything is in a function, so a download that is cut off runs nothing.
main() {
    command -v curl > /dev/null || die "curl is needed"
    needs=
    case "$(uname -s) $(uname -m)" in
        "Darwin arm64") platform=macos-arm64 ;;
        "Darwin x86_64")
            platform=macos-x86_64
            # Apple silicon says this too when the terminal runs under Rosetta.
            if [ "$(sysctl -n hw.optional.arm64 2> /dev/null)" = 1 ]; then platform=macos-arm64; fi ;;
        "Linux x86_64")
            grep -qw avx2 /proc/cpuinfo || die "this processor is too old: vg needs AVX2"
            platform=linux-x86_64 ;;
        "Linux aarch64") platform=linux-arm64 ;;
        *) die "there is no build for $(uname -s) $(uname -m)" ;;
    esac
    case "$platform $(getconf GNU_LIBC_VERSION 2> /dev/null)" in
        macos-*) needs=" (it needs macOS 15 or newer)" ;;
        *" glibc 2.3"[4-9] | *" glibc 2."[4-9][0-9]) ;;
        # This build brings its own C library, for Alpine and for older systems.
        *) platform=$platform-musl ;;
    esac

    version=${VG_VERSION:-}
    version=${version#v}
    if [ -z "$version" ]; then
        # This address leads to the newest full release, if there is one.
        latest=$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/$repo/releases/latest") || die "cannot reach GitHub"
        case $latest in
            */tag/v*) version=${latest##*/tag/v} ;;
            *) version=$(curl -fsSL "https://api.github.com/repos/$repo/releases?per_page=1" | sed -n 's/.*"tag_name": *"v\([^"]*\)".*/\1/p') ;;
        esac
    fi
    case $version in
        '' | *[!0-9A-Za-z.-]*) die "cannot tell which version to install; set VG_VERSION" ;;
    esac

    name=vg-$version-$platform
    url=${VG_BASE_URL:-https://github.com/$repo/releases/download/v$version}
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    echo "Downloading vg $version for $platform"
    curl -fsSL -o "$work/$name.tar.gz" "$url/$name.tar.gz" || die "cannot download $url/$name.tar.gz"
    curl -fsSL -o "$work/sums" "$url/SHA256SUMS.txt" || die "cannot download $url/SHA256SUMS.txt"
    want=$(awk -v file="$name.tar.gz" '$2 == file { print $1 }' "$work/sums")
    [ -n "$want" ] && [ "$(sha256 "$work/$name.tar.gz")" = "$want" ] || die "the download does not match its checksum; nothing was installed"
    tar -xzf "$work/$name.tar.gz" -C "$work"
    "$work/$name/vg" --version > /dev/null 2>&1 || die "vg does not run on this system$needs; nothing was installed"

    dir=${VG_INSTALL_DIR:-$HOME/.local/bin}
    mkdir -p "$dir"
    # Copy, then rename, so a vg that is running is never half overwritten.
    cp "$work/$name/vg" "$dir/.vg.new"
    mv -f "$dir/.vg.new" "$dir/vg"
    echo "Installed $("$dir/vg" --version) to $dir/vg"
    case ":$PATH:" in
        *":$dir:"*) ;;
        *) echo "To run it as 'vg', add this line to your shell's startup file:"
           echo "  export PATH=\"$dir:\$PATH\"" ;;
    esac
}

main
