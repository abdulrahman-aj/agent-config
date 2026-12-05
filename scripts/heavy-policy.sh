#!/usr/bin/env bash
set -euo pipefail

mode="${1:?usage: heavy-policy.sh install|check|uninstall TARGET}"
target="$(realpath -m -- "${2:?target home required}")"
config="$target/.config"
if [[ "$target" == "$(realpath -m -- "$HOME")" ]]; then
    config="${XDG_CONFIG_HOME:-$config}"
fi
dir="$config/environment.d"
policy="$dir/61-agent-heavy-jobs.conf"
header='# Managed by agent-config'

managed() {
    [[ -f "$policy" && ! -L "$policy" ]] && [[ "$(head -n 1 -- "$policy")" == "$header" ]]
}

portable_host() {
    systemd-detect-virt --quiet 2>/dev/null && return 1
    local chassis
    chassis="$(hostnamectl chassis 2>/dev/null)" || chassis=
    case "$chassis" in
        laptop|notebook|convertible|tablet|handset) return 0 ;;
        ''|unknown|n/a) ;;
        *) return 1 ;;
    esac
    case "$(cat /sys/class/dmi/id/chassis_type 2>/dev/null)" in
        8|9|10|11|14|30|31|32) return 0 ;;
        *) return 1 ;;
    esac
}

case "$mode" in
    uninstall)
        if managed; then rm -- "$policy"; fi
        exit 0
        ;;
    install|check)
        if [[ -e "$policy" || -L "$policy" ]] && ! managed; then
            printf 'heavy-policy: unmanaged path %s\n' "$policy" >&2
            exit 1
        fi
        ;;
    *) printf 'heavy-policy: unknown operation %s\n' "$mode" >&2; exit 2 ;;
esac

setting="${HEAVY_JOBS-auto}"
case "$setting" in
    auto|deny|allow) ;;
    *) printf 'heavy-policy: HEAVY_JOBS must be auto, deny or allow\n' >&2; exit 2 ;;
esac
[[ "$mode" == check ]] && exit 0

if [[ "$setting" == deny ]] || { [[ "$setting" == auto ]] && portable_host; }; then
    mkdir -p -- "$dir"
    tmp="$(mktemp -- "$dir/.heavy-jobs.XXXXXX")"
    trap 'rm -f -- "$tmp"' EXIT
    printf '%s\nAGENT_HEAVY_JOBS=deny\n' "$header" > "$tmp"
    mv -fT -- "$tmp" "$policy"
elif managed; then
    rm -- "$policy"
fi
