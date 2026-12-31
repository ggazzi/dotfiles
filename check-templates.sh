#!/usr/bin/env bash
# Renders every chezmoi template (and .chezmoiignore) for both Profiles (Workstation and
# Devcontainer) on both OSes (darwin and linux, faked via --override-data), and fails on
# template errors; rendered *.sh.tmpl output also gets shellcheck.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
src="$root/chezmoi"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
status=0

for profile in workstation devcontainer; do
    cfg="$tmp/$profile.toml"
    cz=(chezmoi --source "$root" --config "$cfg" --persistent-state "$tmp/state.boltdb")
    # The config template itself, with the Profile chosen as install.sh does. Rendered to a
    # side file: the shell would otherwise truncate the --config file chezmoi is about to read.
    DOTFILES_PROFILE="$profile" "${cz[@]}" execute-template --init --promptString obsidianVault= \
        <"$src/.chezmoi.toml.tmpl" >"$tmp/cfg" || {
        echo "FAIL render ($profile): .chezmoi.toml.tmpl"
        exit 1
    }
    mv "$tmp/cfg" "$cfg"

    for os in darwin linux; do
        override="{\"chezmoi\":{\"os\":\"$os\"}}"
        # A faked linux needs a kernel release, which the templates test for WSL.
        if [ "$os" = linux ] && [ "$(uname)" != Linux ]; then
            override="{\"chezmoi\":{\"os\":\"linux\",\"kernel\":{\"osrelease\":\"6.8.0-generic\"}}}"
        fi
        while IFS= read -r -d '' t; do
            rel="${t#"$src/"}"
            out="$tmp/$profile-$os/${rel%.tmpl}"
            mkdir -p "$(dirname "$out")"
            if ! "${cz[@]}" execute-template --override-data "$override" <"$t" >"$out"; then
                echo "FAIL render ($profile, $os): $rel"
                status=1
                continue
            fi
            # A script that renders blank is skipped by chezmoi for this Profile and OS.
            [ -n "$(tr -d '[:space:]' <"$out")" ] || continue
            case "$rel" in
            *.sh.tmpl)
                (cd "$(dirname "$out")" && shellcheck "$(basename "$out")") || {
                    echo "FAIL shellcheck ($profile, $os): $rel"
                    status=1
                }
                ;;
            esac
        done < <(find "$src" \( -name '*.tmpl' -o -name .chezmoiignore \) ! -name .chezmoi.toml.tmpl -print0)
    done
done

# Scripts must not render the source path: chezmoi tracks a script by its rendered text,
# so a path in it makes the script pending (and re-run) whenever the source is reached by
# another path (the ~/.local/share/chezmoi symlink, --source ., a Linked worktree).
while IFS= read -r -d '' t; do
    if grep -n '{{[^}]*\.chezmoi\.sourceDir' "$t"; then
        echo "FAIL ${t#"$src/"}: use \$CHEZMOI_SOURCE_DIR (set when the script runs), not .chezmoi.sourceDir"
        status=1
    fi
done < <(find "$src" -name 'run_*.tmpl' -print0)
exit "$status"
