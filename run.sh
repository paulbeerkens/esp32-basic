#!/bin/bash
set -e
source ~/.venvs/xiao-c5/bin/activate
exec python "$(dirname "$0")/walkpad_cli.py" "$@"
