# Patterns that match this checkout's own servers and nothing else, sourced by
# dev.sh and dev-stop.sh. Expects $root. Anchored on the interpreter and the
# full path: a bare "vite" also matches other projects' servers, and any shell
# whose command line merely mentions the word.
# shellcheck shell=bash disable=SC2034,SC2154
api_match="^[^ ]*[Pp]ython[^ ]* $root/\.venv/bin/jobhunt serve"
ui_match="^[^ ]*node $root/ui/node_modules/\.bin/vite"
