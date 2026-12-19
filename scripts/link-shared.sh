#!/usr/bin/env bash
# Single-hop fan-out links for mappings Stow cannot express (one source, many
# homes): AGENTS.md into every harness, each skill into every skill dir.
# Stowed 1:1 files under home/ are not touched here; the Makefile owns those.
# Stale links come from moves and deletions; relocation is detected via a
# record outside the checkout, so re-cloning elsewhere works too.
# Usage: link-shared.sh clean TARGET           - drop stale links, refuse conflicts
#        link-shared.sh link TARGET            - create the fan-out links
#        link-shared.sh check TARGET STOW...   - dry-run clean, STOW --simulate and link
#        link-shared.sh uninstall TARGET       - remove the fan-out links
#        link-shared.sh record TARGET          - remember this checkout for TARGET
#        link-shared.sh forget TARGET          - drop the remembered checkout
# check changes nothing. It is one mode, not a --check flag per step, because
# every later step must see the state the earlier removals would leave.
set -euo pipefail

record_path() {  # $1 = target home
    local cache="${XDG_CACHE_HOME:-$HOME/.cache}/agent-config"
    printf '%s' "$cache/repo.$(printf '%s' "$1" | cksum | cut -d' ' -f1)"
}

fail() { echo "link-shared: $*" >&2; exit 1; }
note() { echo "link-shared: $*"; }

if [[ "${1:-}" == record ]]; then
    target="$(realpath -m "${2:?target home required}")"
    path="$(record_path "$target")"
    mkdir -p "${path%/*}"
    pwd -P > "$path"
    exit 0
fi
if [[ "${1:-}" == forget ]]; then
    target="$(realpath -m "${2:?target home required}")"
    rm -f "$(record_path "$target")"
    exit 0
fi

usage="usage: link-shared.sh clean|link|uninstall TARGET | check TARGET STOW..."
mode="${1:?$usage}"
target="$(realpath -m "${2:?target home required}")"
shift 2
check=0
[[ "$mode" == check ]] && check=1
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
record="$(record_path "$target")"
# Everywhere a managed link can live, stowed ones included: stow refuses to
# replace links into a moved or re-cloned checkout, so the sweep must find them.
# ~/.gemini holds agy's own state, so only our two paths there are swept.
# .t3 has no sources since T3's settings moved to dotfiles. It stays so an
# install that linked them prunes the dangling links: a personal machine that
# updates this repo before dotfiles, or a sandbox, which never runs dotfiles.
# Drop it once every such install, sandboxes included, has run this install
# since the move.
# .local/bin still holds other helpers. Keep .local/libexec/heavy and
# .config/environment.d to prune links to heavy's helpers and the old
# 60-agent-heavy-jobs.conf. Drop those two roots once every machine and
# sandbox that linked them has run make install since the move.
roots=(.agents .claude .codex .config/opencode .config/mise/conf.d .config/environment.d .gemini/AGENTS.md .gemini/config/skills .local/bin .local/libexec/heavy .t3)
acted=0
# TARGET paths slated for removal in check mode (already gone on install).
# Later checks must evaluate post-clean state, not pre-clean.
declare -A pending=()

# Desired fan-out links: target-relative path, then absolute source.
declare -a dests=() srcs=()
want() { dests+=("$1"); srcs+=("$2"); }
want .agents/AGENTS.md "$repo/global/AGENTS.md"
want .codex/AGENTS.md "$repo/global/AGENTS.md"
want .claude/CLAUDE.md "$repo/global/AGENTS.md"
want .config/opencode/AGENTS.md "$repo/global/AGENTS.md"
want .gemini/AGENTS.md "$repo/global/AGENTS.md"
for skill in "$repo"/global/skills/*; do
    [[ -f "$skill/SKILL.md" ]] || continue
    name="$(basename "$skill")"
    want ".agents/skills/$name" "$skill"
    want ".claude/skills/$name" "$skill"
    want ".config/opencode/skills/$name" "$skill"
    want ".gemini/config/skills/$name" "$skill"
done

remove_or_report() {  # $1 = link, $2 = reason
    acted=1
    if (( check )); then
        pending["$1"]=1
        note "would remove stale link: $1 ($2)"
    else
        note "removing stale link: $1 ($2)"
        rm -- "$1"
    fi
}

managed_links() {
    local r
    for r in "${roots[@]}"; do
        [[ -e "$target/$r" || -L "$target/$r" ]] || continue
        find "$target/$r" -type l -print0
    done
}

# Where a link points, without following links at that target. Links this
# repo made are single-hop, so this finds them; a third-party link that
# reaches the checkout only through one of ours (e.g. T3's provider links via
# ~/.gemini/AGENTS.md) is not ours to remove. The link's own directory is
# resolved physically, as the kernel does, because ln -r and stow write paths
# relative to it.
immediate_target() {
    local dest
    dest="$(readlink -- "$1")"
    [[ "$dest" == /* ]] || dest="$(realpath -m -- "$(dirname -- "$1")")/$dest"
    realpath -m -s -- "$dest"
}

sweep_stale() {
    # 1. Relocated checkout: drop links pointing into the previous path.
    local old=""
    if [[ -f "$record" ]]; then
        old="$(cat "$record")"
    fi
    if [[ -n "$old" && "$old" != "$repo" ]]; then
        while IFS= read -r -d '' link; do
            case "$(immediate_target "$link")" in
                "$old"/*) remove_or_report "$link" "checkout moved" ;;
            esac
        done < <(managed_links)
    fi

    # 2. Dangling links pointing into this checkout (removed sources).
    while IFS= read -r -d '' link; do
        [[ -e "$link" ]] && continue
        case "$(immediate_target "$link")" in
            "$repo"/*) remove_or_report "$link" "source removed" ;;
        esac
    done < <(managed_links)
}

refuse_conflicts() {
    # Anything occupying a desired path that is not already our link aborts,
    # except targets already slated for removal in check mode.
    local i dest
    for i in "${!dests[@]}"; do
        dest="$target/${dests[$i]}"
        [[ -n "${pending[$dest]:-}" ]] && continue
        [[ -e "$dest" || -L "$dest" ]] || continue
        if [[ -L "$dest" && "$(realpath -m "$dest")" == "${srcs[$i]}" ]]; then
            continue
        fi
        fail "conflicting path: $dest (not a managed link). Move it aside and rerun 'make'."
    done
}

link_all() {
    for i in "${!dests[@]}"; do
        dest="$target/${dests[$i]}"
        if [[ -n "${pending[$dest]:-}" ]]; then
            note "would link: $dest -> ${srcs[$i]}"
            continue
        fi
        expected="$(realpath -m --relative-to="$(dirname "$dest")" "${srcs[$i]}")"
        if [[ -L "$dest" ]]; then
            [[ "$(realpath -m "$dest")" == "${srcs[$i]}" ]] \
                || fail "conflicting path: $dest (not a managed link). Move it aside and rerun 'make'."
            [[ "$(readlink "$dest")" == "$expected" ]] && continue
            # Same ultimate target, wrong hop (legacy alias farm): normalize.
            if (( check )); then
                note "would relink single-hop: $dest"
                continue
            fi
            note "relinking single-hop: $dest"
            rm -- "$dest"
        fi
        [[ -e "$dest" ]] \
            && fail "conflicting path: $dest (not a managed link). Move it aside and rerun 'make'."
        if (( check )); then
            note "would link: $dest -> ${srcs[$i]}"
        else
            mkdir -p "$(dirname "$dest")"
            ln -sr "${srcs[$i]}" "$dest"
        fi
    done
}

simulate_stow() {  # $@ = stow command and flags
    # Stow refuses links into another checkout as foreign, so hide the paths
    # the clean step would free; nothing can occupy them once it has run.
    local link rel
    local -a ignores=()
    for link in "${!pending[@]}"; do
        rel="$(printf '%s' "${link#"$target"/}" | sed 's/[^[:alnum:]_\/-]/\\&/g')"
        ignores+=("--ignore=^$rel\$")
    done
    "$@" "${ignores[@]}" --simulate -R home
}

case "$mode" in
clean)
    sweep_stale
    refuse_conflicts
    ;;
check)
    (( $# )) || fail "$usage"
    sweep_stale
    refuse_conflicts
    simulate_stow "$@"
    link_all
    if (( acted )); then
        note "run 'make install' to apply these removals"
    fi
    ;;
link)
    link_all
    ;;
uninstall)
    sweep_stale
    for i in "${!dests[@]}"; do
        dest="$target/${dests[$i]}"
        [[ -L "$dest" ]] || continue
        case "$(realpath -m "$dest")" in
            "$repo"/*) note "removing link: $dest"; rm -- "$dest" ;;
        esac
    done
    ;;
*)
    fail "$usage"
    ;;
esac
