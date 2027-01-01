#!/bin/sh
# Install vg on macOS or Linux:
#   curl -fsSL https://raw.githubusercontent.com/WickedSoftworks/veingrep/main/install.sh | sh
# Optional settings, as environment variables:
#   VG_VERSION      version to install, such as 0.1.0 (default: the newest one)
#   VG_CHANNEL      where to look for the newest one: stable for full releases
#                   (default), rc for release candidates too, dev for all builds
#   VG_INSTALL_DIR  folder to put vg in (default: ~/.local/bin)
#   VG_ALIAS_GREP   yes or no: whether `grep` should run vg in new terminals
#                   (default: ask, or no if there is nobody to ask)
#   VG_ALIAS_VG     fancy, icons or no: which of vg's options for nicer output
#                   `vg` should use in new terminals (default: the same)
#   VG_BASE_URL     where to download from; only for testing this script
# `vg --update` runs this too, with its own version in VG_UPDATE.
set -eu

repo=WickedSoftworks/veingrep

die() { echo "install.sh: $*" >&2; exit 1; }

sha256() {
    if command -v sha256sum > /dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d ' ' -f 1
}

# Set $file to the startup file of the user's shell. It stays empty if the shell
# is another one, or if the path of vg, $1, would need quoting there.
find_startup_file() {
    file=
    case $1 in *[\"\'\$\`\\]*) return 0 ;; esac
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
        */fish) file=${XDG_CONFIG_HOME:-$HOME/.config}/fish/conf.d/vg.fish ;;
    esac
}

# Set $old to the alias $1 for the vg at $2 that an earlier install added.
find_old_line() {
    old=$(grep -F "\"$2\"" "$file" 2> /dev/null | grep -F "# $1, from vg's install.sh" | tail -n 1) || true
}

# Read $answer from the terminal, as standard input is this script. Fails if
# there is no terminal. $1 explains the question $2.
ask() {
    (: < /dev/tty) 2> /dev/null || return 1
    printf '\n%s\n%s ' "$1" "$2" > /dev/tty
    read -r answer < /dev/tty
}

# Make $1 an alias of the vg at $2, with the option $3 if there is one. It turns
# itself off if vg is deleted.
add_alias() {
    command="\"$2\"${3:+ $3}"
    case $file in
        *.fish) line="if status is-interactive; and test -x \"$2\"; alias $1 '$command'; end" ;;
        *) line="if [ -x \"$2\" ]; then alias $1='$command'; fi" ;;
    esac
    line="$line # $1, from vg's install.sh"
    if [ "$old" = "$line" ]; then return 0; fi
    if mkdir -p "$(dirname "$file")" && { [ -z "$(tail -c 1 "$file" 2> /dev/null)" ] || echo >> "$file"; } && printf '%s\n' "$line" >> "$file"; then
        echo "In new terminals, '$1' runs 'vg${3:+ $3}'."
        echo "To undo that, delete the line ending with \"# $1, from vg's install.sh\" from $file"
    else
        echo "Cannot write to $file. The line to add is:"
        echo "  $line"
    fi
}

# Offer to run the vg at $1 with --fancy or --icons.
offer_look() {
    look=${VG_ALIAS_VG:-}
    if [ "$look" = no ]; then return 0; fi
    # Older versions do not have them, or do not leave them out for other programs.
    if [ "$(echo x | "$1" --no-config --icons x 2> /dev/null)" != 1:x ]; then return 0; fi
    find_old_line vg "$1"
    if [ "$look" != fancy ] && [ "$look" != icons ]; then
        if [ -n "$old" ]; then return 0; fi
        ask "vg can print nicer output. With 'fancy', names are colored by file type and
matches are counted. 'icons' also puts an icon before each name. That needs a
Nerd Font: if this is not a small page, choose another: $(printf '\357\205\233')" "Use fancy, icons or neither when you type 'vg'? [f/i/N]" || return 0
        case $answer in [Ff]*) look=fancy ;; [Ii]*) look=icons ;; *) return 0 ;; esac
    fi
    add_alias vg "$1" "--$look"
}

# Offer `grep` as another name for the vg at $1.
offer_grep() {
    if [ "${VG_ALIAS_GREP:-}" = no ]; then return 0; fi
    find_old_line grep "$1"
    if [ "${VG_ALIAS_GREP:-}" != yes ]; then
        if [ -n "$old" ]; then return 0; fi
        ask "vg can also run when you type 'grep'. It takes ripgrep's options, not grep's:
it searches folders without -r, and -r means replace. Scripts still get the
real grep, and so do you with 'command grep'." "Run vg when you type 'grep'? [y/N]" || return 0
        case $answer in [Yy]*) ;; *) return 0 ;; esac
    fi
    add_alias grep "$1"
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
        case ${VG_CHANNEL:-stable} in
            # This address leads to the newest full release.
            stable) version=$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/$repo/releases/latest") || die "cannot reach GitHub"
                    version=${version##*/tag/} ;;
            # GitHub does not list them by date: dev.8 comes before dev.20.
            rc | dev) version=$(curl -fsSL "${VG_BASE_URL:-https://api.github.com/repos/$repo}/releases?per_page=100" | tr , '\n' |
                          awk -F '"' -v channel="$VG_CHANNEL" '$2 == "tag_name" { tag = $4 }
                              $2 == "published_at" && $4 > date && (channel == "dev" || tag !~ /-dev/) { date = $4; newest = tag }
                              END { print newest }') ;;
            *) die "VG_CHANNEL should be stable, rc or dev, not $VG_CHANNEL" ;;
        esac
        version=${version#v}
        # Without a channel, do not go back from a build that is newer than the newest release.
        have=${VG_UPDATE:-0}
        have=${have%%-*}
        if [ -z "${VG_CHANNEL:-}" ] && [ "$have" != "$version" ] && [ "$(printf '%s\n' "$have" "$version" | sort -V | tail -n 1)" = "$have" ]; then
            echo "vg $VG_UPDATE is newer than the newest release, $version"
            echo "For newer builds, use 'vg --update dev'. To go back, use 'vg --update stable'."
            return
        fi
    fi
    case $version in
        '' | *[!0-9A-Za-z.-]*) die "cannot tell which version to install; set VG_VERSION" ;;
    esac

    if [ "$version" = "${VG_UPDATE:-}" ]; then echo "vg $version is the newest version"; return; fi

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
    if [ -n "${VG_UPDATE:-}" ]; then return; fi
    case ":$PATH:" in
        *":$dir:"*) ;;
        *) echo "To run it as 'vg', add this line to your shell's startup file:"
           echo "  export PATH=\"$dir:\$PATH\"" ;;
    esac
    vg=$(cd "$dir" && pwd)/vg
    find_startup_file "$vg"
    if [ -n "$file" ]; then
        offer_look "$vg"
        offer_grep "$vg"
    elif [ "${VG_ALIAS_GREP:-no}${VG_ALIAS_VG:-no}" != nono ]; then
        echo "Cannot set up 'grep' or 'vg' for this shell. The program is $vg"
    fi
}

main
