#!/bin/bash
source "$(dirname "$0")/env.sh"
cd $HC_HERE
"$HC_PY" "$@"
