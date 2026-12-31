#!/bin/sh
# Install vg on macOS or Linux:
#   curl -fsSL https://raw.githubusercontent.com/WickedSoftworks/veingrep/main/install.sh | sh
# Optional settings, as environment variables:
#   VG_VERSION      version to install, such as 0.1.0 (default: the newest full
#                   release, or the newest prerelease if there is none)
#   VG_INSTALL_DIR  folder to put vg in (default: ~/.local/bin)
#   VG_ALIAS_GREP   yes or no: whether `grep` should run vg in new terminals
#                   (default: ask, or no if there is nobody to ask)
#   VG_BASE_URL     where to download from; only for testing this script
set -eu

repo=WickedSoftworks/veingrep

die() { echo "install.sh: $*" >&2; exit 1; }

sha256() {
    if command -v sha256sum > /dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d ' ' -f 1
}

# Offer `grep` as another name for the vg at $1, in the shell's startup file.
offer_alias() {
    [ "${VG_ALIAS_GREP:-}" != no ] || return 0
    # The alias turns itself off if vg is deleted.
    line="if [ -x \"$1\" ]; then alias grep='\"$1\"'; fi # from vg's install.sh"
    case ${SHELL:-} in
        */bash)
            file=$HOME/.bashrc
            if [ "$(uname -s)" = Darwin ]; then
                # New terminals read only the first of these that exists.
                for file in "$HOME/.bash_profile" "$HOME/.bash_login" "$HOME/.profile" "$HOME/.bash_profile"; do
                    if [ -e "$file" ]; then break; fi
                done
            fi ;;
        */zsh) file=${ZDOTDIR:-$HOME}/.zshrc ;;
        */fish)
            file=${XDG_CONFIG_HOME:-$HOME/.config}/fish/conf.d/vg.fish
            line="if status is-interactive; and test -x \"$1\"; alias grep '\"$1\"'; end # from vg's install.sh" ;;
        *) file= ;;
    esac
    # These would need quoting in that line.
    case $1 in *[\"\'\$\`\\]*) file= ;; esac
    if [ -z "$file" ]; then
        if [ "${VG_ALIAS_GREP:-}" = yes ]; then echo "Cannot set up 'grep' for this shell. Make it an alias of $1"; fi
        return 0
    fi
    if grep -qxF "$line" "$file" 2> /dev/null; then return 0; fi
    if [ "${VG_ALIAS_GREP:-}" != yes ]; then
        # Standard input is this script, so ask on the terminal, if there is one.
        (: < /dev/tty) 2> /dev/null || return 0
        cat > /dev/tty << 'EOF'

vg can also run when you type 'grep'. It takes ripgrep's options, not grep's:
it searches folders without -r, and -r means replace. Scripts still get the
real grep, and so do you with 'command grep'.
EOF
        printf "Run vg when you type 'grep'? [y/N] " > /dev/tty
        read -r answer < /dev/tty || return 0
        case $answer in [Yy]*) ;; *) return 0 ;; esac
    fi
    if mkdir -p "$(dirname "$file")" && { [ -z "$(tail -c 1 "$file" 2> /dev/null)" ] || echo >> "$file"; } && printf '%s\n' "$line" >> "$file"; then
        echo "In new terminals, 'grep' runs vg. To undo that, delete the last line of $file"
    else
        echo "Cannot write to $file. The line to add is:"
        echo "  $line"
    fi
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
    offer_alias "$(cd "$dir" && pwd)/vg"
}

main
