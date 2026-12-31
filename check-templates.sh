#!/usr/bin/env bash
# Renders every chezmoi template for both Profiles (Workstation and Devcontainer)
# and fails on template errors; rendered *.sh.tmpl output also gets shellcheck.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
src="$root/chezmoi"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
status=0

for profile in workstation devcontainer; do
    cfg="$tmp/$profile.toml"
    cz=(chezmoi --source "$src" --config "$cfg" --persistent-state "$tmp/state.boltdb")
    env_profile=""
    [ "$profile" = devcontainer ] && env_profile=devcontainer
    # The config template itself: a Profile is chosen by DOTFILES_PROFILE, as install.sh does.
    DOTFILES_PROFILE="$env_profile" "${cz[@]}" execute-template --init --promptString obsidianVault= \
        <"$src/.chezmoi.toml.tmpl" >"$tmp/cfg" || {
            echo "FAIL render ($profile): .chezmoi.toml.tmpl"
            exit 1
        }
    mv "$tmp/cfg" "$cfg"

    while IFS= read -r -d '' t; do
        rel="${t#"$src/"}"
        out="$tmp/$profile/${rel%.tmpl}"
        mkdir -p "$(dirname "$out")"
        if ! "${cz[@]}" execute-template <"$t" >"$out"; then
            echo "FAIL render ($profile): $rel"
            status=1
            continue
        fi
        # A script that renders blank is skipped by chezmoi for this Profile.
        [ -n "$(tr -d '[:space:]' <"$out")" ] || continue
        case "$rel" in
        *.sh.tmpl)
            # Rendered output may differ per Profile, so lint each rendering.
            (cd "$(dirname "$out")" && shellcheck "$(basename "$out")") || {
                echo "FAIL shellcheck ($profile): $rel"
                status=1
            }
            ;;
        esac
    done < <(find "$src" -name '*.tmpl' ! -name .chezmoi.toml.tmpl -print0)
done
exit "$status"
