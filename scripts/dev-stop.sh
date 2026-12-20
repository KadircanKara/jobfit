#!/usr/bin/env bash
# Stop whatever scripts/dev.sh started.
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=scripts/dev-match.sh
. "$root/scripts/dev-match.sh" || exit 1
pkill -f "$api_match" && echo "api: stopped" || echo "api: not running"
pkill -f "$ui_match" && echo "ui: stopped" || echo "ui: not running"
