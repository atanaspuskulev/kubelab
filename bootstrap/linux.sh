#!/usr/bin/env bash
# Thin pre-Python handoff. Comprehensive discovery stays in kubelab.bootstrap.
set -eu

dry_run=0
install=0
json_output=0
for argument in "$@"; do
    case "$argument" in
        --dry-run) dry_run=1 ;;
        --install) install=1 ;;
        --json) json_output=1 ;;
        -h|--help)
            cat <<'EOF'
Usage: bash bootstrap/linux.sh [--dry-run | --install] [--json]
  --dry-run  Preview the dependency plan without installing packages (default).
  --install  Explicitly authorize installation of missing dependencies.
  --json     Emit machine-readable output when Python is available.
EOF
            exit 0 ;;
        *) printf 'error: unsupported option: %s\n' "$argument" >&2; exit 2 ;;
    esac
done

if [ "$dry_run" -eq 1 ] && [ "$install" -eq 1 ]; then
    printf '%s\n' 'error: --dry-run and --install cannot be used together' >&2
    exit 2
fi

if [ ! -r /etc/os-release ]; then
    printf '%s\n' 'error: /etc/os-release is unavailable; cannot identify the distribution' >&2
    exit 10
fi

# shellcheck disable=SC1091
. /etc/os-release
if [ "${ID:-}" != "ubuntu" ]; then
    printf 'error: distribution %s is not implemented by the Ubuntu bootstrap\n' "${ID:-unknown}" >&2
    exit 10
fi

for command in apt-get apt-cache dpkg-query; do
    if ! command -v "$command" >/dev/null 2>&1; then
        printf 'error: Ubuntu requires %s, but it is unavailable\n' "$command" >&2
        exit 1
    fi
done

python_bin=""
for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
        python_bin=$(command -v "$candidate")
        break
    fi
done

if [ -z "$python_bin" ]; then
    if [ "$dry_run" -eq 1 ]; then
        printf '%s\n' 'dry-run: Python 3.11+ is missing; would use configured Ubuntu APT sources to install python3'
        exit 0
    fi
    if [ "$install" -ne 1 ]; then
        printf '%s\n' 'error: Python 3.11+ is required; rerun with --install to permit installation' >&2
        exit 1
    fi
    package_command=(apt-get install --yes python3)
    if ! user_id=$(id -u); then
        printf '%s\n' 'error: could not determine the current user for package installation' >&2
        exit 1
    fi
    if [ "$user_id" -ne 0 ]; then
        if ! command -v sudo >/dev/null 2>&1; then
            printf '%s\n' 'error: Python is missing and neither root nor sudo is available' >&2
            exit 1
        fi
        package_command=(sudo -- "${package_command[@]}")
    fi
    if ! command -v timeout >/dev/null 2>&1; then
        printf '%s\n' 'error: timeout is required to bound privileged package installation' >&2
        exit 1
    fi
    printf '%s\n' 'Python 3.11+ is missing. Installing python3 from Ubuntu APT sources...' >&2
    if timeout --signal=TERM --kill-after=30s 900s "${package_command[@]}" >&2; then
        :
    else
        status=$?
        printf 'error: Python installation failed (exit code %s). Check the APT output and retry.\n' "$status" >&2
        exit "$status"
    fi
    if ! python_bin=$(command -v python3) ||
        ! "$python_bin" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
        printf '%s\n' 'error: the installed python3 does not satisfy the Python 3.11+ requirement' >&2
        exit 1
    fi
    printf '%s\n' 'Python installation verified.' >&2
fi

arguments=()
if [ "$install" -eq 1 ]; then
    arguments+=(--install)
fi
if [ "$dry_run" -eq 1 ]; then
    arguments+=(--dry-run)
fi
if [ "$json_output" -eq 1 ]; then
    arguments+=(--json)
fi
exec "$python_bin" -m kubelab.bootstrap "${arguments[@]}"
